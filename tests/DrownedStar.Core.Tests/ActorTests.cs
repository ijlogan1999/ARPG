using System;
using DrownedStar.Core.Actors;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Save;
using DrownedStar.Core.Stats;
using Xunit;
using static DrownedStar.Core.Tests.CombatTestUtil;

namespace DrownedStar.Core.Tests
{
    public class ActorTests
    {
        private static DamageResult Taken(IDamageable target, double life, double ward = 0, double stagger = 0) =>
            new DamageResult { Target = target, Damage = DamageByType.Of(DamageType.Physical, life + ward), LifeLost = life, WardAbsorbed = ward, StaggerBuildup = stagger };

        [Fact]
        public void CharacterFromClassDataHasClassPools()
        {
            Character p = Character.Create(TestData.Db, Registry, "gunfighter", 1, new Pcg32(1));
            Assert.Equal(55, p.Life.Max);      // 48 + floor(14 × 0.5)
            Assert.Equal(32, p.Will.Max, 9);   // 26 + 12 × 0.5
            Assert.Equal(100, p.Sanity.Current);
            Assert.InRange(p.EvasionEntropy, 0, 99);
            Assert.True(p.IsPlayer && p.IsAlive);
            Assert.Equal(55, p.AilmentThreshold);
            p.SetLevel(5);
            Assert.Equal(5, p.Level);
            Assert.Equal(p.Life.Max, p.Life.Current);
            Assert.True(p.Life.Max > 55);
        }

        [Fact]
        public void WardRechargesAfterDelayAndAnyDamageResetsIt()
        {
            Character p = BarePlayer(5, ("max_life", 100), ("max_ward", 50));
            p.ApplyDamage(Taken(p, 0, 50));
            Assert.Equal(0, p.Ward.Current);
            p.Tick(3.9);
            Assert.Equal(0, p.Ward.Current, 9);
            p.Tick(0.1);
            p.Tick(1.0);
            Assert.Equal(10, p.Ward.Current, 6); // 20 % of 50 per second
            p.ApplyDamage(Taken(p, 0, 1));
            p.Tick(2.0);
            Assert.Equal(9, p.Ward.Current, 6);
            p.Stats.AddModifier(M("ward_recharge_delay_pct", ModifierKind.Flat, -50));
            Assert.Equal(2.0, p.WardRechargeDelay, 9);
        }

        [Fact]
        public void WillRegenAndOutOfCombatRegen()
        {
            Character p = BarePlayer(5, ("max_life", 100), ("max_will", 50));
            p.Will.Set(0);
            p.Tick(1.0);
            Assert.Equal(4, p.Will.Current, 6); // never in combat: 4 % base + 4 % out-of-combat of 50
        }

        [Fact]
        public void LifeRegenOnlyOutOfCombat()
        {
            Character p = BarePlayer(5, ("max_life", 100), ("max_will", 50));
            p.ApplyDamage(Taken(p, 50));
            p.Will.Set(0);
            p.Tick(1.0);
            Assert.Equal(50, p.Life.Current, 6);   // in combat: no life regen
            Assert.Equal(2, p.Will.Current, 6);    // base 4 %/s only
            p.Tick(4.0);
            p.Tick(1.0);
            Assert.Equal(52, p.Life.Current, 6);   // out of combat: +2 %/s
            p.EnemiesNearby = true;
            p.Tick(1.0);
            Assert.Equal(52, p.Life.Current, 6);
            p.Stats.AddModifier(M("life_regen_per_sec", ModifierKind.Flat, 1));
            p.Stats.AddModifier(M("life_recovery_pct", ModifierKind.Flat, 100));
            p.Tick(1.0);
            Assert.Equal(54, p.Life.Current, 6);
        }

        [Fact]
        public void DodgeTimingIFramesCooldownAndChill()
        {
            Character p = BarePlayer(5, ("max_life", 100));
            Assert.True(p.TryDodge());
            Assert.Equal(4.0, p.Dodge.Distance, 9);
            p.Tick(0.02);
            Assert.False(p.IsInvulnerable);
            p.Tick(0.05);
            Assert.True(p.IsInvulnerable);
            Assert.True(p.Conditions.IsActive(ConditionIds.RecentlyDodged));
            p.Tick(0.3);
            Assert.False(p.IsInvulnerable);    // 0.37 s
            Assert.True(p.Dodge.CanCancelIntoSkill);
            Assert.False(p.TryDodge());
            p.Tick(0.08);                       // 0.45 s: roll ends, cooldown starts
            Assert.False(p.Dodge.IsRolling);
            Assert.Equal(0.5, p.Dodge.CooldownRemaining, 6);
            Assert.False(p.TryDodge());
            p.Tick(0.5);
            Assert.True(p.TryDodge());
            p.Tick(1.0);
            p.Tick(4.0);
            Assert.False(p.Conditions.IsActive(ConditionIds.RecentlyDodged));

            // Chilled at maximum: the roll lasts 0.45 / 0.7 s; cooldown recovery shortens the cooldown.
            p.Stats.AddModifier(M("action_speed_pct", ModifierKind.Flat, -30, "chill"));
            p.Stats.AddModifier(M("dodge_cooldown_recovery_pct", ModifierKind.Flat, 100));
            p.Stats.AddModifier(M("dodge_distance_pct", ModifierKind.Flat, 50));
            Assert.True(p.TryDodge());
            Assert.Equal(0.45 / 0.7, p.Dodge.Duration, 9);
            Assert.Equal(6.0, p.Dodge.Distance, 9);
            p.Tick(0.45 / 0.7);
            Assert.Equal(0.25, p.Dodge.CooldownRemaining, 6);
        }

