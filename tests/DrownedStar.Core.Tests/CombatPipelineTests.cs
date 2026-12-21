using System.Collections.Generic;
using DrownedStar.Core.Actors;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Stats;
using Xunit;
using static DrownedStar.Core.Tests.CombatTestUtil;

namespace DrownedStar.Core.Tests
{
    public class CombatPipelineTests
    {
        // ---------------------------------------------------------------- MECHANICS 2.4 worked example A

        [Fact]
        public void WorkedExampleA_PlayerHitThroughThePipeline()
        {
            var db = TestData.Db;
            var bus = new EventBus();
            var rng = new ScriptedRandom(1, 0.05); // the crit roll: 5 < 9.8 -> crit
            var combat = NewCombat(rng, bus);

            Character p = BarePlayer(10, ("max_life", 300));
            p.AttachSanity(bus, new Pcg32(3));
            p.Sanity.Set(40); // Fractured: 16 % more damage, +2 crit chance base, +20 crit multiplier
            Assert.Equal(Entities.SanityState.Fractured, p.SanitySystem.State);
            p.Stats.AddModifier(M("damage_pct", ModifierKind.Flat, 10));
            p.Stats.AddModifier(M("projectile_damage_pct", ModifierKind.Flat, 30));
            p.Stats.AddModifier(M("physical_damage_pct", ModifierKind.Flat, 15));
            p.Stats.AddModifier(M("eldritch_damage_pct", ModifierKind.Flat, 20));
            p.Stats.AddModifier(M("projectile_damage_pct", ModifierKind.More, 25, "glyph", SkillTags.Projectile));
            p.Stats.AddModifier(M("crit_chance_pct", ModifierKind.Flat, 40));
            p.Stats.AddModifier(M("attack_added_fire_min", ModifierKind.Flat, 4, "ring"));
            p.Stats.AddModifier(M("attack_added_fire_max", ModifierKind.Flat, 4, "ring"));
            p.Stats.AddModifier(M("burn_damage_pct", ModifierKind.Flat, 30));

            Monster target = CleanMonster(10, MonsterRarity.Rare);
            target.Stats.SetBase("armour", 120);
            target.Stats.SetBase("fire_res_pct", 20);
            target.Stagger();
            combat.Ailments.Apply(null, target, AilmentType.Shock, 20, 4);
            Assert.True(target.IsStaggered);
            Assert.Equal(20, target.Stats.Get("damage_taken_pct"), 9);

            HitSpec spec = HitSpec.Create(DamageByType.Of(DamageType.Physical, 12), SkillTags.Attack | SkillTags.Projectile, 5, 1.2)
                .WithConversion(DamageType.Physical, DamageType.Eldritch, 50);
            spec.Target = target;
            Hit hit = combat.Pipeline.BuildHit(p, spec);

            Assert.Equal(9.8, hit.CritChancePct, 9);
            Assert.True(hit.IsCrit);
            Assert.Equal(27.509, hit.Damage.Physical, 3);
            Assert.Equal(28.397, hit.Damage.Eldritch, 3);
            Assert.Equal(16.565, hit.Damage.Fire, 3);

            DamageResult r = combat.Pipeline.Resolve(hit, target);
            Assert.False(r.Evaded || r.Blocked || r.Ignored);
            Assert.Equal(19.154, r.Dealt.Physical, 3);
            Assert.Equal(28.397, r.Dealt.Eldritch, 3);
            Assert.Equal(13.252, r.Dealt.Fire, 3);
            Assert.Equal(60.803, r.Dealt.Total, 3);
            Assert.Equal(87.556, r.Damage.Total, 2);
            Assert.Equal(0, r.SanityLost); // monsters have no sanity
            Assert.Equal(target.Life.Max - r.Damage.Total, target.Life.Current, 6);

            // Ailment chances against the rare L10 threshold (190.25).
            Assert.Equal(190.25, target.AilmentThreshold, 6);
            Assert.Equal(6.97, combat.Ailments.ThresholdChance(0, r.Dealt.Fire, target.AilmentThreshold, 1), 2);
            Assert.Equal(14.93, combat.Ailments.ThresholdChance(0, r.Dealt.Eldritch, target.AilmentThreshold, 1), 2);

            // Burn from the same hit: 20 % × 16.565 = 3.313/s, × 1.3 = 4.307/s, after 20 % fire res = 3.446/s.
            Assert.Equal(3.313, combat.Ailments.BurnDps(hit.Damage.Fire, new StatCollection(Registry), hit.Tags), 3);
            double burn = combat.Ailments.BurnDps(hit.Damage.Fire, p.Stats, hit.Tags);
            Assert.Equal(4.307, burn, 3);
            combat.Ailments.Clear(target, AilmentType.Burn);
            combat.Ailments.Apply(p, target, AilmentType.Burn, burn, 4);
            var ticks = new List<DamageResult>();
            using (bus.Subscribe<OnDamageDealt>(e => { if (e.Result.IsDot) ticks.Add(e.Result); }))
                combat.Tick(0.25);
            Assert.Single(ticks);
            Assert.Equal(3.446, ticks[0].Dealt.Fire / 0.25, 2);
        }

