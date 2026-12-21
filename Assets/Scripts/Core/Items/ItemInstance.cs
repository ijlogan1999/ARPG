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

        /// <summary>Tier number (1 = best). 0 for implicits and unique mods.</summary>
        [JsonProperty("tier")] public int Tier { get; set; }

        /// <summary>Rolled values, one per stat of the tier (or of the implicit/unique mod list).</summary>
        [JsonProperty("values")] public List<double> Values { get; set; } = new List<double>();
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

        /// <summary>Rolled implicit values (base implicits, or the unique's fixed mod rolls).</summary>
        [JsonProperty("implicits")] public List<AffixRoll> Implicits { get; set; } = new List<AffixRoll>();

        /// <summary>Rolled prefixes and suffixes.</summary>
        [JsonProperty("affixes")] public List<AffixRoll> Affixes { get; set; } = new List<AffixRoll>();

        /// <summary>Generated name for rares ("Grave Lantern"); null otherwise.</summary>
        [JsonProperty("name", NullValueHandling = NullValueHandling.Ignore)] public string RareName { get; set; }

        /// <summary>Stack size (reagents) — 1 for everything else.</summary>
        [JsonProperty("stack")] public int StackCount { get; set; } = 1;

        /// <summary>Tonic charges currently held (tonics only).</summary>
        [JsonProperty("charges", NullValueHandling = NullValueHandling.Ignore)] public int? Charges { get; set; }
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
