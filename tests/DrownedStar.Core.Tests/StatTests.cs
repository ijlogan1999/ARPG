using System;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Progression;
using DrownedStar.Core.Sanity;
using DrownedStar.Core.Stats;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class StatTests
    {
        private static readonly Lazy<StatRegistry> _registry = new Lazy<StatRegistry>(() => StatRegistry.FromDatabase(TestData.Db));
        private static StatRegistry Registry => _registry.Value;

        private static StatModifier M(string stat, ModifierKind kind, double v, string src = "test", SkillTags tags = SkillTags.None, string cond = null, int prio = 0)
            => new StatModifier(stat, kind, v, src, tags, cond, prio);

        // ---------------------------------------------------------------- MECHANICS 1.4 unit-test anchors

        [Fact]
        public void Anchor_ScalableFormula_92_4()
        {
            var reg = new StatRegistry(new[] { new StatDefinition("x", StatKind.Scalable) });
            var s = new StatCollection(reg);
            s.SetBase("x", 50);
            s.AddModifiers(new[]
            {
                M("x", ModifierKind.Flat, 10), M("x", ModifierKind.Flat, 10),
                M("x", ModifierKind.Increased, 20), M("x", ModifierKind.Increased, 30),
                M("x", ModifierKind.More, 10), M("x", ModifierKind.More, -20),
            });
            Assert.Equal(92.4, s.Get("x"), 9);
        }

        [Fact]
        public void Anchor_IntegerMaxLifeFloorsTo92()
        {
            var s = new StatCollection(Registry);
            s.SetBase("max_life", 50);
            s.AddModifiers(new[]
            {
                M("max_life", ModifierKind.Flat, 10), M("max_life", ModifierKind.Flat, 10),
                M("max_life", ModifierKind.Increased, 20), M("max_life", ModifierKind.Increased, 30),
                M("max_life", ModifierKind.More, 10), M("max_life", ModifierKind.More, -20),
            });
            Assert.Equal(92, s.Get("max_life"));
            Assert.Equal(92, s.GetInt("max_life"));
        }

        [Fact]
        public void Anchor_OverridesTieGoesToSmallerValue_30()
        {
            var s = new StatCollection(Registry);
            s.SetBase("max_life", 50);
            s.AddModifier(M("max_life", ModifierKind.Flat, 10));
            s.AddModifier(M("max_life", ModifierKind.Increased, 50));
            s.AddModifier(M("max_life", ModifierKind.Override, 40));
            s.AddModifier(M("max_life", ModifierKind.Override, 30));
            Assert.Equal(30, s.Get("max_life"));
            s.AddModifier(M("max_life", ModifierKind.Override, 45, prio: 1));
            Assert.Equal(45, s.Get("max_life"));
        }

        [Fact]
        public void Anchor_ElementalShorthandAndResistanceCap_60()
        {
            var s = new StatCollection(Registry);
            s.AddModifier(M("fire_res_pct", ModifierKind.Flat, 40));
            s.AddModifier(M("elemental_res_pct", ModifierKind.Flat, 20));
            Assert.Equal(60, s.Get("fire_res_pct"));
            Assert.Equal(20, s.Get("cold_res_pct"));
            Assert.Equal(0, s.Get("eldritch_res_pct"));
            Assert.Equal(75, s.Get("max_fire_res_pct"));
            Assert.Equal(60, s.GetEffectiveResistance("fire"));
            s.AddModifier(M("fire_res_pct", ModifierKind.Flat, 30));
            Assert.Equal(75, s.GetEffectiveResistance("fire"));
            s.AddModifier(M("max_elemental_res_pct", ModifierKind.Flat, 5));
            Assert.Equal(80, s.GetEffectiveResistance("fire"));
        }

        // ---------------------------------------------------------------- rules

        [Fact]
        public void RegistryDefaultsAndClampsComeFromStatsJson()
        {
            var s = new StatCollection(Registry);
            Assert.Equal(150, s.Get("crit_multiplier_pct"));
            Assert.Equal(4, s.Get("will_regen_pct"));
            Assert.Equal(100, s.Get("max_sanity"));
            s.AddModifier(M("max_sanity", ModifierKind.Flat, 40));
            Assert.Equal(100, s.Get("max_sanity")); // max 100
            s.AddModifier(M("sanity_resistance_pct", ModifierKind.Flat, 90));
            Assert.Equal(75, s.Get("sanity_resistance_pct")); // max 75
            s.AddModifier(M("block_chance_pct", ModifierKind.Flat, 70));
            Assert.Equal(50, s.Get("block_chance_pct"));
        }

        [Fact]
        public void AttributesInjectDerivedModifiersAndInvalidateDependents()
        {
            StatCollection s = CharacterStatsFactory.CreatePlayer(TestData.Db, Registry, "gunfighter", 1);
            Assert.Equal(24, s.Get("dex"));
            Assert.Equal(24 * 2 + 30, s.Get("evasion"));          // +2 evasion per dex, +30 class base mod
            Assert.Equal(24 * 0.2, s.Get("projectile_damage_pct"), 9);
            Assert.Equal(Math.Floor(48 + 14 * 0.5), s.Get("max_life")); // base_life + 0.5 per str
            Assert.Equal(26 + 12 * 0.5, s.Get("max_will"));
            Assert.Equal(10, s.Get("sanity_resistance_pct"));

            s.AddModifier(M("dex", ModifierKind.Flat, 10, "ring"));
            Assert.Equal(34 * 2 + 30, s.Get("evasion"));
            s.RemoveModifiersFromSource("ring");
            Assert.Equal(78, s.Get("evasion"));

            CharacterStatsFactory.ApplyLevel(s, TestData.Db.Classes.Get("gunfighter"), 10);
            Assert.Equal(24 + 27, s.Get("dex"));
            Assert.Equal(48 + 90 + Math.Floor((14 + 9) * 0.5), s.Get("max_life"));
        }

        [Fact]
        public void IntellectGivesIncreasedWard()
        {
            var s = new StatCollection(Registry);
            s.SetBase("max_ward", 100);
            s.SetBase("int", 50);
            Assert.Equal(110, s.Get("max_ward"), 9); // 50 × 0.2 % increased
        }

        [Fact]
        public void TaggedModifiersApplyOnlyToMatchingQueries()
        {
            var s = new StatCollection(Registry);
            s.AddModifier(M("damage_pct", ModifierKind.Flat, 10));
            s.AddModifier(M("damage_pct", ModifierKind.Flat, 25, tags: SkillTags.Projectile));
            Assert.Equal(10, s.Get("damage_pct"));
            Assert.Equal(35, s.Get("damage_pct", SkillTags.Attack | SkillTags.Projectile));
            Assert.Equal(10, s.Get("damage_pct", SkillTags.Spell));
        }

        [Fact]
        public void ConditionalModifiersFollowConditionStateWithCaching()
        {
            var cond = new ConditionState();
            var s = new StatCollection(Registry, cond);
            s.AddModifier(M("crit_chance_pct", ModifierKind.Flat, 50, cond: ConditionIds.RecentlyDodged));
            Assert.Equal(0, s.Get("crit_chance_pct"));
            cond.Set(ConditionIds.RecentlyDodged, true);
            Assert.Equal(50, s.Get("crit_chance_pct"));
            cond.Set(ConditionIds.RecentlyDodged, false);
            Assert.Equal(0, s.Get("crit_chance_pct"));
        }

        [Fact]
        public void CacheIsInvalidatedByEveryKindOfChange()
        {
            var s = new StatCollection(Registry);
            int changes = 0;
            s.Changed += _ => changes++;
            Assert.Equal(0, s.Get("armour"));
            var m = M("armour", ModifierKind.Flat, 100, "helm");
            s.AddModifier(m);
            Assert.Equal(100, s.Get("armour"));
            s.AddModifier(M("armour", ModifierKind.Increased, 50, "node_a"));
            Assert.Equal(150, s.Get("armour"));
            Assert.True(s.RemoveModifier(m));
            Assert.Equal(0, s.Get("armour"));
            s.SetBase("armour", 20);
            Assert.Equal(30, s.Get("armour"));
            Assert.Equal(1, s.RemoveModifiersFromSource("node_a"));
            Assert.Equal(20, s.Get("armour"));
            Assert.Equal(5, changes);
        }

        [Fact]
        public void IncreasedOnAdditiveStatIsRejected()
        {
            var s = new StatCollection(Registry);
            Assert.Throws<InvalidOperationException>(() => s.AddModifier(M("fire_res_pct", ModifierKind.Increased, 10)));
            Assert.Throws<System.Collections.Generic.KeyNotFoundException>(() => s.AddModifier(M("not_a_stat", ModifierKind.Flat, 1)));
        }

        [Fact]
        public void FlagAndOverrideKindStats()
        {
            var s = new StatCollection(Registry);
            Assert.False(s.IsSet("keystone_unbound_mind"));
            s.AddModifier(M("keystone_unbound_mind", ModifierKind.Flat, 1, "node_k"));
            Assert.True(s.IsSet("keystone_unbound_mind"));
            Assert.Equal(100, s.Get("sanity_restore_cap"));
            s.AddModifier(M("sanity_restore_cap", ModifierKind.Flat, 60, "a"));
            s.AddModifier(M("sanity_restore_cap", ModifierKind.Flat, 80, "b"));
            Assert.Equal(60, s.Get("sanity_restore_cap")); // lowest cap wins
        }

        [Fact]
        public void MoreOnAdditiveStatsIsExposedSeparately()
        {
            var s = new StatCollection(Registry);
            s.AddModifier(M("projectile_damage_pct", ModifierKind.Flat, 30));
            s.AddModifier(M("projectile_damage_pct", ModifierKind.More, 25, tags: SkillTags.Projectile));
            s.AddModifier(M("projectile_damage_pct", ModifierKind.More, -20));
            Assert.Equal(30, s.Get("projectile_damage_pct"));
            Assert.Equal(1.25 * 0.8, s.GetMoreMultiplier("projectile_damage_pct", SkillTags.Projectile), 9);
            Assert.Equal(0.8, s.GetMoreMultiplier("projectile_damage_pct"), 9);
        }

        // ---------------------------------------------------------------- MECHANICS worked examples (stat side)

        /// <summary>
        /// Worked example A (MECHANICS 2.4), computed with Core stat queries. The arithmetic between queries is a
        /// reference for the Gameplay DamagePipeline, which must reproduce the same numbers.
        /// </summary>
        [Fact]
        public void WorkedExampleA_PlayerHit()
        {
            var db = TestData.Db;
            var cond = new ConditionState();
            var rules = new SanityRules(db);
            var p = new StatCollection(Registry, cond);
            p.AddModifiers(rules.CreateThresholdModifiers());
            SanityRules.ApplyConditions(cond, rules.StateFor(40)); // Fractured
            Assert.Equal(SanityState.Fractured, rules.StateFor(40));

            p.AddModifier(M("damage_pct", ModifierKind.Flat, 10));
            p.AddModifier(M("projectile_damage_pct", ModifierKind.Flat, 30));
            p.AddModifier(M("physical_damage_pct", ModifierKind.Flat, 15));
            p.AddModifier(M("eldritch_damage_pct", ModifierKind.Flat, 20));
            p.AddModifier(M("projectile_damage_pct", ModifierKind.More, 25, "glyph", SkillTags.Projectile));
            p.AddModifier(M("crit_chance_pct", ModifierKind.Flat, 40));
            SkillTags tags = SkillTags.Attack | SkillTags.Projectile;

            double Inc(string typeStat) => 1 + p.Sum(tags, "damage_pct", typeStat, "projectile_damage_pct", "attack_damage_pct") / 100;
            Assert.Equal(1.55, Inc("physical_damage_pct"), 9);
            Assert.Equal(1.60, Inc("eldritch_damage_pct"), 9);
            Assert.Equal(1.40, 1 + p.Sum(tags, "damage_pct", "fire_damage_pct", "elemental_damage_pct", "projectile_damage_pct") / 100, 9);
            double more = p.GetMoreMultiplier("damage_pct", tags) * p.GetMoreMultiplier("projectile_damage_pct", tags);
            Assert.Equal(1.45, more, 9);
            double critChance = (5 + p.Get("crit_chance_base", tags)) * (1 + p.Get("crit_chance_pct", tags) / 100);
            Assert.Equal(9.8, critChance, 9);
            double critMult = p.Get("crit_multiplier_pct", tags) / 100;
            Assert.Equal(1.70, critMult, 9);

            // Reference pipeline (base -> conversion -> added -> increased -> more -> crit).
            double phys = 12 * 1.2, eld = 0, fire = 0;
            eld += phys * 0.5; phys *= 0.5;
            fire += 4 * 1.2;
            phys *= Inc("physical_damage_pct"); eld *= Inc("eldritch_damage_pct"); fire *= 1.40;
            phys *= more; eld *= more; fire *= more;
            phys *= critMult; eld *= critMult; fire *= critMult;
            Assert.Equal(27.509, phys, 3);
            Assert.Equal(28.397, eld, 3);
            Assert.Equal(16.565, fire, 3);

            // Target: rare level-10 monster, armour 120, fire res 20, shocked (20 %) and staggered (20 % more).
            var target = new StatCollection(Registry);
            target.SetBase("armour", 120);
            target.SetBase("fire_res_pct", 20);
            double dr = target.Get("armour") / (target.Get("armour") + 10 * phys);
            Assert.Equal(0.3037, dr, 4);
            double physAfter = phys * (1 - dr);
            double fireAfter = fire * (1 - target.GetEffectiveResistance("fire") / 100);
            double eldAfter = eld * (1 - target.GetEffectiveResistance("eldritch") / 100);
            Assert.Equal(60.803, physAfter + fireAfter + eldAfter, 3);
            double taken = (1 + (target.Get("damage_taken_pct") + 20) / 100) * 1.20;
            Assert.Equal(87.556, (physAfter + fireAfter + eldAfter) * taken, 2);

            // Ailment threshold and chances (MECHANICS 2.4).
            double threshold = new MonsterScaling(db).AilmentThreshold(10, MonsterRarity.Rare);
            Assert.Equal(190.25, threshold, 6);
            Assert.Equal(6.97, 100 * fireAfter / threshold, 2);
            Assert.Equal(14.93, 100 * eldAfter / threshold, 2);
        }

        /// <summary>Worked example B (MECHANICS 2.5): player at Mad takes 40 eldritch + 15 physical.</summary>
        [Fact]
        public void WorkedExampleB_PlayerTakesDamage()
        {
            var cond = new ConditionState();
            var rules = new SanityRules(TestData.Db);
            var p = new StatCollection(Registry, cond);
            p.AddModifiers(rules.CreateThresholdModifiers());
            SanityRules.ApplyConditions(cond, SanityState.Mad);
            p.SetBase("max_life", 230);
            p.SetBase("armour", 200);
            p.SetBase("eldritch_res_pct", 20);
            p.SetBase("sanity_resistance_pct", 25);

            double takenMore = p.GetMoreMultiplier("damage_taken_pct");
            Assert.Equal(1.12, takenMore, 9);
            double phys = 15 * (1 - p.Get("armour") / (p.Get("armour") + 10 * 15)) * takenMore;
            double eld = 40 * (1 - p.GetEffectiveResistance("eldritch") / 100) * takenMore;
            Assert.Equal(7.20, phys, 2);
            Assert.Equal(35.84, eld, 2);
            double sanityLoss = 20 * eld / p.Get("max_life") * (1 + p.Get("eldritch_sanity_ratio_pct") / 100) * (1 - p.Get("sanity_resistance_pct") / 100);
            Assert.Equal(2.337, sanityLoss, 3);
            var ward = new Resource(30);
            var life = new Resource(230);
            double total = phys + eld;
            double absorbed = Math.Min(ward.Current, total);
            ward.Add(-absorbed);
            life.Add(-(total - absorbed));
            Assert.Equal(13.04, 230 - life.Current, 2);

            // At Lucid the penalty disappears.
            SanityRules.ApplyConditions(cond, SanityState.Lucid);
            Assert.Equal(1.0, p.GetMoreMultiplier("damage_taken_pct"), 9);
        }

        /// <summary>Worked example C (MECHANICS 2.6): evasion entropy against monster accuracy from progression.json.</summary>
        [Fact]
        public void WorkedExampleC_EvasionEntropy()
        {
            double accuracy = new MonsterScaling(TestData.Db).Accuracy(10);
            Assert.Equal(150, accuracy);
            double evade = Math.Min(Math.Max(250 / (250 + 3 * accuracy), 0), 0.75);
            double hitPct = 100 * (1 - evade);
            Assert.Equal(64.29, hitPct, 2);
            double entropy = 50;
            var results = new System.Collections.Generic.List<bool>();
            for (int i = 0; i < 5; i++)
            {
                entropy += hitPct;
                if (entropy >= 100) { entropy -= 100; results.Add(true); } else results.Add(false);
            }
            Assert.Equal(new[] { true, false, true, true, false }, results);
        }
    }
}
