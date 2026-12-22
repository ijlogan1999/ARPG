using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Rng;

namespace DrownedStar.Core.Items
{
    /// <summary>Item rarity ids as used in data and on <see cref="ItemInstance.Rarity"/>.</summary>
    public static class RarityIds
    {
        /// <summary><c>common</c></summary>
        public const string Common = "common";
        /// <summary><c>magic</c></summary>
        public const string Magic = "magic";
        /// <summary><c>rare</c></summary>
        public const string Rare = "rare";
        /// <summary><c>unique</c></summary>
        public const string Unique = "unique";

        /// <summary>Rank of a rarity id (common 0 … unique 3). Throws on unknown ids.</summary>
        public static int Rank(string rarityId) => (int)GameIds.ParseItemRarity(rarityId);

        /// <summary>The higher of two rarity ids.</summary>
        public static string Max(string a, string b) => Rank(a) >= Rank(b) ? a : b;
    }

    /// <summary>
    /// Read-only item lookups built once over a <see cref="GameDatabase"/>: bases, affix pools, sizes, stacks,
    /// names and stat locality. Shared by the generator, inventory, equipment, crafting, loot and vendor.
    /// </summary>
    public sealed class ItemCatalog
    {
        private readonly Dictionary<string, HashSet<string>> _baseTags = new Dictionary<string, HashSet<string>>(StringComparer.Ordinal);
        private readonly Dictionary<int, double> _tierWeights = new Dictionary<int, double>();
        private readonly Dictionary<string, UniqueDef> _uniqueByName = new Dictionary<string, UniqueDef>(StringComparer.OrdinalIgnoreCase);

        /// <summary>The database.</summary>
        public GameDatabase Db { get; }

        /// <summary>All prefixes in file order.</summary>
        public IReadOnlyList<AffixDef> Prefixes { get; }

        /// <summary>All suffixes in file order.</summary>
        public IReadOnlyList<AffixDef> Suffixes { get; }

        /// <summary>Creates the catalog.</summary>
        public ItemCatalog(GameDatabase db)
        {
            Db = db ?? throw new ArgumentNullException(nameof(db));
            foreach (ItemBaseDef b in db.ItemBases) _baseTags[b.Id] = new HashSet<string>(b.Tags, StringComparer.Ordinal);
            var pre = new List<AffixDef>();
            var suf = new List<AffixDef>();
            foreach (AffixDef a in db.Affixes)
            {
                if (a.Type == "prefix") pre.Add(a);
                else if (a.Type == "suffix") suf.Add(a);
                else throw new InvalidOperationException("affix " + a.Id + " has unknown type '" + a.Type + "'");
            }
            Prefixes = pre;
            Suffixes = suf;
            foreach (var tw in db.AffixesData.Rules.TierWeights) _tierWeights[tw.Tier] = tw.Weight;
            foreach (UniqueDef u in db.Uniques) _uniqueByName[u.Name] = u;
        }

        /// <summary>Base of an equipment item (throws naming the id when unknown or not equipment).</summary>
        public ItemBaseDef GetBase(ItemInstance item)
        {
            if (item.Kind != ItemKind.Equipment)
                throw new ArgumentException("item " + item.InstanceId + " (" + item.DefinitionId + ") is " + item.Kind + ", not equipment");
            return Db.ItemBases.Get(item.DefinitionId);
        }

        /// <summary>Unique definition of an item, or null when it is not a unique.</summary>
        public UniqueDef GetUnique(ItemInstance item) => string.IsNullOrEmpty(item.UniqueId) ? null : Db.Uniques.Get(item.UniqueId);

        /// <summary>Tags of a base (affix eligibility).</summary>
        public HashSet<string> TagsOf(string baseId)
        {
            if (!_baseTags.TryGetValue(baseId, out var t)) throw new KeyNotFoundException("item base '" + baseId + "' not found");
            return t;
        }

        /// <summary>Selection weight of an affix tier (affixes.json rules.tier_weights; tier 0 / unknown tiers weigh as tier 1).</summary>
        public double TierWeight(int tier)
        {
            if (_tierWeights.TryGetValue(tier, out double w)) return w;
            if (_tierWeights.TryGetValue(1, out w)) return w;
            throw new KeyNotFoundException("no tier weight for tier " + tier);
        }

        /// <summary>True when a stat only modifies the item it is on (stats.json scope <c>item_local</c>).</summary>
        public bool IsItemLocalStat(string statId) => Db.Stats.TryGet(statId, out StatDef s) && s.Scope == "item_local";