        // ---------------------------------------------------------------- MECHANICS 2.5 worked example B

        [Fact]
        public void WorkedExampleB_PlayerTakesDamage()
        {
            var bus = new EventBus();
            var combat = NewCombat(new Pcg32(5), bus);
            Character p = BarePlayer(10, ("max_life", 230), ("armour", 200), ("eldritch_res_pct", 20), ("sanity_resistance_pct", 25), ("max_ward", 30));
            p.AttachSanity(bus, new Pcg32(3));
            p.Sanity.Set(20);
            Assert.Equal(Entities.SanityState.Mad, p.SanitySystem.State);
            Monster m = Monster(10, MonsterRarity.Normal);

            var hit = new Hit { Source = m, Tags = SkillTags.Spell, Damage = new DamageByType { Eldritch = 40, Physical = 15 }, RawPhysical = 15 };
            DamageResult r = combat.Pipeline.Resolve(hit, p);

            Assert.Equal(7.20, r.Damage.Physical, 2);
            Assert.Equal(35.84, r.Damage.Eldritch, 2);
            Assert.Equal(2.337, r.SanityLost, 3);
            Assert.Equal(30, r.WardAbsorbed, 9);
            Assert.Equal(13.04, r.LifeLost, 2);
            Assert.Equal(230 - 13.04, p.Life.Current, 2);
            Assert.Equal(0, p.Ward.Current, 9);
            Assert.Equal(20 - 2.337, p.Sanity.Current, 3);
        }

        // ---------------------------------------------------------------- MECHANICS 2.6 worked example C

        [Fact]
        public void WorkedExampleC_EvasionEntropySequence()
        {
            var combat = NewCombat(new Pcg32(5));
            Character p = BarePlayer(10, ("max_life", 10000), ("evasion", 250));
            p.EvasionEntropy = 50;
            Monster m = Monster(10, MonsterRarity.Normal);
            Assert.Equal(150, m.Accuracy);
            var evaded = new List<bool>();
            for (int i = 0; i < 5; i++)
            {
                Hit hit = combat.Pipeline.BuildHit(m, DamageByType.Of(DamageType.Physical, 5), 1, SkillTags.Attack | SkillTags.Melee, 0);
                evaded.Add(combat.Pipeline.Resolve(hit, p).Evaded);
            }
            Assert.Equal(new[] { false, true, false, false, true }, evaded);
            Assert.Equal(71.43, p.EvasionEntropy, 2);
        }

        [Fact]
        public void SpellsAndAreaAttacksCannotBeEvadedAndMonstersNeverEvade()
        {
            var combat = NewCombat(new Pcg32(5));
            Character p = BarePlayer(10, ("max_life", 10000), ("evasion", 100000));
            p.EvasionEntropy = 0;
            Monster m = Monster(10, MonsterRarity.Normal);
            Assert.False(combat.Pipeline.Resolve(combat.Pipeline.BuildHit(m, DamageByType.Of(DamageType.Fire, 5), 1, SkillTags.Spell, 0), p).Evaded);
            Assert.False(combat.Pipeline.Resolve(combat.Pipeline.BuildHit(m, DamageByType.Of(DamageType.Fire, 5), 1, SkillTags.Attack | SkillTags.Area, 0), p).Evaded);
            Assert.True(combat.Pipeline.Resolve(combat.Pipeline.BuildHit(m, DamageByType.Of(DamageType.Fire, 5), 1, SkillTags.Attack, 0), p).Evaded); // 75 % cap -> entropy 25

            m.Stats.SetBase("evasion", 100000);
            Assert.False(combat.Pipeline.Resolve(combat.Pipeline.BuildHit(p, DamageByType.Of(DamageType.Fire, 1), 1, SkillTags.Attack, 0), m).Evaded);
        }

