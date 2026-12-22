using System.Collections.Generic;
using Newtonsoft.Json;

namespace DrownedStar.Core.Items
{
    /// <summary>What kind of thing an item instance is.</summary>
    public enum ItemKind
    {
        /// <summary>Equipment from item_bases.json (weapons, armour, accessories), including uniques.</summary>
        Equipment,
        /// <summary>A Rite (skill item), rites.json.</summary>
        Rite,
        /// <summary>A Glyph (support item), glyphs.json.</summary>
        Glyph,
        /// <summary>A Reagent stack, reagents.json.</summary>
        Reagent,
        /// <summary>A Tonic, tonics.json.</summary>
        Tonic,
        /// <summary>A quest item, quests.json quest_items.</summary>
        QuestItem,
    }

    /// <summary>One rolled affix (or implicit) on an item: which affix, which tier, and the rolled values in stat order.</summary>
    public sealed class AffixRoll
    {
        /// <summary>Affix id (affixes.json / tonics.json affixes), or null for implicits.</summary>
        [JsonProperty("affix")] public string AffixId { get; set; }

        /// <summary>
        /// Tier number (1 = best). 0 for implicits and unique mods; on an affix (non-null <see cref="AffixId"/>)
        /// 0 means the "T0" tier reached only through a Shard of the Hue ascension.
        /// </summary>
        [JsonProperty("tier")] public int Tier { get; set; }

        /// <summary>Rolled values, one per stat of the tier (or of the implicit/unique mod list).</summary>
        [JsonProperty("values")] public List<double> Values { get; set; } = new List<double>();

        /// <summary>Deep copy.</summary>
        public AffixRoll Clone() => new AffixRoll { AffixId = AffixId, Tier = Tier, Values = new List<double>(Values) };
    }

    /// <summary>
    /// A concrete item: the runtime object and its save form are the same plain class, so inventory, stash,
    /// equipment, ground items and saves all share it. Definitions (base, affix tiers, unique text) are looked
    /// up in the GameDatabase by id; only rolls are stored here.
    /// </summary>
    public sealed class ItemInstance
    {
        /// <summary>Unique instance id (also used as the <c>StatModifier.Source</c> of its modifiers).</summary>
        [JsonProperty("uid")] public string InstanceId { get; set; }

        /// <summary>Kind of item.</summary>
        [JsonProperty("kind")] public ItemKind Kind { get; set; }

        /// <summary>Definition id: base_*, rite_*, glyph_*, reag_*, base_tonic_*, qitem_*.</summary>
        [JsonProperty("def")] public string DefinitionId { get; set; }

        /// <summary>Unique id (uniq_*) when the item is an Eldritch Unique, else null.</summary>
        [JsonProperty("unique", NullValueHandling = NullValueHandling.Ignore)] public string UniqueId { get; set; }

        /// <summary>Rarity id: common, magic, rare, unique.</summary>
        [JsonProperty("rarity")] public string Rarity { get; set; } = "common";

        /// <summary>Item level (affix tier gate).</summary>
        [JsonProperty("ilvl")] public int ItemLevel { get; set; } = 1;

        /// <summary>False while unidentified (rares and uniques drop unidentified, D51).</summary>
        [JsonProperty("identified")] public bool Identified { get; set; } = true;

        /// <summary>
        /// Rolled base implicits, one <see cref="AffixRoll"/> per base implicit in item_bases.json order
        /// (<see cref="AffixRoll.AffixId"/> null, tier 0, one value). Tonic and reagent items have none.
        /// </summary>
        [JsonProperty("implicits")] public List<AffixRoll> Implicits { get; set; } = new List<AffixRoll>();

        /// <summary>
        /// Unique items only: the rolled fixed mods, one value per <c>uniques.json mods[]</c> entry in order
        /// (<see cref="AffixRoll.AffixId"/> = the unique id). Null for other items.
        /// </summary>
        [JsonProperty("unique_mods", NullValueHandling = NullValueHandling.Ignore)] public AffixRoll UniqueMods { get; set; }

        /// <summary>
        /// True once a Shard of the Hue has touched the item: every reagent except the Loupe refuses it (ITEMS §7).
        /// </summary>
        [JsonProperty("hue_touched", DefaultValueHandling = DefaultValueHandling.Ignore)] public bool HueTouched { get; set; }

        /// <summary>
        /// Hue implicit granted by a Shard of the Hue, or null. <see cref="AffixRoll.Tier"/> holds the index into
        /// <c>reagents.json reag_hue_shard.hue_implicits</c>; one value. When set it replaces the base implicits.
        /// </summary>
        [JsonProperty("hue_implicit", NullValueHandling = NullValueHandling.Ignore)] public AffixRoll HueImplicit { get; set; }

        /// <summary>Rolled prefixes and suffixes.</summary>
        [JsonProperty("affixes")] public List<AffixRoll> Affixes { get; set; } = new List<AffixRoll>();

        /// <summary>Generated name for rares ("Grave Lantern"); null otherwise.</summary>
        [JsonProperty("name", NullValueHandling = NullValueHandling.Ignore)] public string RareName { get; set; }

        /// <summary>Name given by a quest reward ("Ada's Lucky Horseshoe Nail"); null otherwise.</summary>
        [JsonProperty("given_name", NullValueHandling = NullValueHandling.Ignore)] public string GivenName { get; set; }

        /// <summary>Fixed mods of a quest reward on top of its rolls; null otherwise.</summary>
        [JsonProperty("given_mods", NullValueHandling = NullValueHandling.Ignore)] public List<Data.StatMod> GivenMods { get; set; }

        /// <summary>Stack size (reagents) — 1 for everything else.</summary>
        [JsonProperty("stack")] public int StackCount { get; set; } = 1;

        /// <summary>Tonic charges currently held (tonics only).</summary>
        [JsonProperty("charges", NullValueHandling = NullValueHandling.Ignore)] public int? Charges { get; set; }

        /// <summary>True when <see cref="Rarity"/> equals the given rarity id.</summary>
        public bool IsRarity(string rarityId) => Rarity == rarityId;

        /// <summary>Deep copy with a new instance id (stack splits, tests).</summary>
        public ItemInstance Clone(string newInstanceId)
        {
            var c = new ItemInstance
            {
                InstanceId = newInstanceId,
                Kind = Kind,
                DefinitionId = DefinitionId,
                UniqueId = UniqueId,
                Rarity = Rarity,
                ItemLevel = ItemLevel,
                Identified = Identified,
                RareName = RareName,
                GivenName = GivenName,
                GivenMods = GivenMods == null ? null : new List<Data.StatMod>(GivenMods),
                StackCount = StackCount,
                Charges = Charges,
                HueTouched = HueTouched,
                UniqueMods = UniqueMods?.Clone(),
                HueImplicit = HueImplicit?.Clone(),
            };
            foreach (AffixRoll r in Implicits) c.Implicits.Add(r.Clone());
            foreach (AffixRoll r in Affixes) c.Affixes.Add(r.Clone());
            return c;
        }
    }

    /// <summary>An item at a grid position (inventory or stash tab). (0,0) is the top-left cell.</summary>
    public sealed class GridPlacement
    {
        /// <summary>Column of the item's top-left cell.</summary>
        [JsonProperty("x")] public int X { get; set; }

        /// <summary>Row of the item's top-left cell.</summary>
        [JsonProperty("y")] public int Y { get; set; }

        /// <summary>The item.</summary>
        [JsonProperty("item")] public ItemInstance Item { get; set; }
    }
}
