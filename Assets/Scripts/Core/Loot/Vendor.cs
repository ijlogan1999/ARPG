using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Items;
using DrownedStar.Core.Rng;

namespace DrownedStar.Core.Loot
{
    /// <summary>Outcome of a vendor transaction.</summary>
    public enum TradeOutcome
    {
        /// <summary>Done.</summary>
        Ok,
        /// <summary>Not enough dollars.</summary>
        NotEnoughDollars,
        /// <summary>The bought item does not fit in the inventory.</summary>
        NoRoom,
        /// <summary>No such item/offer.</summary>
        NotFound,
        /// <summary>The vendor won't buy this (quest items).</summary>
        NotSellable,
        /// <summary>Limited stock ran out until the next refresh.</summary>
        OutOfStock,
        /// <summary>The offer isn't available to this character (Rite of another class or above their level).</summary>
        NotAvailable,
    }

    /// <summary>Result of a transaction.</summary>
    public struct TradeResult
    {
        /// <summary>Outcome.</summary>
        public TradeOutcome Outcome;
        /// <summary>Dollars paid (buy) or received (sell).</summary>
        public long Dollars;
        /// <summary>The item that changed hands, or null.</summary>
        public ItemInstance Item;
        /// <summary>True on <see cref="TradeOutcome.Ok"/>.</summary>
        public bool Success => Outcome == TradeOutcome.Ok;
    }

    /// <summary>A non-grid offer (reagent, tonic, Rite or Glyph).</summary>
    public sealed class VendorOffer
    {
        /// <summary>Definition id (reag_*, base_tonic_*, rite_*, glyph_*).</summary>
        public string DefinitionId;
        /// <summary>Kind.</summary>
        public ItemKind Kind;
        /// <summary>Price per unit.</summary>
        public long Price;
        /// <summary>Units left until the next refresh; null = unlimited.</summary>
        public int? Remaining;
    }

    /// <summary>One buyback slot: an item the player sold and the price the vendor paid (and charges to buy it back).</summary>
    public sealed class BuybackEntry
    {
        /// <summary>The sold item.</summary>
        public ItemInstance Item;
        /// <summary>Price paid at sale (= buyback price).</summary>
        public long Price;
    }

    /// <summary>Result of the "Examine All" identify service.</summary>
    public struct IdentifyAllResult
    {
        /// <summary>Items identified.</summary>
        public int Identified;
        /// <summary>Dollars spent.</summary>
        public long DollarsSpent;
        /// <summary>Sanity the player loses (3 per unique). The caller applies it.</summary>
        public double SanityCost;
        /// <summary>Unidentified items left because the wallet ran dry.</summary>
        public int Skipped;
    }

    /// <summary>
    /// The hub vendor (Ozias Pell, vendors.json; ITEMS §10): equipment stock in a 12 × 10 grid (6 common, 5 magic,
    /// 1 rare at player level capped by the highest area reached, smart loot on), every allowed tonic base
    /// (unlimited), the stocked reagents (3 each per refresh), every class Rite the player's level allows (D42,
    /// unlimited) and 2 random Glyphs; buy/sell formulas from <see cref="ItemPricing"/>; 12-slot buyback at the price
    /// paid; the "Examine All" identify service. Refreshes on level-up and on the first hub visit after a new waypoint.
    /// </summary>
    public sealed class Vendor
    {
        /// <summary>Units of each stocked reagent per refresh (vendors.json <c>reagent_stock_per_refresh</c>).</summary>
        public int ReagentStockPerRefresh => Def.ReagentStockPerRefresh;

        private readonly ItemGenerator _gen;
        private readonly ReagentCrafting _craft;
        private readonly List<VendorOffer> _reagents = new List<VendorOffer>();
        private readonly List<VendorOffer> _tonics = new List<VendorOffer>();
        private readonly List<VendorOffer> _glyphs = new List<VendorOffer>();
        private readonly List<BuybackEntry> _buyback = new List<BuybackEntry>();
        private bool _waypointSinceVisit;

        /// <summary>Vendor definition.</summary>
        public VendorDef Def { get; }

        /// <summary>Prices.</summary>
        public ItemPricing Pricing { get; }

        /// <summary>Equipment stock.</summary>
        public InventoryGrid Stock { get; }

        /// <summary>Reagent offers.</summary>
        public IReadOnlyList<VendorOffer> ReagentOffers => _reagents;

        /// <summary>Tonic offers (common, unlimited).</summary>
        public IReadOnlyList<VendorOffer> TonicOffers => _tonics;