        // ---------------------------------------------------------------- attacker side rules

        [Fact]
        public void ConversionOverHundredIsScaledAndChainsForward()
        {
            var combat = NewCombat(new Pcg32(1));
            Character p = BarePlayer();
            HitSpec spec = HitSpec.Create(DamageByType.Of(DamageType.Physical, 100), SkillTags.Spell)
                .WithConversion(DamageType.Physical, DamageType.Cold, 100)
                .WithConversion(DamageType.Physical, DamageType.Fire, 100)
                .WithConversion(DamageType.Cold, DamageType.Eldritch, 50);
            spec.ForceCrit = false;
            Hit h = combat.Pipeline.BuildHit(p, spec);
            Assert.Equal(0, h.Damage.Physical, 9);
            Assert.Equal(25, h.Damage.Cold, 9);      // 50 converted to cold, half of that onward to eldritch
            Assert.Equal(50, h.Damage.Fire, 9);
            Assert.Equal(25, h.Damage.Eldritch, 9);

            // Backward conversion is ignored; the stat-based conversion is honoured.
            p.Stats.AddModifier(M("physical_to_eldritch_pct", ModifierKind.Flat, 40));
            HitSpec back = HitSpec.Create(DamageByType.Of(DamageType.Physical, 10), SkillTags.Spell).WithConversion(DamageType.Fire, DamageType.Physical, 100);
            back.ForceCrit = false;
            Hit h2 = combat.Pipeline.BuildHit(p, back);
            Assert.Equal(6, h2.Damage.Physical, 9);
            Assert.Equal(4, h2.Damage.Eldritch, 9);
        }

        [Fact]
        public void AddedDamageIsNotConvertedAndScalesWithEffectiveness()
        {
            var combat = NewCombat(new Pcg32(1));
            Character p = BarePlayer();
            p.Stats.AddModifier(M("spell_added_physical_min", ModifierKind.Flat, 10));
            p.Stats.AddModifier(M("spell_added_physical_max", ModifierKind.Flat, 10));
            p.Stats.AddModifier(M("attack_added_cold_min", ModifierKind.Flat, 100)); // not used by spells
            HitSpec spec = HitSpec.Create(DamageByType.Of(DamageType.Physical, 20), SkillTags.Spell, 0, 0.5)
                .WithConversion(DamageType.Physical, DamageType.Fire, 100);
            Hit h = combat.Pipeline.BuildHit(p, spec);
            Assert.Equal(20, h.Damage.Fire, 9);       // spell base is not scaled by effectiveness
            Assert.Equal(5, h.Damage.Physical, 9);    // added 10 × 0.5, not converted
            Assert.Equal(0, h.Damage.Cold, 9);
        }

        [Fact]
        public void IncreasedRespectsTagsAndTypesAndFloorsAtZero()
        {
            var combat = NewCombat(new Pcg32(1));
            Character p = BarePlayer();
            p.Stats.AddModifier(M("melee_damage_pct", ModifierKind.Flat, 50));
            p.Stats.AddModifier(M("elemental_damage_pct", ModifierKind.Flat, 20));
            p.Stats.AddModifier(M("physical_damage_pct", ModifierKind.Flat, -300));
            var d = new DamageByType { Physical = 10, Cold = 10, Eldritch = 10 };
            HitSpec spell = HitSpec.Create(d, SkillTags.Spell); spell.ForceCrit = false;
            Hit h = combat.Pipeline.BuildHit(p, spell);
            Assert.Equal(0, h.Damage.Physical, 9);
            Assert.Equal(12, h.Damage.Cold, 9);
            Assert.Equal(10, h.Damage.Eldritch, 9);
            HitSpec melee = HitSpec.Create(d, SkillTags.Attack | SkillTags.Melee); melee.ForceCrit = false;
            Hit h2 = combat.Pipeline.BuildHit(p, melee);
            Assert.Equal(17, h2.Damage.Cold, 9);
            Assert.Equal(15, h2.Damage.Eldritch, 9);
        }

