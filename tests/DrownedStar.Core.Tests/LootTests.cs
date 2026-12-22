using System;
using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Items;
using DrownedStar.Core.Loot;
using DrownedStar.Core.Rng;
using Xunit;
using Xunit.Abstractions;

namespace DrownedStar.Core.Tests
{
    public class LootTests
    {
        private readonly ITestOutputHelper _out;
        public LootTests(ITestOutputHelper output) { _out = output; }

        private static readonly LootDropper Dropper = new LootDropper(ItemFixtures.Gen);

        private static LootContext Ctx(int level, string cls = "gunfighter", bool unseen = false, SanityState s = SanityState.Lucid, bool firstKill = false) =>
            new LootContext { AreaLevel = level, PlayerClassId = cls, IsUnseen = unseen, SanityState = s, FirstKill = firstKill };

        // ITEMS §13 assumed Act I encounter counts; specials mapped to the real encounter tables.
        private sealed class Zone
        {
            public string Id; public int Lo, Hi, Normal, Magic, Rare, Crates, Lockers, Boxes; public double Unseen; public string[] Specials;
        }

        // Monsters, crates and chests as zones.json has them now.
        private static Zone FromData(Zone z)
        {
            ZoneDef d = TestData.Db.Zones.Get(z.Id);
            double Size(string template) => TestData.Db.PackTemplates.Get(template).Members.Sum(m => (m.Count.Min + m.Count.Max) / 2.0);
            double all = d.FixedPacks.Sum(p => Size(p.Template)) + d.ElitePacks.Sum(p => Size(p.Template));
            if (d.RandomPacks.Count > 0) all += d.RandomPacks.Count * d.RandomPacks.Pool.Average(Size);
            double packs = d.FixedPacks.Count + d.RandomPacks.Count;
            z.Magic = (int)Math.Round(packs * d.MagicPackChancePct / 100.0 * TestData.Db.Progression.PackRules.MagicPackMaxMembers);
            z.Rare = (int)Math.Round(packs * d.RarePackChancePct / 100.0) + d.ElitePacks.Count;
            z.Normal = (int)Math.Round(all) - z.Magic;
            z.Crates = d.Breakables.Sum(b => (int)b.Count);
            z.Lockers = d.Chests.Count(c => c.LootTable != "chest_strongbox");
            z.Boxes = d.Chests.Count(c => c.LootTable == "chest_strongbox") + d.Secrets.Count;
            return z;
        }

        private static readonly Zone[] Act = new[]
        {
            new Zone { Id = "z01_rail_cut", Lo = 1, Hi = 2, Normal = 60, Magic = 6, Rare = 1, Unseen = 0.00, Crates = 10, Lockers = 2, Boxes = 0, Specials = new string[0] },
            new Zone { Id = "z02_saltworks", Lo = 3, Hi = 6, Normal = 260, Magic = 30, Rare = 6, Unseen = 0.02, Crates = 20, Lockers = 4, Boxes = 1, Specials = new string[0] },
            new Zone { Id = "z02b_lighthouse", Lo = 5, Hi = 7, Normal = 90, Magic = 10, Rare = 3, Unseen = 0.03, Crates = 8, Lockers = 2, Boxes = 1, Specials = new[] { "lt_enc_wreck_captain" } },
            new Zone { Id = "z03_hollow_fields", Lo = 6, Hi = 9, Normal = 260, Magic = 30, Rare = 7, Unseen = 0.05, Crates = 20, Lockers = 4, Boxes = 1, Specials = new[] { "lt_enc_orchard_father" } },
            new Zone { Id = "z04_st_brine", Lo = 9, Hi = 12, Normal = 240, Magic = 28, Rare = 7, Unseen = 0.06, Crates = 18, Lockers = 4, Boxes = 1, Specials = new[] { "lt_enc_lantern_deacon", "chest_reliquary" } },
            new Zone { Id = "z05_cistern", Lo = 12, Hi = 15, Normal = 160, Magic = 20, Rare = 5, Unseen = 0.06, Crates = 10, Lockers = 3, Boxes = 1, Specials = new[] { "lt_enc_tide_bishop" } },
        }.Select(FromData).ToArray();

