using System;
using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.Data;
using DrownedStar.Core.Items;
using DrownedStar.Core.Rng;
using Xunit;
using Xunit.Abstractions;

namespace DrownedStar.Core.Tests
{
    /// <summary>Shared item fixtures.</summary>
    internal static class ItemFixtures
    {
        private static readonly Lazy<ItemGenerator> _gen = new Lazy<ItemGenerator>(() => new ItemGenerator(TestData.Db));
        public static ItemGenerator Gen => _gen.Value;
        public static ItemCatalog Catalog => Gen.Catalog;
        public static GameDatabase Db => TestData.Db;
    }

    public class ItemGeneratorTests
    {
        private readonly ITestOutputHelper _out;
        public ItemGeneratorTests(ITestOutputHelper output) { _out = output; }

        private static ItemGenerator Gen => ItemFixtures.Gen;
        private static GameDatabase Db => ItemFixtures.Db;

        // Analytical ITEMS §9.3 distribution (no bonus): unique -> rare when no world unique can drop.
        private static double[] Expected(int ilvl)
        {
            var rw = Db.LootTablesData.Rules.RarityWeights;
            double curve = Math.Min(1, 0.4 + 0.06 * ilvl);
            double[] w = { rw.Common, rw.Magic, rw.Rare * curve, rw.Unique * curve };
            bool anyUnique = Db.Uniques.Any(u => u.WorldDrop && u.Weight > 0 && u.DropLevel <= ilvl);
            if (!anyUnique) { w[2] += w[3]; w[3] = 0; }
            double t = w.Sum();
            return w.Select(x => 100 * x / t).ToArray();
        }

        // design/items/ITEMS.md §13 printed simulator output (only 1000 items per ilvl, seed 1928: noisy).
        private static readonly Dictionary<int, double[]> SimFigures = new Dictionary<int, double[]>
        {
            { 1, new[] { 70.8, 27.3, 1.9, 0.0 } },
            { 8, new[] { 74.3, 22.2, 3.2, 0.3 } },
            { 15, new[] { 73.0, 22.3, 4.1, 0.6 } },
        };

        // design/items/sim_drops.py make_item() re-run with 100,000 items per ilvl (seed 1928, gunfighter).
        private static readonly Dictionary<int, double[]> SimLarge = new Dictionary<int, double[]>
        {
            { 1, new[] { 71.96, 25.69, 2.35, 0.0 } },
            { 8, new[] { 70.90, 24.70, 3.94, 0.45 } },
            { 15, new[] { 70.16, 24.93, 4.41, 0.51 } },
        };