        [Fact]
        public void TonicsChargesRecoveryGapAndKillRefill()
        {
            var bus = new EventBus();
            Character p = BarePlayer(5, ("max_life", 100), ("max_will", 100));
            p.AttachSanity(bus, new Pcg32(1));
            TonicSlot life = p.Tonics.Slots[0], laud = p.Tonics.Slots[1];
            Assert.Equal("base_tonic_restorative_small", life.Tonic.Id);
            Assert.Equal("base_tonic_laudanum", laud.Tonic.Id);
            Assert.Equal(3, life.Uses);

            p.ApplyDamage(Taken(p, 60));
            p.Sanity.Set(50);
            Assert.Equal(TonicUseResult.Ok, p.UseTonic(0));
            Assert.Equal(20, life.Charges, 9);
            Assert.Equal(53, p.Sanity.Current, 9);            // +3 instantly
            Assert.Equal(TonicUseResult.TooSoon, p.UseTonic(0));
            p.Tick(1.5);
            Assert.Equal(70, p.Life.Current, 6);              // 30 % of 100 over 1.5 s
            Assert.Equal(TonicUseResult.Ok, p.UseTonic(0));
            p.Tick(0.6);
            Assert.Equal(TonicUseResult.Ok, p.UseTonic(0));    // concurrent instances
            p.Tick(0.6);
            Assert.Equal(TonicUseResult.NotEnoughCharges, p.UseTonic(0));

            Assert.Equal(TonicUseResult.Ok, p.UseTonic(1));
            Assert.Equal(-10, p.Stats.Get("attack_speed_pct"), 9); // drowsy side effect
            p.Tick(3.0);
            Assert.Equal(59 + 20, p.Sanity.Current, 6);       // 53 + 3 + 3 from the later life tonics, then Laudanum's 20 over 3 s
            p.Tick(2.0);
            Assert.Equal(0, p.Stats.Get("attack_speed_pct"), 9);

            p.Tonics.OnKill(MonsterRarity.Rare, false, false);
            Assert.Equal(4, life.Charges, 9);
            p.Stats.AddModifier(M("tonic_charges_gained_pct", ModifierKind.Flat, 50));
            p.Tonics.OnKill(MonsterRarity.Normal, true, false); // Unseen: 2 × 1.5
            Assert.Equal(7, life.Charges, 9);
            p.Tonics.OnKill(MonsterRarity.Rare, false, true);   // hallucination: 0
            Assert.Equal(7, life.Charges, 9);
            p.OnEnterSafeHaven();
            Assert.Equal(30, life.Charges, 9);
        }

        [Fact]
        public void PlayerStunFromStaggerBuildupWithImmunity()
        {
            Character p = BarePlayer(5, ("max_life", 100), ("poise", 10));
            Assert.Equal(60, p.StaggerThreshold, 9);
            p.ApplyDamage(Taken(p, 1, 0, 59));
            Assert.False(p.IsStunned);
            p.Tick(1.5);
            p.Tick(0.25);
            Assert.Equal(29.5, p.StaggerBuildup, 6); // decays to 0 over 0.5 s after holding 1.5 s
            p.ApplyDamage(Taken(p, 1, 0, 31));
            Assert.True(p.IsStunned);
            Assert.True(p.IsInputLocked);
            p.Tick(0.4);
            Assert.False(p.IsStunned);
            p.ApplyDamage(Taken(p, 1, 0, 100));
            Assert.False(p.IsStunned);               // 3 s immunity
        }