        [Fact]
        public void SimulatedActI_Totals_AreInTheDesignBallpark()
        {
            const int Runs = 200;
            var rng = new Pcg32(1928);
            var tot = new Dictionary<string, double>();
            void Add(string k, double v) => tot[k] = (tot.TryGetValue(k, out double x) ? x : 0) + v;
            var reag = new Dictionary<string, int>();
            var uniques = new Dictionary<string, int>();
            var rarePerZone = new Dictionary<string, int>();
            var pricing = new ItemPricing(ItemFixtures.Catalog);
            for (int run = 0; run < Runs; run++)
            {
                var owned = new HashSet<string> { "rite_snap_shot" };
                foreach (Zone z in Act)
                {
                    var rolls = new List<LootResult>();
                    void Kill(string table, int n)
                    {
                        for (int i = 0; i < n; i++)
                        {
                            var c = Ctx(rng.RangeInclusive(z.Lo, z.Hi), unseen: rng.NextDouble() < z.Unseen);
                            c.OwnedRiteIds = owned;
                            rolls.Add(Dropper.Roll(table, c, rng));
                        }
                    }
                    Kill("lt_monster_normal", z.Normal);
                    Kill("lt_monster_magic", z.Magic);
                    Kill("lt_monster_rare", z.Rare);
                    Kill("chest_crate", z.Crates);
                    Kill("chest_footlocker", z.Lockers);
                    Kill("chest_strongbox", z.Boxes);
                    foreach (string sp in z.Specials)
                    {
                        var c = Ctx(sp.StartsWith("chest") ? z.Hi : Math.Min(z.Hi, 14), firstKill: true);
                        c.OwnedRiteIds = owned;
                        rolls.Add(Dropper.Roll(sp, c, rng));
                    }
                    foreach (LootResult r in rolls)
                    {
                        Add("dollars", r.Dollars);
                        foreach (ItemInstance it in r.Items)
                        {
                            switch (it.Kind)
                            {
                                case ItemKind.Equipment:
                                    Add("items", 1);
                                    Add(it.Rarity, 1);
                                    Add("vendor_value", pricing.SellPrice(it));
                                    if (it.Rarity == RarityIds.Unique) uniques[it.UniqueId] = uniques.TryGetValue(it.UniqueId, out int u) ? u + 1 : 1;
                                    if (it.Rarity == RarityIds.Rare) rarePerZone[z.Id] = rarePerZone.TryGetValue(z.Id, out int rz) ? rz + 1 : 1;
                                    break;
                                case ItemKind.Reagent:
                                    Add("reagents", 1);
                                    reag[it.DefinitionId] = reag.TryGetValue(it.DefinitionId, out int n) ? n + 1 : 1;
                                    break;
                                case ItemKind.Tonic: Add("tonics", 1); break;
                                case ItemKind.Rite: Add("rites", 1); owned.Add(it.DefinitionId); break;
                                case ItemKind.Glyph: Add("glyphs", 1); break;
                                case ItemKind.QuestItem: Add("quest", 1); break;
                            }
                        }
                    }
                }
            }
            double T(string k) => (tot.TryGetValue(k, out double v) ? v : 0) / Runs;
            _out.WriteLine($"Act I, mean of {Runs} runs (seed 1928, gunfighter):");
            foreach (Zone z in Act) _out.WriteLine($"  {z.Id}: normal {z.Normal}, magic {z.Magic}, rare {z.Rare}, crates {z.Crates}, chests {z.Lockers}+{z.Boxes}");
            _out.WriteLine($"  items {T("items"):F1} (common {T("common"):F1}, magic {T("magic"):F1}, rare {T("rare"):F1}, unique {T("unique"):F2})");
            _out.WriteLine($"  dollars ${T("dollars"):F0}; vendor would pay ${T("vendor_value"):F0} for every item; tonics {T("tonics"):F1}");
            _out.WriteLine($"  reagents {T("reagents"):F1}: " + string.Join(", ", reag.OrderByDescending(k => k.Value).Select(k => $"{k.Key} {(double)k.Value / Runs:F1}")));
            _out.WriteLine($"  rites {T("rites"):F2}, glyphs {T("glyphs"):F2}, quest items {T("quest"):F1}");
            _out.WriteLine("  uniques: " + string.Join(", ", uniques.OrderByDescending(k => k.Value).Select(k => $"{k.Key} {(double)k.Value / Runs:F2}")));
            _out.WriteLine("  rares per zone: " + string.Join(", ", Act.Select(z => $"{z.Id} {(rarePerZone.TryGetValue(z.Id, out int n) ? n : 0) / (double)Runs:F1}")));

            // ITEMS §13 (draft tables): ~294 items, ~23 rares, ~4.5 uniques, ~$2,500, ~61 reagents. The shipped
            // encounter tables guarantee more (orchard father 2 rares, bishop 3 rares + extra unique roll), so allow headroom.
            Assert.InRange(T("items"), 230, 340); // counted from zones.json since the fuller areas
            Assert.InRange(T("rare"), 20, 38);
            Assert.InRange(T("unique"), 3.5, 8);
            Assert.InRange(T("dollars"), 2100, 2900);
            Assert.InRange(T("reagents"), 50, 80);
            Assert.InRange(T("tonics"), 10, 24);
            // Rite/Glyph drop chances were halved (D128): ~7 Rites and ~8 Glyphs per run against a 9-Rite class pool.
            Assert.InRange(T("rites"), 4, 10);
            Assert.InRange(T("glyphs"), 5, 11);
        }

