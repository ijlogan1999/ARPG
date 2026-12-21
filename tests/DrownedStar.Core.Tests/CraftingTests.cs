using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.Data;
using DrownedStar.Core.Items;
using DrownedStar.Core.Rng;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class CraftingTests
    {
        private static ItemGenerator Gen => ItemFixtures.Gen;
        private static GameDatabase Db => TestData.Db;
        private readonly ReagentCrafting _craft = new ReagentCrafting(ItemFixtures.Gen);
        private readonly Pcg32 _rng = new Pcg32(2024);

        private ItemInstance Item(string rarity, string baseId = "base_dockers_pea_coat", int ilvl = 15)
        {
            ItemInstance it = Gen.CreateFromBase(Db.ItemBases.Get(baseId), rarity, ilvl, _rng);
            it.Identified = true;
            return it;
        }

        [Fact]
        public void EveryReagentRule_HasATest() // guards against a new rule slipping in untested
        {
            var tested = new HashSet<string> { "identify", "upgrade_common_to_magic", "scour", "reroll_affixes", "remove_random_affix", "upgrade_magic_to_rare", "add_affix_rare", "hue_touch" };
            foreach (ReagentDef r in Db.Reagents) Assert.Contains(r.Rule, tested);
        }

        [Fact]
        public void Loupe_IdentifiesOnlyUnidentified_UniqueCostsSanity()
        {
            ItemInstance rare = Gen.CreateFromBase(Db.ItemBases.Get("base_iron_ring"), RarityIds.Rare, 8, _rng);
            Assert.False(rare.Identified);
            Assert.Equal(CraftOutcome.Unidentified, _craft.CanApply("reag_witch_glass", rare));
            CraftResult r = _craft.Apply("reag_loupe", rare, _rng);
            Assert.True(r.Success && r.Consumed && rare.Identified);
            Assert.Equal(0, r.SanityCost);
            Assert.Equal(CraftOutcome.NothingToDo, _craft.CanApply("reag_loupe", rare));
            ItemInstance uniq = Gen.CreateUnique("uniq_keepers_prism", 5, _rng);
            uniq.HueTouched = true; // the Loupe still works on Hue-Touched items
            r = _craft.Apply("reag_loupe", uniq, _rng);
            Assert.True(r.Success);
            Assert.Equal(3, r.SanityCost);
            Assert.Equal(CraftOutcome.NotEquipment, _craft.CanApply("reag_loupe", Gen.CreateReagent("reag_loupe", 1, _rng)));
        }

        [Fact]
        public void QuickeningInk_CommonToMagic()
        {
            ItemInstance it = Item(RarityIds.Common);
            Assert.Equal(CraftOutcome.WrongTarget, _craft.CanApply("reag_quickening_ink", Item(RarityIds.Magic)));
            CraftResult r = _craft.Apply("reag_quickening_ink", it, _rng);
            Assert.True(r.Consumed);
            Assert.Equal(RarityIds.Magic, it.Rarity);
            Assert.InRange(it.Affixes.Count, 1, 2);
            ItemGeneratorTests.AssertLegal(it, false);
        }

        [Fact]
        public void BrineWash_ScoursToCommon_KeepsImplicitsAndIlvl()
        {
            ItemInstance it = Item(RarityIds.Rare, "base_iron_ring", 12);
            var implicits = it.Implicits.Select(i => i.Values[0]).ToList();
            CraftResult r = _craft.Apply("reag_brine_wash", it, _rng);
            Assert.True(r.Consumed);
            Assert.Equal(RarityIds.Common, it.Rarity);
            Assert.Empty(it.Affixes);
            Assert.Null(it.RareName);
            Assert.Equal(12, it.ItemLevel);
            Assert.Equal(implicits, it.Implicits.Select(i => i.Values[0]).ToList());
            Assert.Equal(CraftOutcome.WrongTarget, _craft.CanApply("reag_brine_wash", it));
        }

        [Fact]
        public void WitchGlass_RerollsKeepingRarity()
        {
            for (int i = 0; i < 50; i++)
            {
                ItemInstance rare = Item(RarityIds.Rare);
                _craft.Apply("reag_witch_glass", rare, _rng);
                Assert.Equal(RarityIds.Rare, rare.Rarity);
                Assert.InRange(rare.Affixes.Count, 3, 6);
                ItemGeneratorTests.AssertLegal(rare, false);
                ItemInstance magic = Item(RarityIds.Magic);
                _craft.Apply("reag_witch_glass", magic, _rng);
                Assert.Equal(RarityIds.Magic, magic.Rarity);
                Assert.InRange(magic.Affixes.Count, 1, 2);
            }
            Assert.Equal(CraftOutcome.WrongTarget, _craft.CanApply("reag_witch_glass", Item(RarityIds.Common)));
            Assert.Equal(CraftOutcome.WrongTarget, _craft.CanApply("reag_witch_glass", Gen.CreateUnique("uniq_keepers_prism", 5, _rng).Also(u => u.Identified = true)));
        }

        [Fact]
        public void SaltOfUnmaking_RemovesOne_EvenToZero()
        {
            ItemInstance it = Item(RarityIds.Magic);
            int n = it.Affixes.Count;
            Assert.True(_craft.Apply("reag_salt_of_unmaking", it, _rng).Consumed);
            Assert.Equal(n - 1, it.Affixes.Count);
            while (it.Affixes.Count > 0) _craft.Apply("reag_salt_of_unmaking", it, _rng);
            Assert.Equal(RarityIds.Magic, it.Rarity); // rarity kept at 0 affixes
            CraftResult r = _craft.Apply("reag_salt_of_unmaking", it, _rng);
            Assert.Equal(CraftOutcome.NothingToDo, r.Outcome);
            Assert.False(r.Consumed);
        }

        [Fact]
        public void StarMetalFilings_MagicToRare_AtLeastThree_AddsAtLeastOne()
        {
            for (int i = 0; i < 50; i++)
            {
                ItemInstance it = Item(RarityIds.Magic);
                var before = it.Affixes.Select(a => a.AffixId).ToList();
                Assert.True(_craft.Apply("reag_star_metal_filings", it, _rng).Consumed);
                Assert.Equal(RarityIds.Rare, it.Rarity);
                Assert.Equal(3, it.Affixes.Count); // 1 or 2 -> 3
                Assert.All(before, id => Assert.Contains(it.Affixes, a => a.AffixId == id));
                Assert.False(string.IsNullOrEmpty(it.RareName));
                ItemGeneratorTests.AssertLegal(it, false);
            }
            Assert.Equal(CraftOutcome.WrongTarget, _craft.CanApply("reag_star_metal_filings", Item(RarityIds.Rare)));
        }

        [Fact]
        public void DrownedPearl_AddsToRareUnderSix_RespectsLimits()
        {
            ItemInstance it = Item(RarityIds.Rare, "base_coral_ring");
            while (_craft.CanApply("reag_drowned_pearl", it) == CraftOutcome.Applied)
            {
                int n = it.Affixes.Count;
                Assert.True(_craft.Apply("reag_drowned_pearl", it, _rng).Consumed);
                Assert.Equal(n + 1, it.Affixes.Count);
                ItemGeneratorTests.AssertLegal(it, false);
            }
            Assert.Equal(6, it.Affixes.Count);
            CraftResult r = _craft.Apply("reag_drowned_pearl", it, _rng);
            Assert.False(r.Consumed);
            Assert.Equal(CraftOutcome.NothingToDo, r.Outcome);
            Assert.Equal(CraftOutcome.WrongTarget, _craft.CanApply("reag_drowned_pearl", Item(RarityIds.Magic)));
        }

        [Fact]
        public void HueShard_AllOutcomes_MarkHueTouched_CostSanity_AndLockReagents()
        {
            var seen = new Dictionary<string, int>();
            for (int i = 0; i < 400; i++)
            {
                ItemInstance it = Item(i % 2 == 0 ? RarityIds.Rare : RarityIds.Common, "base_iron_ring", 15);
                CraftResult r = _craft.Apply("reag_hue_shard", it, _rng);
                Assert.True(r.Consumed);
                Assert.Equal(5, r.SanityCost);
                Assert.True(it.HueTouched);
                seen[r.HueOutcome] = seen.TryGetValue(r.HueOutcome, out int v) ? v + 1 : 1;
                switch (r.HueOutcome)
                {
                    case "hue_implicit":
                        Assert.NotNull(it.HueImplicit);
                        break;
                    case "hue_reforge":
                        Assert.Equal(RarityIds.Rare, it.Rarity);
                        Assert.InRange(it.Affixes.Count, 4, 6);
                        Assert.Contains(it.Affixes, a => Db.Affixes.Get(a.AffixId).Eldritch);
                        ItemGeneratorTests.AssertLegal(it, false);
                        break;
                    case "hue_ascend":
                        Assert.True(it.Affixes.Any(a => a.Tier >= 0) || it.HueImplicit != null);
                        break;
                }
                foreach (ReagentDef rd in Db.Reagents)
                    if (rd.Rule != "identify") Assert.Equal(CraftOutcome.HueTouched, _craft.CanApply(rd.Id, it));
            }
            Assert.Equal(4, seen.Count);
            // Hue implicit replaces the base implicit in the item's stats.
            ItemInstance ring = Item(RarityIds.Common, "base_iron_ring");
            ring.HueImplicit = new AffixRoll { AffixId = "reag_hue_shard", Tier = 0, Values = { 12 } };
            var mods = new ItemStatCalculator(ItemFixtures.Catalog).GetModifiers(ring);
            Assert.Contains(mods, m => m.Stat == "eldritch_res_pct" && m.Value == 12);
            Assert.DoesNotContain(mods, m => m.Stat == "attack_added_physical_min");
        }

        [Fact]
        public void HueShard_UniqueReforge_GivesHueImplicit_AndAscendReachesT0()
        {
            ItemInstance u = Gen.CreateUnique("uniq_keepers_prism", 5, _rng);
            u.Identified = true;
            for (int i = 0; i < 100 && u.HueImplicit == null; i++)
            {
                u.HueTouched = false;
                _craft.Apply("reag_hue_shard", u, _rng);
                Assert.Empty(u.Affixes);
            }
            Assert.NotNull(u.HueImplicit);

            AffixDef life = Db.Affixes.Get("affix_max_life");
            AffixTier t0 = ReagentCrafting.SynthesizeT0(life);
            AffixTier t1 = life.Tiers.Single(t => t.Tier == 1), t2 = life.Tiers.Single(t => t.Tier == 2);
            Assert.Equal(t1.Stats[0].Min + (t1.Stats[0].Min - t2.Stats[0].Min), t0.Stats[0].Min);
            Assert.Equal(t1.Stats[0].Max + (t1.Stats[0].Max - t2.Stats[0].Max), t0.Stats[0].Max);

            bool reachedT0 = false;
            for (int i = 0; i < 300 && !reachedT0; i++)
            {
                ItemInstance it = Item(RarityIds.Magic, "base_coral_ring");
                it.Affixes.Clear();
                it.Affixes.Add(new AffixRoll { AffixId = "affix_max_life", Tier = 1, Values = { 60 } });
                CraftResult r = _craft.Apply("reag_hue_shard", it, _rng);
                if (r.HueOutcome != "hue_ascend") continue;
                Assert.Equal(0, it.Affixes[0].Tier);
                Assert.InRange(it.Affixes[0].Values[0], t0.Stats[0].Min, t0.Stats[0].Max);
                Assert.Contains(new ItemStatCalculator(ItemFixtures.Catalog).GetModifiers(it), m => m.Stat == "max_life" && m.Value == it.Affixes[0].Values[0]);
                reachedT0 = true;
            }
            Assert.True(reachedT0);
        }
    }

    internal static class TestExt
    {
        public static T Also<T>(this T x, System.Action<T> a) { a(x); return x; }
    }
}