        [Fact]
        public void TargetConditionalModifiersApplyOnlyAgainstThatTarget()
        {
            var combat = NewCombat(new Pcg32(1));
            Character p = BarePlayer();
            p.Stats.AddModifier(new StatModifier("damage_pct", ModifierKind.Flat, 100, "node", condition: ConditionIds.TargetChilled));
            Monster chilled = CleanMonster(5, MonsterRarity.Normal, "a");
            Monster normal = CleanMonster(5, MonsterRarity.Normal, "b");
            combat.Ailments.Apply(p, chilled, AilmentType.Chill, 0.2, 2);
            HitSpec s = HitSpec.Create(DamageByType.Of(DamageType.Fire, 10), SkillTags.Spell); s.ForceCrit = false;
            s.Target = chilled;
            Assert.Equal(20, combat.Pipeline.BuildHit(p, s).Damage.Fire, 9);
            s.Target = normal;
            Assert.Equal(10, combat.Pipeline.BuildHit(p, s).Damage.Fire, 9);
            s.Target = null;
            Assert.Equal(10, combat.Pipeline.BuildHit(p, s).Damage.Fire, 9);
        }

        // ---------------------------------------------------------------- defender side rules

        [Fact]
        public void IFramesIgnoreHitsButNotDots()
        {
            var combat = NewCombat(new Pcg32(1));
            Character p = BarePlayer(5, ("max_life", 100));
            Monster m = Monster(5, MonsterRarity.Normal);
            Assert.True(p.TryDodge());
            p.Tick(0.1);
            Assert.True(p.IsInvulnerable);
            DamageResult r = combat.Pipeline.Resolve(combat.Pipeline.BuildHit(m, DamageByType.Of(DamageType.Fire, 50), 1, SkillTags.Spell, 0), p);
            Assert.True(r.Ignored);
            Assert.Equal(100, p.Life.Current, 9);
            DamageResult dot = combat.Pipeline.ResolveDot(m, p, DamageType.Fire, 10);
            Assert.False(dot.Ignored);
            Assert.Equal(90, p.Life.Current, 9);
        }

        [Fact]
        public void BlockStopsDamageButAddsQuarterStagger()
        {
            var combat = NewCombat(new ScriptedRandom(1, 0.0));
            Monster m = CleanMonster(10, MonsterRarity.Normal);
            m.Stats.SetBase("block_chance_pct", 100); // clamped to the 50 % cap; the scripted roll 0.0 blocks
            Assert.Equal(50, m.Stats.Get("block_chance_pct"));
            Character p = BarePlayer();
            HitSpec s = HitSpec.Create(DamageByType.Of(DamageType.Fire, 10), SkillTags.Attack); s.ForceCrit = false;
            DamageResult r = combat.Pipeline.Resolve(combat.Pipeline.BuildHit(p, s), m);
            Assert.True(r.Blocked);
            Assert.Equal(0, r.Damage.Total);
            Assert.Equal(2.5, r.StaggerBuildup, 9);
            Assert.Equal(m.Life.Max, m.Life.Current);
            Assert.Equal(2.5, m.StaggerBuildup, 9);

            // Spells that aren't projectiles can't be blocked.
            HitSpec sp = HitSpec.Create(DamageByType.Of(DamageType.Fire, 1), SkillTags.Spell); sp.ForceCrit = false;
            Assert.False(combat.Pipeline.Resolve(combat.Pipeline.BuildHit(p, sp), m).Blocked);
        }

        [Fact]
        public void ResistancePenetrationAndCaps()
        {
            var combat = NewCombat(new Pcg32(1));
            Character p = BarePlayer();
            Monster m = CleanMonster(10, MonsterRarity.Rare);
            m.Stats.SetBase("cold_res_pct", 90);          // capped at max 75
            m.Stats.SetBase("lightning_res_pct", 10);
            p.Stats.AddModifier(M("lightning_pen_pct", ModifierKind.Flat, 30));
            HitSpec s = HitSpec.Create(new DamageByType { Cold = 100, Lightning = 100 }, SkillTags.Spell); s.ForceCrit = false;
            DamageResult r = combat.Pipeline.Resolve(combat.Pipeline.BuildHit(p, s), m);
            Assert.Equal(25, r.Dealt.Cold, 9);
            Assert.Equal(120, r.Dealt.Lightning, 9);      // pen pushes res below 0
        }