        [Fact]
        public void Unseen_FloorIsMagic_AndSanityStateRaisesRarity()
        {
            var rng = new Pcg32(7);
            for (int i = 0; i < 2000; i++)
                foreach (ItemInstance it in Dropper.Roll("lt_monster_magic", Ctx(8, unseen: true), rng).Items)
                    if (it.Kind == ItemKind.Equipment) Assert.NotEqual(RarityIds.Common, it.Rarity);
            Assert.Equal(0, Dropper.SanityRarityBonus(SanityState.Lucid));
            Assert.Equal(5, Dropper.SanityRarityBonus(SanityState.Unsettled));
            Assert.Equal(15, Dropper.SanityRarityBonus(SanityState.Fractured));
            Assert.Equal(30, Dropper.SanityRarityBonus(SanityState.Mad));
            var t = TestData.Db.LootTables.Get("lt_monster_rare");
            Assert.Equal(150 + 30 + 100, Dropper.TotalRarityPct(t, Ctx(5, unseen: true, s: SanityState.Mad)));
        }

        [Fact]
        public void Rites_OnlyFromPlayerClassPool_WithinLevel()
        {
            var rng = new Pcg32(12);
            int rites = 0;
            for (int i = 0; i < 300; i++)
            {
                foreach (ItemInstance it in Dropper.Roll("lt_monster_boss", Ctx(5, "zealot"), rng).Items)
                {
                    if (it.Kind != ItemKind.Rite) continue;
                    rites++;
                    var r = TestData.Db.Rites.Get(it.DefinitionId);
                    Assert.Equal("zealot", r.ClassId);
                    Assert.True(r.UnlockLevel <= 5 + 2);
                }
            }
            Assert.Equal(300, rites); // act boss: 100%
            for (int i = 0; i < 100; i++)
                Assert.DoesNotContain(Dropper.Roll("lt_monster_boss", Ctx(5, null), rng).Items, it => it.Kind == ItemKind.Rite);
            // Unowned Rites are 4x as likely.
            var owned = new HashSet<string> { "rite_knuckle_sermon" };
            int ownedHits = 0;
            for (int i = 0; i < 4000; i++) if (Dropper.RollRite("zealot", 1, owned, rng) == "rite_knuckle_sermon") ownedHits++;
            Assert.InRange(ownedHits / 4000.0, 0.15, 0.25); // 1/(1+4) with 2 Rites eligible at area 1 (+2 slack -> unlock <= 3)
        }

        [Fact]
        public void Encounters_FirstKillRules_QuestItems_Glyphs()
        {
            var rng = new Pcg32(5);
            for (int i = 0; i < 100; i++)
            {
                LootResult first = Dropper.Roll("lt_enc_lantern_deacon", Ctx(11, firstKill: true), rng);
                Assert.Equal(12, first.ItemLevel);
                var pool = TestData.Db.LootTables.Get("lt_enc_lantern_deacon").UniquePool.Entries.Select(e => e.Unique).ToList();
                Assert.Contains(first.Items, it => it.UniqueId != null && pool.Contains(it.UniqueId));
                Assert.Equal(1, first.Items.Count(it => it.Kind == ItemKind.Glyph));
                Assert.True(first.Items.Count(it => it.Kind == ItemKind.Equipment && RarityIds.Rank(it.Rarity) >= 2) >= 2);
            }
            LootResult orchard = Dropper.Roll("lt_enc_orchard_father", Ctx(9, firstKill: true), rng);
            Assert.Contains(orchard.Items, it => it.Kind == ItemKind.QuestItem && it.DefinitionId == "qitem_thessaly_shard");
            LootResult again = Dropper.Roll("lt_enc_orchard_father", Ctx(9, firstKill: false), rng);
            Assert.DoesNotContain(again.Items, it => it.Kind == ItemKind.QuestItem);
            int bishopUniques = 0;
            for (int i = 0; i < 200; i++)
                bishopUniques += Dropper.Roll("lt_enc_tide_bishop", Ctx(14, firstKill: true), rng).Items.Count(it => it.Rarity == RarityIds.Unique);
            Assert.True(bishopUniques / 200.0 >= 1.3); // guaranteed + 35% extra roll + world uniques
            int repeat = 0;
            for (int i = 0; i < 400; i++)
                repeat += Dropper.Roll("lt_enc_wreck_captain", Ctx(6), rng).Items.Count(it => it.UniqueId == "uniq_lantern_of_the_low_mass");
            Assert.InRange(repeat / 400.0, 0.4, 0.65); // 50% pool + rare world drops
        }