        [Fact]
        public void MonsterStaggerThresholdDurationImmunityAndDecay()
        {
            Monster m = CleanMonster(1, MonsterRarity.Normal);
            Assert.Equal(20, m.Life.Max, 6);
            Assert.Equal(6, m.StaggerThreshold, 6);   // 20 × 0.30 × poise 1
            m.ApplyDamage(Taken(m, 1, 0, 3));
            m.Tick(3.0);
            m.Tick(1.0);
            Assert.Equal(3 - 0.3, m.StaggerBuildup, 6); // 5 % of threshold per s after 3 s
            m.ApplyDamage(Taken(m, 1, 0, 4));
            Assert.True(m.IsStaggered);
            Assert.True(m.Conditions.IsActive(ConditionIds.TargetStaggered));
            m.Tick(0.5);
            Assert.False(m.IsStaggered);
            Assert.True(m.IsStaggerImmune);
            m.ApplyDamage(Taken(m, 1, 0, 100));
            Assert.False(m.IsStaggered);
            m.Tick(2.0);
            Assert.False(m.IsStaggerImmune);
        }

        [Fact]
        public void BossStaggerThresholdGrowsPerStagger()
        {
            Monster boss = Monster(15, MonsterRarity.Boss, "enemy_boss_tide_bishop");
            double t0 = boss.StaggerThreshold;
            boss.Stagger();
            Assert.Equal(t0 * 1.25, boss.StaggerThreshold, 6);
        }

        [Fact]
        public void MonsterAttackSpecUsesScalingAndRarityCrit()
        {
            var db = TestData.Db;
            Monster m = Monster(10, MonsterRarity.Rare);
            EnemyAttackDefTest(m, db);
        }

        private static void EnemyAttackDefTest(Monster m, Data.GameDatabase db)
        {
            var atk = m.Enemy.Attacks[0]; // gaff swing: physical 1.0, bleed 15 %
            double avg = m.AttackDamage(atk);
            Assert.Equal(db.GetMonsterScaling(10).Damage * 1.4 * 1.0, avg, 6);
            var rng = new ScriptedRandom(1, 0.5);
            HitSpec spec = m.BuildAttackSpec(atk, rng);
            Assert.Equal(avg, spec.BaseDamage.Physical, 6);
            Assert.Equal(5, spec.BaseCritChancePct);
            Assert.Equal(15, spec.AilmentFlatChancePct[(int)AilmentType.Bleed]);
            Monster normal = Monster(10, MonsterRarity.Normal, id: "n");
            Assert.Equal(0, normal.BuildAttackSpec(atk, rng).BaseCritChancePct);
        }

        [Fact]
        public void EnemyAttackSpecsUseTheDataTags()
        {
            var db = TestData.Db;
            var rng = new ScriptedRandom(1, 0.5);
            foreach (EnemyDef e in db.Enemies)
                foreach (EnemyAttackDef a in e.Attacks)
                {
                    SkillTags t = Actors.Monster.AttackTags(a);
                    Assert.True(t.HasFlag(SkillTags.Attack) ^ t.HasFlag(SkillTags.Spell), a.Id);
                    Assert.True((t & (SkillTags.Melee | SkillTags.Projectile | SkillTags.Area)) != 0, a.Id);
                }
            Monster m = Monster(10, MonsterRarity.Normal);
            Assert.Equal(SkillTags.Attack | SkillTags.Melee, m.BuildAttackSpec(db.GetAttack("atk_dockhand_gaff_swing").attack, rng).Tags);
            Assert.Equal(SkillTags.Spell | SkillTags.Projectile, m.BuildAttackSpec(db.GetAttack("atk_hearer_drowning_word").attack, rng).Tags);
            Assert.Equal(SkillTags.Spell | SkillTags.Area, m.BuildAttackSpec(db.GetAttack("atk_hearer_drowning_word").attack, rng, SkillTags.Spell | SkillTags.Area).Tags);
            Assert.Equal(SkillTags.Attack | SkillTags.Melee, m.BuildAttackSpec(null, rng).Tags);
        }

        [Fact]
        public void LeechLifeOnHitAndOnKill()
        {
            var combat = NewCombat(new Pcg32(1));
            Character p = BarePlayer(5, ("max_life", 1000), ("max_will", 100));
            p.ApplyDamage(Taken(p, 500));
            p.Will.Set(0);
            p.Stats.AddModifier(M("life_leech_pct", ModifierKind.Flat, 10));
            p.Stats.AddModifier(M("life_on_hit", ModifierKind.Flat, 2));
            p.Stats.AddModifier(M("life_on_kill", ModifierKind.Flat, 5));
            p.Stats.AddModifier(M("will_on_kill", ModifierKind.Flat, 7));
            Monster m = CleanMonster(10, MonsterRarity.Rare);
            HitSpec s = HitSpec.Create(DamageByType.Of(DamageType.Fire, 100), SkillTags.Spell); s.ForceCrit = false;
            combat.Pipeline.Resolve(combat.Pipeline.BuildHit(p, s), m);
            Assert.Equal(502, p.Life.Current, 6);   // life on hit
            p.EnemiesNearby = true;
            p.Tick(0.5);
            Assert.Equal(507, p.Life.Current, 6);   // half the 10 leeched
            p.Tick(1.0);
            Assert.Equal(512, p.Life.Current, 6);
            s.BaseDamage = DamageByType.Of(DamageType.Fire, 100000);
            combat.Pipeline.Resolve(combat.Pipeline.BuildHit(p, s), m);
            Assert.False(m.IsAlive);
            Assert.True(p.Conditions.IsActive(ConditionIds.RecentlyKilled));
            Assert.Equal(6 + 7, p.Will.Current, 6); // 1.5 s of 4 %/s regen + will on kill
        }