        [Theory]
        [InlineData(1)]
        [InlineData(8)]
        [InlineData(15)]
        public void RarityDistribution_10000Items_MatchesFormulaAndSimulator(int ilvl)
        {
            var rng = new Pcg32(1928UL + (ulong)ilvl);
            var counts = new double[4];
            var cat = new Dictionary<string, int>();
            int magicAff = 0, magicN = 0, rareAff = 0, rareN = 0;
            var tiers = new int[6];
            const int N = 10000;
            for (int i = 0; i < N; i++)
            {
                ItemInstance it = Gen.Generate(ItemRollRequest.At(ilvl, 0, "gunfighter"), rng);
                counts[RarityIds.Rank(it.Rarity)]++;
                string c = Db.ItemBases.Get(it.DefinitionId).Category;
                cat[c] = cat.TryGetValue(c, out int v) ? v + 1 : 1;
                if (it.Rarity == RarityIds.Magic) { magicN++; magicAff += it.Affixes.Count; }
                if (it.Rarity == RarityIds.Rare) { rareN++; rareAff += it.Affixes.Count; }
                foreach (AffixRoll a in it.Affixes) tiers[a.Tier]++;
            }
            double[] pct = counts.Select(x => 100 * x / N).ToArray();
            double[] exp = Expected(ilvl);
            _out.WriteLine($"ilvl {ilvl}: common {pct[0]:F1}% magic {pct[1]:F1}% rare {pct[2]:F2}% unique {pct[3]:F2}%   (formula {exp[0]:F1}/{exp[1]:F1}/{exp[2]:F2}/{exp[3]:F2}; sim {string.Join("/", SimFigures[ilvl])})");
            _out.WriteLine("  category: " + string.Join("  ", cat.OrderByDescending(k => k.Value).Select(k => $"{k.Key} {100.0 * k.Value / N:F1}%")));
            _out.WriteLine($"  magic avg affixes {(double)magicAff / magicN:F2}; rare avg affixes {(double)rareAff / Math.Max(1, rareN):F2}");
            _out.WriteLine("  affix tiers: " + string.Join("  ", Enumerable.Range(1, 5).Select(t => $"T{t} {tiers[t]}")));

            // Formula: 10,000 samples -> about ±0.45 pt standard error on the magic share.
            Assert.InRange(pct[0], exp[0] - 1.6, exp[0] + 1.6);
            Assert.InRange(pct[1], exp[1] - 1.6, exp[1] + 1.6);
            Assert.InRange(pct[2], exp[2] - 0.6, exp[2] + 0.6);
            Assert.InRange(pct[3], exp[3] - 0.25, exp[3] + 0.25);
            // Reference simulator, large sample: same tolerances as the formula.
            double[] big = SimLarge[ilvl];
            Assert.InRange(pct[0], big[0] - 1.6, big[0] + 1.6);
            Assert.InRange(pct[1], big[1] - 1.6, big[1] + 1.6);
            Assert.InRange(pct[2], big[2] - 0.6, big[2] + 0.6);
            Assert.InRange(pct[3], big[3] - 0.25, big[3] + 0.25);
            // ITEMS.md's printed figures come from 1000-item samples (±1.4 pt standard error on common): within 5 / 1.5 / 0.6 points.
            double[] sim = SimFigures[ilvl];
            Assert.InRange(pct[0], sim[0] - 5, sim[0] + 5);
            Assert.InRange(pct[1], sim[1] - 5, sim[1] + 5);
            Assert.InRange(pct[2], sim[2] - 1.5, sim[2] + 1.5);
            Assert.InRange(pct[3], sim[3] - 0.6, sim[3] + 0.6);
            // Category weights 30/8/45/17 and affix-count weights (magic 1.6, rare ~4.17 expected).
            Assert.InRange(100.0 * cat["armour"] / N, 42, 48);
            Assert.InRange(100.0 * cat["weapon"] / N, 27, 33);
            Assert.InRange((double)magicAff / magicN, 1.5, 1.7);
            Assert.InRange((double)rareAff / rareN, 3.8, 4.5);
            if (ilvl < 4) Assert.Equal(0, tiers[1] + tiers[2] + tiers[3]);
            if (ilvl < 12) Assert.Equal(0, tiers[1]);
            if (ilvl == 15) Assert.InRange(100.0 * tiers[1] / tiers.Sum(), 5, 14);
        }

        [Theory]
        [InlineData(1)]
        [InlineData(5)]
        [InlineData(8)]
        [InlineData(12)]
        [InlineData(15)]
        public void GeneratedItems_AreAlwaysLegal(int ilvl)
        {
            var rng = new Pcg32(77UL + (ulong)ilvl);
            for (int i = 0; i < 3000; i++)
            {
                ItemInstance it = Gen.Generate(new ItemRollRequest { ItemLevel = ilvl, RarityBonusPct = 300, ClassId = "zealot" }, rng);
                AssertLegal(it);
            }
        }