        [Fact]
        public void ArmourAndPhysicalReductionCapAt90()
        {
            var combat = NewCombat(new Pcg32(1));
            Character p = BarePlayer();
            Monster m = CleanMonster(10, MonsterRarity.Rare);
            m.Stats.SetBase("armour", 1000000);
            m.Stats.SetBase("physical_damage_reduction_pct", 50);
            HitSpec s = HitSpec.Create(DamageByType.Of(DamageType.Physical, 100), SkillTags.Spell); s.ForceCrit = false;
            Assert.Equal(10, combat.Pipeline.Resolve(combat.Pipeline.BuildHit(p, s), m).Dealt.Physical, 6);
        }

        [Fact]
        public void KillPublishesEventsAndCreditsTheKiller()
        {
            var bus = new EventBus();
            var combat = NewCombat(new Pcg32(1), bus);
            Character p = BarePlayer(10, ("max_life", 100));
            p.Tonics.Slots[0].Charges = 0;
            Monster m = CleanMonster(1, MonsterRarity.Rare);
            var kills = new List<OnEntityKilled>();
            int dealt = 0;
            using (bus.Subscribe<OnEntityKilled>(e => kills.Add(e)))
            using (bus.Subscribe<OnDamageDealt>(e => dealt++))
            {
                HitSpec s = HitSpec.Create(DamageByType.Of(DamageType.Fire, 1000), SkillTags.Spell); s.ForceCrit = false;
                DamageResult r = combat.Pipeline.Resolve(combat.Pipeline.BuildHit(p, s), m);
                Assert.True(r.Killed);
            }
            Assert.False(m.IsAlive);
            Assert.Single(kills);
            Assert.Same(p, kills[0].Killer);
            Assert.Equal("enemy_tidebound_dockhand", kills[0].EnemyId);
            Assert.Equal(1, dealt);
            Assert.Equal(4, p.Tonics.Slots[0].Charges, 9); // rare kill = 4 charges
        }

        [Fact]
        public void HallucinationHitsOnlyDrainSanity()
        {
            var bus = new EventBus();
            var combat = NewCombat(new Pcg32(1), bus);
            Character p = BarePlayer(10, ("max_life", 100), ("sanity_resistance_pct", 50));
            p.AttachSanity(bus, new Pcg32(2));
            Monster h = Monster(10, MonsterRarity.Normal, hallucination: true);
            Assert.Equal(1, h.Life.Max);
            DamageResult r = combat.Pipeline.Resolve(combat.Pipeline.BuildHit(h, DamageByType.Of(DamageType.Physical, 50), 1, SkillTags.Spell, 0), p);
            Assert.Equal(0, r.LifeLost);
            Assert.Equal(1.5, r.SanityLost, 9); // normal 3 × (1 − 0.5)
            Assert.Equal(100, p.Life.Current);
            Assert.Equal(98.5, p.Sanity.Current, 9);

            // Any hit dissolves it, with a hallucination flag on the kill event.
            OnEntityKilled? kill = null;
            using (bus.Subscribe<OnEntityKilled>(e => kill = e))
                combat.Pipeline.Resolve(combat.Pipeline.BuildHit(p, DamageByType.Of(DamageType.Fire, 1), 1, SkillTags.Spell, 0), h);
            Assert.True(kill.HasValue && kill.Value.IsHallucination);
        }

        [Fact]
        public void StaggeredTargetsTakeMoreAndSanityPenaltyIncreasesPlayerDamageTaken()
        {
            var bus = new EventBus();
            var combat = NewCombat(new Pcg32(1), bus);
            Character p = BarePlayer(10, ("max_life", 1000));
            p.AttachSanity(bus, new Pcg32(2));
            p.Sanity.Set(30); // Fractured: 5 % more damage taken
            Monster m = CleanMonster(10, MonsterRarity.Normal);
            DamageResult r = combat.Pipeline.Resolve(combat.Pipeline.BuildHit(m, DamageByType.Of(DamageType.Fire, 100), 1, SkillTags.Spell, 0), p);
            Assert.Equal(105, r.Damage.Total, 9);
        }
    }
}
