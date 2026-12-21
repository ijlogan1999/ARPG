using System;
using DrownedStar.Core.Data;

namespace DrownedStar.Core.Items
{
    /// <summary>The player's dollars (D52). Not an inventory item.</summary>
    public sealed class Wallet
    {
        /// <summary>Current dollars (never negative).</summary>
        public long Dollars { get; private set; }

        /// <summary>Raised with the new balance after any change.</summary>
        public event Action<long> Changed;

        /// <summary>Creates a wallet.</summary>
        public Wallet(long dollars = 0) { if (dollars < 0) throw new ArgumentOutOfRangeException(nameof(dollars)); Dollars = dollars; }

        /// <summary>Adds dollars (pickups, sales).</summary>
        public void Add(long amount)
        {
            if (amount < 0) throw new ArgumentOutOfRangeException(nameof(amount), "use TrySpend to remove dollars");
            if (amount == 0) return;
            Dollars += amount;
            Changed?.Invoke(Dollars);
        }

        /// <summary>True when the wallet holds at least <paramref name="amount"/>.</summary>
        public bool CanAfford(long amount) => amount <= Dollars;

        /// <summary>Spends dollars if affordable.</summary>
        public bool TrySpend(long amount)
        {
            if (amount < 0) throw new ArgumentOutOfRangeException(nameof(amount));
            if (amount > Dollars) return false;
            if (amount == 0) return true;
            Dollars -= amount;
            Changed?.Invoke(Dollars);
            return true;
        }

        /// <summary>Sets the balance (save load).</summary>
        public void Set(long dollars)
        {
            Dollars = Math.Max(0, dollars);
            Changed?.Invoke(Dollars);
        }
    }

    /// <summary>
    /// Item values and vendor prices (ITEMS §10, vendors.json):
    /// value = vendor_base_value × rarity_mult × (1 + 0.05·ilvl) × (1 + 0.08·affixes) (uniques count as 4 affixes);
    /// sell to vendor = max(1, floor(value × 0.5)), half again when unidentified; buy = ceil(value × 4).
    /// Reagents use their reagents.json prices. Rite and Glyph prices are provisional (no data yet; see remarks).
    /// </summary>
    /// <remarks>
    /// Rites: buy $20 × unlock_level; Glyphs: buy $40 + $10 × min_drop_level; both sell for 1/8 of that (the same
    /// 8× spread as equipment). Quest items cannot be sold. Move these to vendors.json when the data gains fields.
    /// </remarks>
    public sealed class ItemPricing
    {
        // Coefficients stated in vendors.json item_value_formula / sell_to_vendor / buy_from_vendor text.
        private const double IlvlCoef = 0.05, AffixCoef = 0.08, SellFactor = 0.5, UnidentifiedSellFactor = 0.5, BuyFactor = 4;
        private const int UniqueAffixEquivalent = 4;
        private const double RitePricePerUnlockLevel = 20, GlyphPriceBase = 40, GlyphPricePerLevel = 10, SkillSellDivisor = 8;
        // vendors.json identify.price_formula "2 + ilvl (dollars)".
        private const long IdentifyBase = 2;

        private readonly ItemCatalog _catalog;

        /// <summary>The vendor whose multipliers are used.</summary>
        public VendorDef Vendor { get; }

        /// <summary>Creates pricing for a vendor (default: the first in vendors.json).</summary>
        public ItemPricing(ItemCatalog catalog, string vendorId = null)
        {
            _catalog = catalog ?? throw new ArgumentNullException(nameof(catalog));
            Vendor = vendorId != null ? catalog.Db.Vendors.Get(vendorId) : catalog.Db.VendorsData.Vendors[0];
        }

        private double RarityMult(string rarity)
        {
            var m = Vendor.RarityMult;
            switch (rarity)
            {
                case RarityIds.Magic: return m.Magic;
                case RarityIds.Rare: return m.Rare;
                case RarityIds.Unique: return m.Unique;
                default: return m.Common;
            }
        }

        /// <summary>Base value of an equipment item or tonic (0 for other kinds).</summary>
        public double Value(ItemInstance item)
        {
            double baseValue;
            if (item.Kind == ItemKind.Equipment) baseValue = _catalog.GetBase(item).VendorBaseValue;
            else if (item.Kind == ItemKind.Tonic) baseValue = _catalog.Db.Tonics.Get(item.DefinitionId).VendorBaseValue;
            else return 0;
            int n = item.Rarity == RarityIds.Unique ? UniqueAffixEquivalent : item.Affixes.Count;
            return baseValue * RarityMult(item.Rarity) * (1 + IlvlCoef * item.ItemLevel) * (1 + AffixCoef * n);
        }

        /// <summary>True when the vendor will buy the item (quest items never).</summary>
        public bool CanSell(ItemInstance item) => item != null && item.Kind != ItemKind.QuestItem;

        /// <summary>Dollars the vendor pays for the item (whole stack for reagents).</summary>
        public long SellPrice(ItemInstance item)
        {
            switch (item.Kind)
            {
                case ItemKind.QuestItem: return 0;
                case ItemKind.Reagent: return (long)Math.Floor(_catalog.Db.Reagents.Get(item.DefinitionId).VendorSell) * item.StackCount;
                case ItemKind.Rite:
                case ItemKind.Glyph: return Math.Max(1, (long)Math.Floor(SkillBuyPrice(item) / SkillSellDivisor));
            }
            double v = Value(item) * SellFactor;
            if (!item.Identified) v *= UnidentifiedSellFactor;
            return Math.Max(1, (long)Math.Floor(v));
        }

        /// <summary>Dollars the vendor charges for the item (per unit for reagents; -1 when the vendor never sells it).</summary>
        public long BuyPrice(ItemInstance item)
        {
            switch (item.Kind)
            {
                case ItemKind.QuestItem: return -1;
                case ItemKind.Reagent:
                {
                    double? p = _catalog.Db.Reagents.Get(item.DefinitionId).VendorBuy;
                    return p.HasValue ? (long)Math.Ceiling(p.Value) : -1;
                }
                case ItemKind.Rite:
                case ItemKind.Glyph: return (long)Math.Ceiling(SkillBuyPrice(item));
            }
            return (long)Math.Ceiling(Value(item) * BuyFactor);
        }

        private double SkillBuyPrice(ItemInstance item)
        {
            if (item.Kind == ItemKind.Rite) return RitePricePerUnlockLevel * Math.Max(1, _catalog.Db.Rites.Get(item.DefinitionId).UnlockLevel);
            return GlyphPriceBase + GlyphPricePerLevel * _catalog.Db.Glyphs.Get(item.DefinitionId).MinDropLevel;
        }

        /// <summary>"Examine All" price for one item: $2 + ilvl.</summary>
        public long IdentifyPrice(ItemInstance item) => IdentifyBase + Math.Max(1, item.ItemLevel);
    }
}