        /// <summary>Checks every ITEMS rule an item must satisfy.</summary>
        internal static void AssertLegal(ItemInstance it, bool freshDrop = true)
        {
            ItemBaseDef b = Db.ItemBases.Get(it.DefinitionId);
            Assert.StartsWith("it_", it.InstanceId);
            Assert.True(b.DropLevel <= it.ItemLevel, $"{b.Id} drop level {b.DropLevel} > ilvl {it.ItemLevel}");
            Assert.Equal(b.Implicits.Count, it.Implicits.Count);
            for (int i = 0; i < b.Implicits.Count; i++)
                Assert.InRange(it.Implicits[i].Values[0], b.Implicits[i].Min, b.Implicits[i].Max);
            if (freshDrop) Assert.Equal(it.Rarity == RarityIds.Rare || it.Rarity == RarityIds.Unique, !it.Identified);
            if (it.Rarity == RarityIds.Unique)
            {
                UniqueDef u = Db.Uniques.Get(it.UniqueId);
                Assert.Equal(u.Base, b.Id);
                Assert.Empty(it.Affixes);
                Assert.Equal(u.Mods.Count, it.UniqueMods.Values.Count);
                for (int i = 0; i < u.Mods.Count; i++) Assert.InRange(it.UniqueMods.Values[i], u.Mods[i].Min, u.Mods[i].Max);
                return;
            }
            Assert.Null(it.UniqueId);
            var (pl, sl) = Gen.AffixLimits(it.Rarity);
            int p = 0, s = 0;
            var groups = new HashSet<string>();
            foreach (AffixRoll r in it.Affixes)
            {
                AffixDef a = Db.Affixes.Get(r.AffixId);
                if (a.Type == "prefix") p++; else s++;
                Assert.True(groups.Add(a.Group), $"duplicate group {a.Group} on {b.Id}");
                Assert.True(Gen.AffixAllowedOnBase(a, b), $"{a.Id} not allowed on {b.Id}");
                AffixTier t = a.Tiers.Single(x => x.Tier == r.Tier);
                Assert.True(t.Ilvl <= it.ItemLevel, $"{a.Id} T{r.Tier} needs ilvl {t.Ilvl} > {it.ItemLevel}");
                double m = Gen.AffixMultiplier(a, b);
                Assert.Equal(t.Stats.Count, r.Values.Count);
                for (int i = 0; i < t.Stats.Count; i++)
                    Assert.InRange(r.Values[i], Math.Floor(t.Stats[i].Min * m - 0.051), Math.Ceiling(t.Stats[i].Max * m + 0.051));
            }
            Assert.True(p <= pl && s <= sl, $"{it.Rarity} {b.Id} has {p}P/{s}S");
            if (it.Rarity == RarityIds.Magic) Assert.InRange(it.Affixes.Count, 1, 2);
            if (it.Rarity == RarityIds.Rare)
            {
                Assert.InRange(it.Affixes.Count, 1, 6);
                Assert.False(string.IsNullOrEmpty(it.RareName));
                Assert.False(ItemFixtures.Catalog.IsUniqueName(it.RareName));
            }
            if (it.Rarity == RarityIds.Common) Assert.Empty(it.Affixes);
        }

        [Fact]
        public void Generation_IsDeterministicPerSeed()
        {
            string Dump(ulong seed)
            {
                var rng = new Pcg32(seed);
                var l = new List<string>();
                for (int i = 0; i < 200; i++)
                {
                    var it = Gen.Generate(ItemRollRequest.At(10, 200, "occult_scholar"), rng);
                    l.Add(Newtonsoft.Json.JsonConvert.SerializeObject(it));
                }
                return string.Join("\n", l);
            }
            Assert.Equal(Dump(42), Dump(42));
            Assert.NotEqual(Dump(42), Dump(43));
        }

        [Fact]
        public void EveryUnique_CreatesValidItem_AndWorldDropsRespectGates()
        {
            var rng = new Pcg32(5);
            foreach (UniqueDef u in Db.Uniques)
            {
                Assert.True(Db.ItemBases.Contains(u.Base), $"{u.Id} base {u.Base} missing");
                ItemInstance it = Gen.CreateUnique(u.Id, 15, rng);
                AssertLegal(it);
                Assert.False(it.Identified);
                Assert.Equal("Unexamined " + Db.ItemBases.Get(u.Base).Name, ItemFixtures.Catalog.DisplayName(it));
                it.Identified = true;
                Assert.Equal(u.Name, ItemFixtures.Catalog.DisplayName(it));
                foreach (EffectRef e in u.Effects) Assert.True(Db.UniqueEffects.Contains(e.EffectId), $"{u.Id} effect {e.EffectId} unregistered");
            }
            for (int i = 0; i < 2000; i++)
            {
                UniqueDef u = Gen.PickWorldUnique(5, null, rng);
                Assert.NotNull(u);
                Assert.True(u.WorldDrop && u.DropLevel <= 5);
            }
            Assert.Null(Gen.PickWorldUnique(1, null, rng));
        }

        [Fact]
        public void RarityFloor_And_Bonus()
        {
            var rng = new Pcg32(9);
            for (int i = 0; i < 500; i++) Assert.NotEqual(RarityIds.Common, Gen.RollRarity(5, 0, RarityIds.Magic, 1, rng));
            for (int i = 0; i < 500; i++) Assert.True(RarityIds.Rank(Gen.RollRarity(5, 0, RarityIds.Rare, 1, rng)) >= 2);
            int RaresWith(double bonus)
            {
                var r = new Pcg32(11);
                int n = 0;
                for (int i = 0; i < 20000; i++) if (Gen.RollRarity(10, bonus, null, 1, r) == RarityIds.Rare) n++;
                return n;
            }
            // +100% doubles magic/rare/unique weights; commons stay: rare share 4.5% -> 6.9% (x1.54).
            int r0 = RaresWith(0), r100 = RaresWith(100);
            Assert.True(r100 > r0 * 1.4 && r100 < r0 * 1.7, $"rares {r0} -> {r100}");
        }