        /// <summary>Glyph offers.</summary>
        public IReadOnlyList<VendorOffer> GlyphOffers => _glyphs;

        /// <summary>Buyback slots, oldest first.</summary>
        public IReadOnlyList<BuybackEntry> Buyback => _buyback;

        /// <summary>Item level of the current stock.</summary>
        public int StockItemLevel { get; private set; } = 1;

        /// <summary>True when the stock should be refreshed at the next opportunity.</summary>
        public bool NeedsRefresh { get; private set; } = true;

        /// <summary>Creates a vendor (default: the first in vendors.json).</summary>
        public Vendor(ItemGenerator generator, string vendorId = null)
        {
            _gen = generator ?? throw new ArgumentNullException(nameof(generator));
            _craft = new ReagentCrafting(generator);
            Pricing = new ItemPricing(generator.Catalog, vendorId);
            Def = Pricing.Vendor;
            Stock = new InventoryGrid(generator.Catalog, (int)Def.StockGrid.W, (int)Def.StockGrid.H);
        }

        // ------------------------------------------------------------------ refresh

        /// <summary>Stock item level: player level capped at the highest area level reached (min 1).</summary>
        public static int ComputeStockItemLevel(int playerLevel, int highestAreaLevel) =>
            Math.Max(1, highestAreaLevel > 0 ? Math.Min(playerLevel, highestAreaLevel) : playerLevel);

        /// <summary>Call on player level-up: the stock refreshes.</summary>
        public void NotifyLevelUp() => NeedsRefresh = true;

        /// <summary>Call when the player activates a new waypoint: the stock refreshes on the next hub visit.</summary>
        public void NotifyWaypointActivated() => _waypointSinceVisit = true;

        /// <summary>Call when the player enters the hub; refreshes if a trigger fired. Returns true when it refreshed.</summary>
        public bool OnHubEntered(int playerLevel, int highestAreaLevel, string classId, IRandom rng)
        {
            if (_waypointSinceVisit) NeedsRefresh = true;
            _waypointSinceVisit = false;
            if (!NeedsRefresh) return false;
            Refresh(playerLevel, highestAreaLevel, classId, rng);
            return true;
        }

        /// <summary>Rebuilds all limited stock (equipment, reagents, glyphs) and the tonic list.</summary>
        public void Refresh(int playerLevel, int highestAreaLevel, string classId, IRandom rng)
        {
            NeedsRefresh = false;
            StockItemLevel = ComputeStockItemLevel(playerLevel, highestAreaLevel);
            int ilvl = StockItemLevel;
            Stock.Clear();
            string smartClass = Def.SmartLoot ? classId : null;
            foreach (VendorStockItem s in Def.StockItems)
                for (int i = 0; i < s.Count; i++)
                {
                    ItemBaseDef b = _gen.PickBase(ilvl, smartClass, null, false, rng);
                    // The vendor never stocks uniques (ITEMS §10); a unique entry would sell a rare.
                    string rarity = s.Rarity == RarityIds.Unique ? RarityIds.Rare : s.Rarity;
                    ItemInstance it = _gen.CreateFromBase(b, rarity, ilvl, rng);
                    it.Identified = true; // the vendor shows what it sells
                    Stock.TryAutoPlace(it);
                }

            _reagents.Clear();
            foreach (string id in Def.StockReagents)
            {
                ReagentDef r = _gen.Db.Reagents.Get(id);
                if (!r.VendorBuy.HasValue) continue;
                _reagents.Add(new VendorOffer { DefinitionId = id, Kind = ItemKind.Reagent, Price = (long)Math.Ceiling(r.VendorBuy.Value), Remaining = ReagentStockPerRefresh });
            }

            _tonics.Clear();
            foreach (TonicBaseDef t in _gen.Db.Tonics)
            {
                if (t.DropLevel > playerLevel) continue;
                var probe = new ItemInstance { Kind = ItemKind.Tonic, DefinitionId = t.Id, Rarity = RarityIds.Common, ItemLevel = ilvl };
                _tonics.Add(new VendorOffer { DefinitionId = t.Id, Kind = ItemKind.Tonic, Price = Pricing.BuyPrice(probe) });
            }

            _glyphs.Clear();
            var pool = new List<GlyphDef>();
            foreach (GlyphDef g in _gen.Db.Glyphs) if (g.MinDropLevel <= ilvl) pool.Add(g);
            for (int i = 0; i < (int)Def.RandomGlyphsInStock && pool.Count > 0; i++)
            {
                GlyphDef g = rng.Pick(pool);
                pool.Remove(g);
                var probe = new ItemInstance { Kind = ItemKind.Glyph, DefinitionId = g.Id };
                _glyphs.Add(new VendorOffer { DefinitionId = g.Id, Kind = ItemKind.Glyph, Price = Pricing.BuyPrice(probe), Remaining = 1 });
            }
        }

