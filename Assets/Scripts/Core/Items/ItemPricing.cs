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
    /// Item values and vendor prices (ITEMS §10), every number from the vendor's vendors.json entry:
    /// value = vendor_base_value × rarity_mult × (1 + ilvl_coef·ilvl) × (1 + affix_coef·affixes) (uniques count as
    /// <c>unique_affix_equivalent</c> affixes); sell = max(1, floor(value × sell_factor)), × unidentified_sell_factor when
    /// unidentified; buy = ceil(value × buy_factor). Reagents use their reagents.json prices; Rites and Glyphs use
    /// <c>skill_prices</c>. Quest items cannot be sold.
    /// </summary>
    public sealed class ItemPricing
    {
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
            VendorValueCoefficients k = Vendor.ValueCoefficients;
            int n = item.Rarity == RarityIds.Unique ? k.UniqueAffixEquivalent : item.Affixes.Count;
            return baseValue * RarityMult(item.Rarity) * (1 + k.IlvlCoef * item.ItemLevel) * (1 + k.AffixCoef * n);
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
                case ItemKind.Glyph: return Math.Max(1, (long)Math.Floor(SkillBuyPrice(item) / Vendor.SkillPrices.SellDivisor));
            }
            double v = Value(item) * Vendor.SellFactor;
            if (!item.Identified) v *= Vendor.UnidentifiedSellFactor;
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
            return (long)Math.Ceiling(Value(item) * Vendor.BuyFactor);
        }

        private double SkillBuyPrice(ItemInstance item)
        {
            VendorSkillPrices p = Vendor.SkillPrices;
            if (item.Kind == ItemKind.Rite) return p.RitePerUnlockLevel * Math.Max(1, _catalog.Db.Rites.Get(item.DefinitionId).UnlockLevel);
            return p.GlyphBase + p.GlyphPerMinDropLevel * _catalog.Db.Glyphs.Get(item.DefinitionId).MinDropLevel;
        }

        /// <summary>"Examine All" price for one item: <c>identify.price_base + price_per_ilvl × max(1, ilvl)</c> ($2 + ilvl).</summary>
        public long IdentifyPrice(ItemInstance item) =>
            (long)Math.Ceiling(Vendor.Identify.PriceBase + Vendor.Identify.PricePerIlvl * Math.Max(1, item.ItemLevel));
    }
}
