using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Rng;

namespace DrownedStar.Core.Items
{
    /// <summary>Why a deal did not happen.</summary>
    public enum DealOutcome
    {
        /// <summary>Done.</summary>
        Done,
        /// <summary>Too expensive.</summary>
        NotEnoughMoney,
        /// <summary>The inventory is full.</summary>
        NoRoom,
        /// <summary>The vendor does not deal in it.</summary>
        NotForSale,
    }

    /// <summary>
    /// A vendor's stock, buyback shelf and services (vendors.json). The stock is rolled again when the character's level
    /// changed since the last visit, or when <see cref="Restock"/> is called.
    /// </summary>
    public sealed class VendorShop
    {
        private readonly ItemGenerator _generator;
        private readonly PlayerItems _items;
        private readonly ReagentCrafting _crafting;
        private readonly IRandom _rng;
        private readonly string _classId;
        private readonly Func<int> _level;
        private readonly List<ItemInstance> _stock = new List<ItemInstance>();
        private readonly List<(ItemInstance item, long price)> _buyback = new List<(ItemInstance, long)>();
        private int _stockLevel = -1;

        /// <summary>Creates the shop of the first vendor in the data.</summary>
        public VendorShop(ItemGenerator generator, PlayerItems items, ReagentCrafting crafting, string classId, Func<int> level, IRandom rng)
        {
            _generator = generator ?? throw new ArgumentNullException(nameof(generator));
            _items = items ?? throw new ArgumentNullException(nameof(items));
            _crafting = crafting ?? throw new ArgumentNullException(nameof(crafting));
            _level = level ?? throw new ArgumentNullException(nameof(level));
            _rng = rng ?? throw new ArgumentNullException(nameof(rng));
            _classId = classId;
            Pricing = new ItemPricing(generator.Catalog);
        }

        /// <summary>Prices.</summary>
        public ItemPricing Pricing { get; }
        /// <summary>The vendor.</summary>
        public VendorDef Vendor => Pricing.Vendor;
        /// <summary>Raised when the stock or the buyback shelf changes.</summary>
        public event Action Changed;
        /// <summary>Items sold to the vendor, oldest first, with the price to get them back.</summary>
        public IReadOnlyList<(ItemInstance item, long price)> Buyback => _buyback;

        /// <summary>What is for sale now.</summary>
        public IReadOnlyList<ItemInstance> Stock
        {
            get
            {
                if (_stockLevel != _level()) Restock();
                return _stock;
            }
        }

        /// <summary>Rolls a new stock.</summary>
        public void Restock()
        {
            _stockLevel = _level();
            _stock.Clear();
            GameDatabase db = _generator.Db;
            foreach (VendorStockItem s in Vendor.StockItems)
                for (int i = 0; i < s.Count; i++)
                {
                    ItemBaseDef b = _generator.PickBase(_stockLevel, _classId, null, Vendor.SmartLoot, _rng);
                    if (b == null) continue;
                    ItemInstance item = _generator.CreateFromBase(b, s.Rarity, _stockLevel, _rng);
                    item.Identified = true;
                    _stock.Add(item);
                }
            foreach (TonicBaseDef t in db.Tonics)
                if (t.DropLevel <= _stockLevel) _stock.Add(_generator.CreateTonic(t.Id, RarityIds.Common, _stockLevel, _rng));
            foreach (string r in Vendor.StockReagents) _stock.Add(_generator.CreateReagent(r, Vendor.ReagentStockPerRefresh, _rng));
            if (Vendor.SellsAllClassRites)
                foreach (string id in db.Classes.Get(_classId).RitePool)
                    if (db.Rites.Get(id).UnlockLevel <= _stockLevel) _stock.Add(_generator.CreateRite(id, _rng));
            var glyphs = new List<GlyphDef>();
            foreach (GlyphDef g in db.Glyphs) if (g.MinDropLevel <= _stockLevel) glyphs.Add(g);
            for (int i = 0; i < Vendor.RandomGlyphsInStock && glyphs.Count > 0; i++)
            {
                int at = _rng.NextInt(0, glyphs.Count);
                _stock.Add(_generator.CreateGlyph(glyphs[at].Id, _rng));
                glyphs.RemoveAt(at);
            }
            Changed?.Invoke();
        }

        /// <summary>Buys an item of the stock (one unit of a reagent). Tonics never run out.</summary>
        public DealOutcome Buy(ItemInstance item)
        {
            if (item == null || !_stock.Contains(item)) return DealOutcome.NotForSale;
            long price = Pricing.BuyPrice(item);
            if (price < 0) return DealOutcome.NotForSale;
            if (!_items.Wallet.CanAfford(price)) return DealOutcome.NotEnoughMoney;
            ItemInstance bought = item.Clone(ItemCatalog.NewInstanceId(_rng));
            bought.StackCount = 1;
            if (!_items.TryPickUp(bought)) return DealOutcome.NoRoom;
            _items.Wallet.TrySpend(price);
            if (item.Kind == ItemKind.Reagent && item.StackCount > 1) item.StackCount--;
            else if (item.Kind != ItemKind.Tonic) _stock.Remove(item);
            Changed?.Invoke();
            return DealOutcome.Done;
        }

        /// <summary>Sells an item of the inventory.</summary>
        public DealOutcome Sell(string instanceId)
        {
            GridPlacement p = _items.Inventory.Find(instanceId);
            if (p == null || !Pricing.CanSell(p.Item)) return DealOutcome.NotForSale;
            ItemInstance item = p.Item;
            long price = Pricing.SellPrice(item);
            _items.Inventory.Remove(instanceId);
            _items.Wallet.Add(price);
            _buyback.Add((item, price));
            if (_buyback.Count > Vendor.Buyback.Slots) _buyback.RemoveAt(0);
            Changed?.Invoke();
            return DealOutcome.Done;
        }

        /// <summary>Buys a sold item back for what the vendor paid.</summary>
        public DealOutcome BuyBack(int index)
        {
            if (index < 0 || index >= _buyback.Count) return DealOutcome.NotForSale;
            (ItemInstance item, long price) = _buyback[index];
            if (!_items.Wallet.CanAfford(price)) return DealOutcome.NotEnoughMoney;
            if (!_items.TryPickUp(item)) return DealOutcome.NoRoom;
            _items.Wallet.TrySpend(price);
            _buyback.RemoveAt(index);
            Changed?.Invoke();
            return DealOutcome.Done;
        }

        /// <summary>Price to identify everything unidentified in the inventory.</summary>
        public long IdentifyAllPrice()
        {
            long sum = 0;
            foreach (GridPlacement p in _items.Inventory.Items) if (!p.Item.Identified) sum += Pricing.IdentifyPrice(p.Item);
            return sum;
        }

        /// <summary>Identifies everything in the inventory. <paramref name="sanityCost"/> is what the uniques take.</summary>
        public DealOutcome IdentifyAll(out double sanityCost)
        {
            sanityCost = 0;
            long price = IdentifyAllPrice();
            if (price == 0) return DealOutcome.NotForSale;
            if (!_items.Wallet.TrySpend(price)) return DealOutcome.NotEnoughMoney;
            foreach (GridPlacement p in _items.Inventory.Items) sanityCost += _crafting.Identify(p.Item);
            Changed?.Invoke();
            return DealOutcome.Done;
        }
    }
}