        [Fact]
        public void SmartLoot_FavoursClassPrimaryAttribute()
        {
            int Count(string cls)
            {
                var rng = new Pcg32(3);
                int n = 0;
                for (int i = 0; i < 20000; i++)
                {
                    ItemBaseDef b = Gen.PickBase(15, cls, "armour", false, rng);
                    if ((b.AttrReq.Dex ?? 0) > 0) n++;
                }
                return n;
            }
            Assert.True(Count("gunfighter") > Count("zealot") * 1.2);
        }

        [Fact]
        public void ClassAppropriateWeapon_UsesNativeWeaponClasses()
        {
            var rng = new Pcg32(4);
            var native = new HashSet<string>(Db.Classes.Get("zealot").NativeWeapons.MainHand.Concat(Db.Classes.Get("zealot").NativeWeapons.TwoHand));
            for (int i = 0; i < 300; i++)
            {
                ItemBaseDef b = Gen.PickBase(15, "zealot", "weapon", true, rng);
                Assert.Contains(b.ItemClass, native);
            }
        }

        [Fact]
        public void Multipliers_TwoHandBodyAndTommyGun()
        {
            Assert.Equal(1.7, Gen.AffixMultiplier(Db.Affixes.Get("affix_local_added_phys"), Db.ItemBases.Get("base_railway_sledge")), 6);
            Assert.Equal(1.0, Gen.AffixMultiplier(Db.Affixes.Get("affix_local_added_phys"), Db.ItemBases.Get("base_police_nightstick")), 6);
            Assert.Equal(1.5, Gen.AffixMultiplier(Db.Affixes.Get("affix_local_armour"), Db.ItemBases.Get("base_dockers_pea_coat")), 6);
            Assert.Equal(1.5, Gen.AffixMultiplier(Db.Affixes.Get("affix_local_armour"), Db.ItemBases.Get("base_hatch_cover")), 6);
            Assert.Equal(5.0, Gen.AffixMultiplier(Db.Affixes.Get("affix_local_chambers"), Db.ItemBases.Get("base_drum_tommy_gun")), 6);
        }

        [Fact]
        public void Names_MagicAndRare()
        {
            var rng = new Pcg32(21);
            var b = Db.ItemBases.Get("base_police_nightstick");
            var it = Gen.CreateFromBase(b, RarityIds.Magic, 10, rng);
            it.Affixes.Clear();
            it.Affixes.Add(new AffixRoll { AffixId = "affix_local_added_phys", Tier = 3, Values = { 4, 9 } });
            it.Affixes.Add(new AffixRoll { AffixId = "affix_life_on_kill", Tier = 3, Values = { 6 } });
            Assert.Equal("Riveted Police Nightstick of the Butcher", ItemFixtures.Catalog.DisplayName(it));
            var firstWords = new HashSet<string>(Db.NameLists.RareItemFirst);
            var gunWords = new HashSet<string>(Db.NameLists.RareItemSecond.Single(g => g.Group == "firearm").Words);
            for (int i = 0; i < 200; i++)
            {
                string n = Gen.GenerateRareName(Db.ItemBases.Get("base_service_revolver"), rng);
                string first = firstWords.First(f => n.StartsWith(f + " "));
                Assert.Contains(n.Substring(first.Length + 1), gunWords);
            }
        }

        [Fact]
        public void Tonics_CommonOrMagic_WithLegalAffixes()
        {
            var rng = new Pcg32(8);
            int magic = 0;
            for (int i = 0; i < 2000; i++)
            {
                ItemInstance t = Gen.CreateRandomTonic(4, rng);
                TonicBaseDef b = Db.Tonics.Get(t.DefinitionId);
                Assert.True(b.DropLevel <= 4);
                Assert.Equal(b.MaxCharges, t.Charges);
                if (t.Rarity == RarityIds.Magic)
                {
                    magic++;
                    Assert.InRange(t.Affixes.Count, 1, 2);
                    Assert.True(t.Affixes.Count(a => Db.TonicAffixes.Get(a.AffixId).Type == "prefix") <= 1);
                    foreach (var a in t.Affixes) Assert.True(Db.TonicAffixes.Get(a.AffixId).Ilvl <= 4);
                }
            }
            Assert.InRange(magic / 20.0, 22, 28);
        }
    }
}