        /// <summary>
        /// D42: every Rite of the class with unlock_level ≤ player level, unlimited. Empty when the vendor does not
        /// sell class Rites.
        /// </summary>
        public List<VendorOffer> RiteOffers(string classId, int playerLevel)
        {
            var l = new List<VendorOffer>();
            if (!Def.SellsAllClassRites || string.IsNullOrEmpty(classId)) return l;
            foreach (string id in _gen.Db.Classes.Get(classId).RitePool)
            {
                RiteDef r = _gen.Db.Rites.Get(id);
                if (r.ClassId != classId || r.UnlockLevel > playerLevel) continue;
                l.Add(new VendorOffer { DefinitionId = id, Kind = ItemKind.Rite, Price = Pricing.BuyPrice(new ItemInstance { Kind = ItemKind.Rite, DefinitionId = id }) });
            }
            return l;
        }

        // ------------------------------------------------------------------ buying

        /// <summary>Buys an equipment item from the stock grid into the inventory.</summary>
        public TradeResult BuyItem(string instanceId, Wallet wallet, InventoryGrid inventory)
        {
            GridPlacement p = Stock.Find(instanceId);
            if (p == null) return new TradeResult { Outcome = TradeOutcome.NotFound };
            long price = Pricing.BuyPrice(p.Item);
            if (!wallet.CanAfford(price)) return new TradeResult { Outcome = TradeOutcome.NotEnoughDollars, Dollars = price };
            if (!inventory.CanFit(p.Item)) return new TradeResult { Outcome = TradeOutcome.NoRoom, Dollars = price };
            Stock.Remove(instanceId);
            wallet.TrySpend(price);
            inventory.TryAutoPlace(p.Item);
            return new TradeResult { Outcome = TradeOutcome.Ok, Dollars = price, Item = p.Item };
        }

        /// <summary>Buys <paramref name="count"/> units of a stocked reagent.</summary>
        public TradeResult BuyReagent(string reagentId, int count, Wallet wallet, InventoryGrid inventory, IRandom rng)
        {
            VendorOffer o = Find(_reagents, reagentId);
            if (o == null || count < 1) return new TradeResult { Outcome = TradeOutcome.NotFound };
            if (o.Remaining.HasValue && o.Remaining.Value < count) return new TradeResult { Outcome = TradeOutcome.OutOfStock };
            long price = o.Price * count;
            if (!wallet.CanAfford(price)) return new TradeResult { Outcome = TradeOutcome.NotEnoughDollars, Dollars = price };
            ItemInstance it = _gen.CreateReagent(reagentId, count, rng);
            if (!inventory.TryAutoPlace(it)) return new TradeResult { Outcome = TradeOutcome.NoRoom, Dollars = price };
            wallet.TrySpend(price);
            if (o.Remaining.HasValue) o.Remaining -= count;
            return new TradeResult { Outcome = TradeOutcome.Ok, Dollars = price, Item = it };
        }

        /// <summary>Buys a common tonic.</summary>
        public TradeResult BuyTonic(string tonicId, Wallet wallet, InventoryGrid inventory, IRandom rng)
        {
            VendorOffer o = Find(_tonics, tonicId);
            if (o == null) return new TradeResult { Outcome = TradeOutcome.NotFound };
            ItemInstance it = _gen.CreateTonic(tonicId, RarityIds.Common, StockItemLevel, rng);
            return Deliver(o, it, wallet, inventory);
        }

        /// <summary>Buys a stocked Glyph.</summary>
        public TradeResult BuyGlyph(string glyphId, Wallet wallet, InventoryGrid inventory, IRandom rng)
        {
            VendorOffer o = Find(_glyphs, glyphId);
            if (o == null) return new TradeResult { Outcome = TradeOutcome.NotFound };
            if (o.Remaining.HasValue && o.Remaining.Value <= 0) return new TradeResult { Outcome = TradeOutcome.OutOfStock };
            return Deliver(o, _gen.CreateGlyph(glyphId, rng), wallet, inventory);
        }

        /// <summary>Buys a class Rite (D42).</summary>
        public TradeResult BuyRite(string riteId, string classId, int playerLevel, Wallet wallet, InventoryGrid inventory, IRandom rng)
        {
            VendorOffer o = Find(RiteOffers(classId, playerLevel), riteId);
            if (o == null) return new TradeResult { Outcome = TradeOutcome.NotAvailable };
            return Deliver(o, _gen.CreateRite(riteId, rng), wallet, inventory);
        }