        /// <summary>Grid size (w, h) of any item kind.</summary>
        public (int w, int h) SizeOf(ItemInstance item)
        {
            var inv = Db.Constants.Inventory.OtherGridSizes;
            switch (item.Kind)
            {
                case ItemKind.Equipment:
                {
                    GridSize g = Db.ItemBases.Get(item.DefinitionId).Grid;
                    return (g.W, g.H);
                }
                case ItemKind.Tonic: return ((int)Db.TonicsData.Rules.Grid.W, (int)Db.TonicsData.Rules.Grid.H);
                case ItemKind.Reagent: return ((int)inv.Reagent.W, (int)inv.Reagent.H);
                case ItemKind.Rite: return ((int)inv.Rite.W, (int)inv.Rite.H);
                case ItemKind.Glyph: return ((int)inv.Glyph.W, (int)inv.Glyph.H);
                default: return (1, 1);
            }
        }

        /// <summary>Maximum stack size: the reagent's <c>stack</c>; 1 for everything else.</summary>
        public int MaxStack(ItemInstance item) => item.Kind == ItemKind.Reagent ? Db.Reagents.Get(item.DefinitionId).Stack : 1;

        /// <summary>True when <paramref name="incoming"/> can merge into <paramref name="stack"/> (same reagent id).</summary>
        public bool CanStack(ItemInstance stack, ItemInstance incoming) =>
            stack != null && incoming != null && stack.Kind == ItemKind.Reagent && incoming.Kind == ItemKind.Reagent
            && stack.DefinitionId == incoming.DefinitionId && !ReferenceEquals(stack, incoming);

        /// <summary>Primary attribute id (<c>str</c>/<c>dex</c>/<c>int</c>) of a class, or null when the class id is null/empty.</summary>
        public string PrimaryAttributeOf(string classId) => string.IsNullOrEmpty(classId) ? null : Db.Classes.Get(classId).PrimaryAttribute;

        /// <summary>Required value of an attribute on a base (0 when none).</summary>
        public static int AttrReq(ItemBaseDef b, string attr)
        {
            switch (attr)
            {
                case "str": return b.AttrReq.Str ?? 0;
                case "dex": return b.AttrReq.Dex ?? 0;
                case "int": return b.AttrReq.Int ?? 0;
                default: throw new ArgumentException("unknown attribute '" + attr + "'");
            }
        }

        /// <summary>True when a unique with this exact name exists (rare names must not collide).</summary>
        public bool IsUniqueName(string name) => name != null && _uniqueByName.ContainsKey(name);

        /// <summary>Rare-name second-word group of a base (via its item class).</summary>
        public string NameGroupOf(ItemBaseDef b) => Db.ItemClasses.Get(b.ItemClass).NameGroup;

        /// <summary>
        /// Display name: unidentified rares/uniques read "Unexamined &lt;Base&gt;"; uniques use their name; rares the
        /// generated name; magic items "&lt;Prefix&gt; &lt;Base&gt; &lt;Suffix&gt;"; everything else the definition name.
        /// </summary>
        public string DisplayName(ItemInstance item)
        {
            switch (item.Kind)
            {
                case ItemKind.Reagent: return Db.Reagents.Get(item.DefinitionId).Name;
                case ItemKind.Rite: return Db.Rites.Get(item.DefinitionId).Name;
                case ItemKind.Glyph: return Db.Glyphs.Get(item.DefinitionId).Name;
                case ItemKind.QuestItem: return Db.QuestItems.Get(item.DefinitionId).Name;
                case ItemKind.Tonic: return MagicName(item, Db.Tonics.Get(item.DefinitionId).Name, true);
            }
            ItemBaseDef b = GetBase(item);
            if (!item.Identified) return "Unexamined " + b.Name;
            if (!string.IsNullOrEmpty(item.GivenName)) return item.GivenName;
            if (item.Rarity == RarityIds.Unique && item.UniqueId != null) return Db.Uniques.Get(item.UniqueId).Name;
            if (item.Rarity == RarityIds.Rare && !string.IsNullOrEmpty(item.RareName)) return item.RareName;
            if (item.Rarity == RarityIds.Magic) return MagicName(item, b.Name, false);
            return b.Name;
        }

        private string MagicName(ItemInstance item, string baseName, bool tonic)
        {
            string pre = null, suf = null;
            foreach (AffixRoll r in item.Affixes)
            {
                string type, name;
                if (tonic) { var t = Db.TonicAffixes.Get(r.AffixId); type = t.Type; name = t.Name; }
                else { var a = Db.Affixes.Get(r.AffixId); type = a.Type; name = a.Name; }
                if (type == "prefix" && pre == null) pre = name;
                else if (type == "suffix" && suf == null) suf = name;
            }
            string s = baseName;
            if (pre != null) s = pre + " " + s;
            if (suf != null) s = s + " " + suf;
            return s;
        }

        /// <summary>New unique instance id <c>it_xxxxxxxxxxxxxxxx</c> drawn from <paramref name="rng"/> (deterministic per seed).</summary>
        public static string NewInstanceId(IRandom rng)
        {
            ulong v = ((ulong)rng.NextUInt() << 32) | rng.NextUInt();
            return "it_" + v.ToString("x16");
        }
    }
}