        [Fact]
        public void LeechIsCappedAtTenPercentPerSecond()
        {
            var combat = NewCombat(new Pcg32(1));
            Character p = BarePlayer(5, ("max_life", 100));
            p.ApplyDamage(Taken(p, 90));
            p.EnemiesNearby = true;
            p.Stats.AddModifier(M("life_leech_pct", ModifierKind.Flat, 100));
            Monster m = CleanMonster(10, MonsterRarity.Rare);
            HitSpec s = HitSpec.Create(DamageByType.Of(DamageType.Fire, 200), SkillTags.Spell); s.ForceCrit = false;
            combat.Pipeline.Resolve(combat.Pipeline.BuildHit(p, s), m);
            p.Tick(1.0);
            Assert.Equal(20, p.Life.Current, 6);
        }

        [Fact]
        public void DeathScreenAndRespawnRules()
        {
            var bus = new EventBus();
            var combat = NewCombat(new Pcg32(1), bus);
            Character p = BarePlayer(5, ("max_life", 100), ("max_will", 50));
            p.Ailments = combat.Ailments;
            p.AttachSanity(bus, new Pcg32(2));
            p.Sanity.Set(20);
            p.Stats.AddModifier(M("damage_pct", ModifierKind.Flat, 50, "status_rite_buff"));
            p.UseTonic(0);
            combat.Ailments.Apply(null, p, AilmentType.Burn, 1, 4);
            Monster m = CleanMonster(10, MonsterRarity.Normal);
            DamageResult r = combat.Pipeline.Resolve(combat.Pipeline.BuildHit(m, DamageByType.Of(DamageType.Fire, 1000), 1, SkillTags.Spell, 0), p);
            Assert.True(r.Killed);
            Assert.False(p.IsAlive);
            Assert.False(p.Respawn());
            p.Tick(1.0);
            Assert.False(p.CanRespawn);
            p.Tick(1.0);
            Assert.True(p.CanRespawn);
            Assert.True(p.Respawn());
            Assert.True(p.IsAlive);
            Assert.Equal(100, p.Life.Current);
            Assert.Equal(50, p.Will.Current);
            Assert.Equal(75, p.Sanity.Current, 9);
            Assert.Equal(30, p.Tonics.Slots[0].Charges, 9);
            Assert.Equal(0, p.Stats.Get("damage_pct"), 9);  // buffs cleared
            Assert.False(combat.Ailments.Has(p, AilmentType.Burn));

            Assert.Equal(0, DeathRules.XpLossPct(TestData.Db, 1));   // D23
            Assert.Equal(5, DeathRules.XpLossPct(TestData.Db, 2));
            Assert.Equal(0, DeathRules.XpLoss(TestData.Db, 1, 500, 1000));
            Assert.Equal(50, DeathRules.XpLoss(TestData.Db, 2, 500, 1000));
            Assert.Equal(20, DeathRules.XpLoss(TestData.Db, 3, 20, 1000)); // never de-levels

            m.ApplyDamage(Taken(m, 5));
            m.ResetForPlayerRespawn();
            Assert.Equal(m.Life.Max, m.Life.Current);
        }

        [Fact]
        public void CharacterSaveRoundTrip()
        {
            Character p = BarePlayer(5, ("max_life", 100), ("max_will", 50), ("max_ward", 20));
            p.ApplyDamage(Taken(p, 30, 5));
            p.EvasionEntropy = 42.5;
            var save = new SaveGame();
            p.WriteTo(save);
            Character q = BarePlayer(5, ("max_life", 100), ("max_will", 50), ("max_ward", 20));
            q.ReadFrom(save);
            Assert.Equal(70, q.Life.Current, 9);
            Assert.Equal(15, q.Ward.Current, 9);
            Assert.Equal(42.5, q.EvasionEntropy, 9);
        }

        [Fact]
        public void MonsterModsAddStatsUnderTheirSource()
        {
            Monster m = CleanMonster(5, MonsterRarity.Rare);
            var mod = TestData.Db.MonsterMods[0];
            m.ApplyMonsterMod(mod);
            int count = 0;
            foreach (var x in m.Stats.AllModifiers()) if (x.Source == mod.Id) count++;
            Assert.Equal(mod.Mods.Count, count);
            Assert.Equal(mod.Mods.Count, m.Stats.RemoveModifiersFromSource(mod.Id));
        }
    }
}