        private static TradeResult Deliver(VendorOffer o, ItemInstance it, Wallet wallet, InventoryGrid inventory)
        {
            if (!wallet.CanAfford(o.Price)) return new TradeResult { Outcome = TradeOutcome.NotEnoughDollars, Dollars = o.Price };
            if (!inventory.TryAutoPlace(it)) return new TradeResult { Outcome = TradeOutcome.NoRoom, Dollars = o.Price };
            wallet.TrySpend(o.Price);
            if (o.Remaining.HasValue) o.Remaining -= 1;
            return new TradeResult { Outcome = TradeOutcome.Ok, Dollars = o.Price, Item = it };
        }

        private static VendorOffer Find(List<VendorOffer> l, string id)
        {
            foreach (VendorOffer o in l) if (o.DefinitionId == id) return o;
            return null;
        }

        // ------------------------------------------------------------------ selling and buyback

        /// <summary>Sells an item out of the inventory; it goes to buyback at the price paid.</summary>
        public TradeResult Sell(string instanceId, InventoryGrid inventory, Wallet wallet)
        {
            GridPlacement p = inventory.Find(instanceId);
            if (p == null) return new TradeResult { Outcome = TradeOutcome.NotFound };
            if (!Pricing.CanSell(p.Item)) return new TradeResult { Outcome = TradeOutcome.NotSellable };
            inventory.Remove(instanceId);
            return SellLoose(p.Item, wallet);
        }

        /// <summary>Sells an item that is not in a grid (e.g. held on the cursor or just unequipped).</summary>
        public TradeResult SellLoose(ItemInstance item, Wallet wallet)
        {
            if (!Pricing.CanSell(item)) return new TradeResult { Outcome = TradeOutcome.NotSellable };
            long price = Pricing.SellPrice(item);
            wallet.Add(price);
            _buyback.Add(new BuybackEntry { Item = item, Price = price });
            int cap = (int)Def.Buyback.Slots;
            while (_buyback.Count > cap) _buyback.RemoveAt(0);
            return new TradeResult { Outcome = TradeOutcome.Ok, Dollars = price, Item = item };
        }

        /// <summary>Buys a sold item back at the price the vendor paid.</summary>
        public TradeResult BuyBack(string instanceId, Wallet wallet, InventoryGrid inventory)
        {
            BuybackEntry e = null;
            foreach (BuybackEntry b in _buyback) if (b.Item.InstanceId == instanceId) e = b;
            if (e == null) return new TradeResult { Outcome = TradeOutcome.NotFound };
            if (!wallet.CanAfford(e.Price)) return new TradeResult { Outcome = TradeOutcome.NotEnoughDollars, Dollars = e.Price };
            if (!inventory.CanFit(e.Item)) return new TradeResult { Outcome = TradeOutcome.NoRoom, Dollars = e.Price };
            wallet.TrySpend(e.Price);
            _buyback.Remove(e);
            inventory.TryAutoPlace(e.Item);
            return new TradeResult { Outcome = TradeOutcome.Ok, Dollars = e.Price, Item = e.Item };
        }

        // ------------------------------------------------------------------ identify service

        /// <summary>
        /// "Examine All": identifies every unidentified item in the grid in order, at $2 + ilvl each, until the money
        /// runs out. Uniques cost 3 Sanity each to examine (returned for the caller to apply).
        /// </summary>
        public IdentifyAllResult IdentifyAll(InventoryGrid inventory, Wallet wallet)
        {
            var r = new IdentifyAllResult();
            if (!Def.Identify.Service) return r;
            foreach (GridPlacement p in inventory.Items)
            {
                if (p.Item.Kind != ItemKind.Equipment || p.Item.Identified) continue;
                long price = Pricing.IdentifyPrice(p.Item);
                if (!wallet.TrySpend(price)) { r.Skipped++; continue; }
                r.DollarsSpent += price;
                r.Identified++;
                _craft.Identify(p.Item);
                if (p.Item.Rarity == RarityIds.Unique) r.SanityCost += Def.Identify.UniqueSanityCost;
            }
            return r;
        }

        /// <summary>Price of "Examine All" for the grid's unidentified items.</summary>
        public long IdentifyAllPrice(InventoryGrid inventory)
        {
            long total = 0;
            foreach (GridPlacement p in inventory.Items)
                if (p.Item.Kind == ItemKind.Equipment && !p.Item.Identified) total += Pricing.IdentifyPrice(p.Item);
            return total;
        }
    }
}
