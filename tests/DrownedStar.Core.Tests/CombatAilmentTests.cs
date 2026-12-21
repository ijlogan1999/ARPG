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
    public class CombatAilmentTests
    {
        private static DamageResult HitOn(IDamageable target, IDamageSource source, DamageByType dealt, DamageByType? hitDamage = null, double[] flat = null) =>
            new DamageResult { Source = source, Target = target, Dealt = dealt, Damage = dealt, HitDamage = hitDamage ?? dealt, Tags = SkillTags.Spell, AilmentFlatChancePct = flat };

        // ---------------------------------------------------------------- MECHANICS 3.3 anchors

        [Fact]
        public void Anchor_ChillFrom10ColdAgainst76_1Is22_2Percent()
        {
            var c = NewCombat(new Pcg32(1));
            Assert.Equal(0.222, c.Ailments.ChillMagnitude(10, 76.1, 0), 3);

            Character p = BarePlayer();
            Monster m = CleanMonster(10, MonsterRarity.Normal);
            Assert.Equal(76.1, m.AilmentThreshold, 6);
            c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Cold, 10)));
            Assert.True(c.Ailments.Has(m, AilmentType.Chill));
            Assert.Equal(-22.2, m.Stats.Get("action_speed_pct"), 1);
            Assert.True(m.Conditions.IsActive(ConditionIds.TargetChilled));
            Assert.Equal(2.0, c.Ailments.Remaining(m, AilmentType.Chill), 9);

            // A weaker chill doesn't replace it; it expires after 2 s.
            c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Cold, 5)));
            Assert.Equal(0.222, c.Ailments.Magnitude(m, AilmentType.Chill), 3);
            c.Tick(2.0);
            Assert.False(c.Ailments.Has(m, AilmentType.Chill));
            Assert.Equal(0, m.Stats.Get("action_speed_pct"), 9);
            Assert.False(m.Conditions.IsActive(ConditionIds.TargetChilled));
        }

        [Fact]
        public void ChillBelowFivePercentIsIgnoredAndCappedAtThirty()
        {
            var c = NewCombat(new Pcg32(1));
            Assert.Equal(0, c.Ailments.ChillMagnitude(0.001, 76.1, 0));
            Assert.Equal(0.30, c.Ailments.ChillMagnitude(1000, 76.1, 0), 9);
        }

        [Fact]
        public void Anchor_FreezeOnNormalL10At38_05ColdThenImmunity()
        {
            var c = NewCombat(new Pcg32(1));
            Character p = BarePlayer();
            Monster m = CleanMonster(10, MonsterRarity.Normal);
            Assert.Equal(38.05, c.Ailments.FreezeThreshold(m), 6);
            c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Cold, 20)));
            c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Cold, 18)));
            Assert.False(c.Ailments.Has(m, AilmentType.Freeze));
            Assert.Equal(38, c.Ailments.Magnitude(m, AilmentType.Freeze), 9);
            c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Cold, 0.05)));
            Assert.True(c.Ailments.Has(m, AilmentType.Freeze));
            Assert.True(m.Conditions.IsActive(ActorConditionIds.Frozen));
            Assert.Equal(-30, m.Stats.Get("action_speed_pct"), 9); // counts as chilled at maximum

            c.Tick(1.0);
            Assert.False(c.Ailments.Has(m, AilmentType.Freeze));
            Assert.True(c.Ailments.IsFreezeImmune(m));
            c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Cold, 100)));
            Assert.False(c.Ailments.Has(m, AilmentType.Freeze));
            Assert.Equal(0, c.Ailments.Magnitude(m, AilmentType.Freeze));
            c.Tick(4.0);
            Assert.False(c.Ailments.IsFreezeImmune(m));
            c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Cold, 40)));
            Assert.True(c.Ailments.Has(m, AilmentType.Freeze));
        }

        [Fact]
        public void FreezeBuildupDecaysAfterDelay()
        {
            var c = NewCombat(new Pcg32(1));
            Character p = BarePlayer();
            Monster m = CleanMonster(10, MonsterRarity.Normal);
            c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Cold, 20)));
            c.Tick(1.5);
            Assert.Equal(20, c.Ailments.Magnitude(m, AilmentType.Freeze), 9);
            c.Tick(1.0);
            Assert.Equal(20 - 0.2 * 38.05, c.Ailments.Magnitude(m, AilmentType.Freeze), 6);
        }

        [Fact]
        public void UniqueAndBossFreezeThresholdGrowsPerFreezeAndResets()
        {
            var c = NewCombat(new Pcg32(1));
            Character p = BarePlayer();
            Monster m = CleanMonster(10, MonsterRarity.Unique);
            double baseT = c.Ailments.FreezeThreshold(m);
            c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Cold, baseT)));
            Assert.True(c.Ailments.Has(m, AilmentType.Freeze));
            Assert.Equal(0.6, c.Ailments.Remaining(m, AilmentType.Freeze), 9); // unique duration × 0.6
            Assert.Equal(2.0, c.Ailments.FreezeThresholdMultiplier(m), 9);
            c.Tick(0.6 + 4.0);
            c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Cold, baseT)));
            Assert.False(c.Ailments.Has(m, AilmentType.Freeze));
            c.Tick(20);
            Assert.Equal(1.0, c.Ailments.FreezeThresholdMultiplier(m), 9);
        }

        [Fact]
        public void PlayerFreezeIsCappedAndEnemiesCannotFreezeOrShockInActOne()
        {
            var c = NewCombat(new Pcg32(1));
            Character p = BarePlayer(10, ("max_life", 100));
            Monster m = CleanMonster(10, MonsterRarity.Normal);
            // D30: enemy cold doesn't build freeze, enemy lightning doesn't shock; chill still applies.
            c.Ailments.OnHitResolved(HitOn(p, m, new DamageByType { Cold = 1000, Lightning = 1000 }));
            Assert.False(c.Ailments.Has(p, AilmentType.Freeze));
            Assert.False(c.Ailments.Has(p, AilmentType.Shock));
            Assert.True(c.Ailments.Has(p, AilmentType.Chill));
            // A scripted freeze on the player is capped at 0.6 s.
            c.Ailments.Apply(null, p, AilmentType.Freeze, 1, 2.0);
            Assert.Equal(0.6, c.Ailments.Remaining(p, AilmentType.Freeze), 9);
            Assert.True(p.IsFrozen);
            Assert.False(p.TryDodge());
        }

        [Fact]
        public void Anchor_BurnFrom16_565FireIs3_313PerSecondAndOnlyStrongestTicks()
        {
            var c = NewCombat(new Pcg32(1));
            Assert.Equal(3.313, c.Ailments.BurnDps(16.565, new StatCollection(Registry), SkillTags.None), 3);

            Character p = BarePlayer();
            Monster m = CleanMonster(10, MonsterRarity.Rare);
            double life = m.Life.Current;
            c.Ailments.Apply(p, m, AilmentType.Burn, 10, 4);
            c.Ailments.Apply(p, m, AilmentType.Burn, 4, 6);
            Assert.Equal(2, c.Ailments.StoredDots(m, AilmentType.Burn));
            c.Tick(1.0);
            Assert.Equal(life - 10, m.Life.Current, 6);
            c.Tick(3.0);
            Assert.Equal(life - 40, m.Life.Current, 6);     // 16 ticks of the 10/s burn
            Assert.Equal(1, c.Ailments.StoredDots(m, AilmentType.Burn));
            c.Tick(2.0);
            Assert.Equal(life - 48, m.Life.Current, 6);     // then the weaker one for its last 2 s
            Assert.False(c.Ailments.Has(m, AilmentType.Burn));
        }

        [Fact]
        public void BurnProcsFromThresholdChanceAndStoresAtMostEight()
        {
            var c = NewCombat(new Pcg32(1));
            Character p = BarePlayer();
            Monster m = CleanMonster(10, MonsterRarity.Rare);
            for (int i = 1; i <= 10; i++)
                c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Fire, 1000 + i))); // dealt ≥ threshold → 100 %
            Assert.Equal(8, c.Ailments.StoredDots(m, AilmentType.Burn));
            Assert.Equal(0.2 * 1010, c.Ailments.Magnitude(m, AilmentType.Burn), 6);
            Assert.True(m.Conditions.IsActive(ConditionIds.TargetBurning));
            Assert.Equal(4 * 0.8, c.Ailments.Remaining(m, AilmentType.Burn), 9); // rare duration × 0.8
        }

        [Fact]
        public void BleedIsFlatChanceAndMitigatedOnlyByPhysicalReduction()
        {
            var c = NewCombat(new Pcg32(1));
            Character p = BarePlayer();
            Monster m = CleanMonster(10, MonsterRarity.Rare);
            m.Stats.SetBase("armour", 100000);
            m.Stats.SetBase("physical_damage_reduction_pct", 50);
            c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Physical, 50)));
            Assert.False(c.Ailments.Has(m, AilmentType.Bleed)); // no bleed chance
            p.Stats.AddModifier(M("bleed_chance_pct", ModifierKind.Flat, 100));
            p.Stats.AddModifier(M("damage_over_time_pct", ModifierKind.Flat, 100));
            c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Physical, 5), DamageByType.Of(DamageType.Physical, 50)));
            Assert.Equal(15, c.Ailments.Magnitude(m, AilmentType.Bleed), 9); // 15 % × 50 × 2
            double life = m.Life.Current;
            c.Tick(1.0);
            Assert.Equal(life - 7.5, m.Life.Current, 6);
            Assert.Equal(5 * 0.8 - 1, c.Ailments.Remaining(m, AilmentType.Bleed), 6);
        }

        [Fact]
        public void ShockIsStrongestOnlyCappedAndRaisesDamageTaken()
        {
            var c = NewCombat(new Pcg32(1));
            Character p = BarePlayer();
            Monster m = CleanMonster(10, MonsterRarity.Normal);
            c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Lightning, 500)));
            Assert.Equal(20, c.Ailments.Magnitude(m, AilmentType.Shock), 9);
            Assert.Equal(20, m.Stats.Get("damage_taken_pct"), 9);
            p.Stats.AddModifier(M("shock_effect_pct", ModifierKind.Flat, 500));
            c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Lightning, 500)));
            Assert.Equal(50, c.Ailments.Magnitude(m, AilmentType.Shock), 9);
            c.Tick(4.0);
            Assert.False(c.Ailments.Has(m, AilmentType.Shock));
            Assert.Equal(0, m.Stats.Get("damage_taken_pct"), 9);
        }

        [Fact]
        public void DreadStacksToThreeReplacesOldestAndAffectsMonstersAndPlayer()
        {
            var bus = new EventBus();
            var c = NewCombat(new Pcg32(1), bus);
            Character p = BarePlayer(10, ("max_life", 100));
            Monster m = CleanMonster(10, MonsterRarity.Normal);
            for (int i = 0; i < 3; i++) { c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Eldritch, 500))); c.Tick(0.5); }
            Assert.Equal(3, c.Ailments.DreadStacks(m));
            Assert.Equal(-24, m.Stats.Get("movement_speed_pct"), 9);
            Assert.Equal(0.85, m.Stats.GetMoreMultiplier("damage_pct"), 9);
            Assert.Equal(3.5, c.Ailments.Remaining(m, AilmentType.Dread), 9); // stacks at 2.5 / 3.0 / 3.5 s
            c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Eldritch, 500))); // 4th replaces the oldest
            Assert.Equal(3, c.Ailments.DreadStacks(m));
            Assert.Equal(4.0, c.Ailments.Remaining(m, AilmentType.Dread), 9);
            c.Tick(3.0);
            Assert.Equal(2, c.Ailments.DreadStacks(m)); // the 3.0 s stack expired

            // On the player: no less-damage, but a sanity drain per stack (applied by the SanitySystem).
            c.Ailments.OnHitResolved(HitOn(p, m, DamageByType.Of(DamageType.Eldritch, 500)));
            c.Ailments.OnHitResolved(HitOn(p, m, DamageByType.Of(DamageType.Eldritch, 500)));
            Assert.Equal(2, c.Ailments.DreadStacks(p));
            Assert.Equal(2.0, c.Ailments.DreadSanityDrainPerSecond(p), 9);
            Assert.Equal(1.0, p.Stats.GetMoreMultiplier("damage_pct"), 9);
        }

        [Fact]
        public void ThresholdChanceAvoidanceAndEvents()
        {
            var bus = new EventBus();
            var c = NewCombat(new Pcg32(1), bus);
            Character p = BarePlayer();
            Monster m = CleanMonster(10, MonsterRarity.Normal);
            Assert.Equal(50, c.Ailments.ThresholdChance(0, 38.05, 76.1, 1), 9);
            Assert.Equal(100, c.Ailments.ThresholdChance(0, 1000, 76.1, 1), 9);
            Assert.Equal(75, c.Ailments.ThresholdChance(0, 38.05, 76.1, 1.5), 9);

            m.Stats.SetBase("shock_avoid_pct", 100);
            var applied = new List<OnAilmentApplied>();
            using (bus.Subscribe<OnAilmentApplied>(e => applied.Add(e)))
            {
                c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Lightning, 1000)));
                c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Fire, 1000)));
            }
            Assert.False(c.Ailments.Has(m, AilmentType.Shock));
            Assert.Single(applied);
            Assert.Equal(AilmentType.Burn, applied[0].Ailment);
            Assert.Same(m, applied[0].Target);

            // Flat chance carried by the hit (an enemy attack's ailment_chance_pct).
            c.Ailments.OnHitResolved(HitOn(m, p, DamageByType.Of(DamageType.Physical, 1), flat: new double[] { 100, 0, 0, 0, 0, 0 }));
            Assert.True(c.Ailments.Has(m, AilmentType.Bleed));
        }

        [Fact]
        public void ClearRemovesEffectsAndDeadTargetsAreDropped()
        {
            var c = NewCombat(new Pcg32(1));
            Character p = BarePlayer();
            Monster m = CleanMonster(10, MonsterRarity.Normal);
            c.Ailments.Apply(p, m, AilmentType.Shock, 20, 4);
            c.Ailments.Apply(p, m, AilmentType.Dread, 0, 4);
            c.Ailments.Clear(m, AilmentType.Dread);
            Assert.False(c.Ailments.Has(m, AilmentType.Dread));
            Assert.True(c.Ailments.Has(m, AilmentType.Shock));
            c.Ailments.Clear(m);
            Assert.False(c.Ailments.Has(m, AilmentType.Shock));
            Assert.Equal(0, m.Stats.Get("damage_taken_pct"), 9);

            c.Ailments.Apply(p, m, AilmentType.Burn, 100000, 4);
            c.Tick(0.25);
            Assert.False(m.IsAlive);
            c.Tick(0.25);
            Assert.False(c.Ailments.Has(m, AilmentType.Burn));
        }

        [Fact]
        public void AilmentsAreRolledFromRealHitsThroughThePipeline()
        {
            var c = NewCombat(new Pcg32(9));
            Character p = BarePlayer();
            Monster m = CleanMonster(10, MonsterRarity.Normal);
            HitSpec s = HitSpec.Create(new DamageByType { Cold = 10, Fire = 1000 }, SkillTags.Spell); s.ForceCrit = false;
            DamageResult r = c.Pipeline.Resolve(c.Pipeline.BuildHit(p, s), new Monster(TestData.Db, null, 10, MonsterRarity.Normal, BigLife(), "x"));
            Assert.True(c.Ailments.Has(r.Target, AilmentType.Chill));
            Assert.True(c.Ailments.Has(r.Target, AilmentType.Burn));
        }

        private static StatCollection BigLife()
        {
            var s = new StatCollection(Registry);
            s.SetBase("max_life", 100000);
            return s;
        }
    }
}