        [Fact]
        public void TableSelection_Visibility_Dollars()
        {
            Assert.Equal("lt_enc_tide_bishop", Dropper.TableForEnemy("enemy_boss_tide_bishop", MonsterRarity.Boss));
            Assert.Equal("lt_monster_rare", Dropper.TableForEnemy("enemy_tidebound_dockhand", MonsterRarity.Rare));
            Assert.False(Dropper.IsVisible("chest_hue_cache", SanityState.Unsettled));
            Assert.True(Dropper.IsVisible("chest_hue_cache", SanityState.Fractured));
            Assert.True(Dropper.IsVisible("chest_hue_cache", SanityState.Mad));
            Assert.True(Dropper.IsVisible("chest_crate", SanityState.Lucid));
            var rng = new Pcg32(1);
            for (int i = 0; i < 1000; i++)
            {
                long d = LootDropper.RollDollars(TestData.Db.LootTablesData.Rules.Gold, 10, 4, rng);
                Assert.InRange(d, (long)Math.Round(9 * 4 * 0.6), (long)Math.Round(9 * 4 * 1.4));
            }
            Assert.Equal(1, LootDropper.RollDollars(TestData.Db.LootTablesData.Rules.Gold, 1, 0.01, rng));
            int shards = 0;
            for (int i = 0; i < 1000; i++) shards += Dropper.Roll("chest_hue_cache", Ctx(10, s: SanityState.Fractured), rng).Items.Count(it => it.DefinitionId == "reag_hue_shard");
            Assert.InRange(shards / 1000.0, 0.45, 0.6);
        }

        [Fact]
        public void Drop_PublishesItemAndDollarEvents_WithRarity()
        {
            var bus = new EventBus();
            var dropped = new List<OnItemDropped>();
            long dollars = 0;
            using (bus.Subscribe<OnItemDropped>(e => dropped.Add(e)))
            using (bus.Subscribe<OnDollarsDropped>(e => dollars += e.Amount))
            {
                LootResult r = Dropper.Drop("lt_monster_boss", Ctx(12), new Pcg32(3), bus, new Position3(1, 0, 2), "enemy_boss_tide_bishop");
                Assert.Equal(r.Items.Count, dropped.Count);
                Assert.Equal(r.Dollars, dollars);
                Assert.True(dollars > 0);
                Assert.All(dropped, e => Assert.Equal("enemy_boss_tide_bishop", e.SourceId));
                Assert.True(dropped.Count(e => e.Item.Kind == ItemKind.Equipment && RarityIds.Rank(e.Item.Rarity) >= 2) >= 2);
            }
        }

        [Fact]
        public void TutorialFootlocker_GuaranteesClassWeapon_AndIsDeterministic()
        {
            for (ulong s = 0; s < 50; s++)
            {
                LootResult r = Dropper.Roll("chest_tutorial_footlocker", Ctx(1, "occult_scholar"), new Pcg32(s));
                ItemInstance w = r.Items[0];
                var b = TestData.Db.ItemBases.Get(w.DefinitionId);
                Assert.Equal("weapon", b.Category);
                Assert.Contains(b.ItemClass, new[] { "ritual_dagger", "walking_cane" });
                Assert.True(RarityIds.Rank(w.Rarity) >= 1);
                string a = Newtonsoft.Json.JsonConvert.SerializeObject(r);
                string c = Newtonsoft.Json.JsonConvert.SerializeObject(Dropper.Roll("chest_tutorial_footlocker", Ctx(1, "occult_scholar"), new Pcg32(s)));
                Assert.Equal(a, c);
            }
        }
    }
}
