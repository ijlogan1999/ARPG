using System;
using System.Linq;
using DrownedStar.Core.Items;
using DrownedStar.Core.Loot;
using DrownedStar.Core.Rng;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class VendorTests
    {
        private static ItemGenerator Gen => ItemFixtures.Gen;
        private readonly Pcg32 _rng = new Pcg32(31);
        private readonly ItemPricing _price = new ItemPricing(ItemFixtures.Catalog);

        private Vendor NewVendor(int level = 8, string cls = "gunfighter")
        {
            var v = new Vendor(Gen);
            v.Refresh(level, level, cls, _rng);
            return v;
        }

        [Fact]
        public void Formulas_ValueSellBuy()
        {
            ItemInstance it = Gen.CreateFromBase(TestData.Db.ItemBases.Get("base_service_revolver"), RarityIds.Magic, 10, _rng);
            it.Affixes.RemoveRange(1, it.Affixes.Count - 1); // exactly 1 affix
            double value = 3.45 * 2.5 * (1 + 0.05 * 10) * (1 + 0.08 * 1);
            Assert.Equal(value, _price.Value(it), 9);
            Assert.Equal((long)Math.Floor(value * 0.5), _price.SellPrice(it));
            Assert.Equal((long)Math.Ceiling(value * 4), _price.BuyPrice(it));
            ItemInstance u = Gen.CreateUnique("uniq_keepers_prism", 5, _rng);
            double uv = TestData.Db.ItemBases.Get("base_silver_dollar").VendorBaseValue * 15 * (1 + 0.05 * 5) * (1 + 0.08 * 4);
            Assert.Equal(uv, _price.Value(u), 9);
            Assert.Equal(Math.Max(1, (long)Math.Floor(uv * 0.5 * 0.5)), _price.SellPrice(u)); // unidentified: half
            Assert.Equal(1, _price.SellPrice(Gen.CreateFromBase(TestData.Db.ItemBases.Get("base_iron_ring"), RarityIds.Common, 1, _rng))); // min $1
            Assert.Equal(3 * 7, _price.SellPrice(Gen.CreateReagent("reag_quickening_ink", 7, _rng)));
            Assert.Equal(15, _price.BuyPrice(Gen.CreateReagent("reag_quickening_ink", 1, _rng)));
            Assert.Equal(-1, _price.BuyPrice(Gen.CreateReagent("reag_drowned_pearl", 1, _rng)));
            Assert.Equal(2 + 10, _price.IdentifyPrice(it));
            Assert.False(_price.CanSell(Gen.CreateQuestItem("qitem_nells_ring", _rng)));
        }

        [Fact]
        public void Stock_CountsIlvlAndOffers()
        {
            Vendor v = new Vendor(Gen);
            v.Refresh(9, 6, "zealot", _rng);
            Assert.Equal(6, v.StockItemLevel); // capped at highest area
            Assert.Equal(12, v.Stock.Items.Count);
            Assert.Equal(6, v.Stock.Items.Count(p => p.Item.Rarity == RarityIds.Common));
            Assert.Equal(5, v.Stock.Items.Count(p => p.Item.Rarity == RarityIds.Magic));
            Assert.Equal(1, v.Stock.Items.Count(p => p.Item.Rarity == RarityIds.Rare));
            Assert.All(v.Stock.Items, p => { Assert.True(p.Item.Identified); Assert.Equal(6, p.Item.ItemLevel); });
            Assert.Equal(new[] { "reag_loupe", "reag_quickening_ink", "reag_brine_wash", "reag_witch_glass" }, v.ReagentOffers.Select(o => o.DefinitionId));
            Assert.All(v.ReagentOffers, o => Assert.Equal(Vendor.ReagentStockPerRefresh, o.Remaining));
            Assert.All(v.TonicOffers, o => Assert.True(TestData.Db.Tonics.Get(o.DefinitionId).DropLevel <= 9));
            Assert.Equal(TestData.Db.Tonics.Count(t => t.DropLevel <= 9), v.TonicOffers.Count);
            Assert.Equal(2, v.GlyphOffers.Count);
            // D42: every class Rite the level allows.
            var rites = v.RiteOffers("zealot", 6);
            Assert.Equal(TestData.Db.Rites.Count(r => r.ClassId == "zealot" && r.UnlockLevel <= 6), rites.Count);
            Assert.All(rites, o => Assert.Equal("zealot", TestData.Db.Rites.Get(o.DefinitionId).ClassId));
        }

        [Fact]
        public void BuySellBuyback()
        {
            Vendor v = NewVendor();
            var inv = InventoryGrid.CreateInventory(ItemFixtures.Catalog);
            var wallet = new Wallet(1000);
            GridPlacement rare = v.Stock.Items.First(p => p.Item.Rarity == RarityIds.Rare);
            long price = _price.BuyPrice(rare.Item);
            TradeResult r = v.BuyItem(rare.Item.InstanceId, wallet, inv);
            Assert.True(r.Success);
            Assert.Equal(1000 - price, wallet.Dollars);
            Assert.True(inv.Contains(rare.Item.InstanceId));
            Assert.False(v.Stock.Contains(rare.Item.InstanceId));

            long before = wallet.Dollars;
            r = v.Sell(rare.Item.InstanceId, inv, wallet);
            Assert.True(r.Success);
            Assert.Equal(_price.SellPrice(rare.Item), r.Dollars);
            Assert.Equal(before + r.Dollars, wallet.Dollars);
            Assert.Single(v.Buyback);
            TradeResult back = v.BuyBack(rare.Item.InstanceId, wallet, inv);
            Assert.True(back.Success);
            Assert.Equal(r.Dollars, back.Dollars); // buyback at the price the vendor paid
            Assert.Equal(before, wallet.Dollars);

            var poor = new Wallet(0);
            Assert.Equal(TradeOutcome.NotEnoughDollars, v.BuyItem(v.Stock.Items[0].Item.InstanceId, poor, inv).Outcome);
            Assert.Equal(TradeOutcome.NotSellable, v.SellLoose(Gen.CreateQuestItem("qitem_nells_ring", _rng), wallet).Outcome);

            for (int i = 0; i < 15; i++) v.SellLoose(Gen.CreateReagent("reag_loupe", 1, _rng), wallet);
            Assert.Equal(12, v.Buyback.Count); // last 12 only
        }

        [Fact]
        public void LimitedReagents_TonicsRitesGlyphs()
        {
            Vendor v = NewVendor(8, "occult_scholar");
            var inv = InventoryGrid.CreateInventory(ItemFixtures.Catalog);
            var wallet = new Wallet(5000);
            Assert.True(v.BuyReagent("reag_witch_glass", 2, wallet, inv, _rng).Success);
            Assert.Equal(TradeOutcome.OutOfStock, v.BuyReagent("reag_witch_glass", 2, wallet, inv, _rng).Outcome);
            Assert.True(v.BuyReagent("reag_witch_glass", 1, wallet, inv, _rng).Success);
            Assert.Equal(3, inv.CountOf("reag_witch_glass"));
            Assert.Equal(5000 - 3 * 45, wallet.Dollars);
            Assert.Equal(TradeOutcome.NotFound, v.BuyReagent("reag_drowned_pearl", 1, wallet, inv, _rng).Outcome);

            Assert.True(v.BuyTonic("base_tonic_laudanum", wallet, inv, _rng).Success);
            Assert.True(v.BuyTonic("base_tonic_laudanum", wallet, inv, _rng).Success); // unlimited
            Assert.Equal(TradeOutcome.NotAvailable, v.BuyRite("rite_snap_shot", "occult_scholar", 8, wallet, inv, _rng).Outcome);
            Assert.Equal(TradeOutcome.NotAvailable, v.BuyRite("rite_colour_blight", "occult_scholar", 8, wallet, inv, _rng).Outcome);
            TradeResult rite = v.BuyRite("rite_brine_sigil", "occult_scholar", 8, wallet, inv, _rng);
            Assert.True(rite.Success);
            Assert.Equal(ItemKind.Rite, rite.Item.Kind);
            string g = v.GlyphOffers[0].DefinitionId;
            Assert.True(v.BuyGlyph(g, wallet, inv, _rng).Success);
            Assert.Equal(TradeOutcome.OutOfStock, v.BuyGlyph(g, wallet, inv, _rng).Outcome);

            v.Refresh(8, 8, "occult_scholar", _rng);
            Assert.True(v.BuyReagent("reag_witch_glass", 3, wallet, inv, _rng).Success);
        }

        [Fact]
        public void RefreshTriggers_LevelUpAndWaypoint()
        {
            var v = new Vendor(Gen);
            Assert.True(v.OnHubEntered(3, 3, "gunfighter", _rng)); // first visit
            string first = v.Stock.Items[0].Item.InstanceId;
            Assert.False(v.OnHubEntered(3, 3, "gunfighter", _rng));
            v.NotifyWaypointActivated();
            Assert.True(v.OnHubEntered(3, 4, "gunfighter", _rng));
            Assert.NotEqual(first, v.Stock.Items[0].Item.InstanceId);
            v.NotifyLevelUp();
            Assert.True(v.NeedsRefresh);
            Assert.True(v.OnHubEntered(4, 4, "gunfighter", _rng));
            Assert.False(v.NeedsRefresh);
        }

        [Fact]
        public void ExamineAll_ChargesPerItem_UniquesCostSanity_StopsWhenBroke()
        {
            Vendor v = NewVendor();
            var inv = InventoryGrid.CreateInventory(ItemFixtures.Catalog);
            ItemInstance rare = Gen.CreateFromBase(TestData.Db.ItemBases.Get("base_iron_ring"), RarityIds.Rare, 7, _rng);
            ItemInstance uniq = Gen.CreateUnique("uniq_keepers_prism", 9, _rng);
            ItemInstance magic = Gen.CreateFromBase(TestData.Db.ItemBases.Get("base_iron_ring"), RarityIds.Magic, 7, _rng);
            inv.TryAutoPlace(rare); inv.TryAutoPlace(uniq); inv.TryAutoPlace(magic);
            Assert.Equal((2 + 7) + (2 + 9), v.IdentifyAllPrice(inv));
            var wallet = new Wallet(15);
            IdentifyAllResult r = v.IdentifyAll(inv, wallet);
            Assert.Equal(1, r.Identified);
            Assert.Equal(1, r.Skipped);
            Assert.Equal(9, r.DollarsSpent);
            Assert.True(rare.Identified);
            Assert.False(uniq.Identified);
            wallet.Add(100);
            r = v.IdentifyAll(inv, wallet);
            Assert.Equal(1, r.Identified);
            Assert.Equal(3, r.SanityCost);
            Assert.True(uniq.Identified);
        }
    }
}
