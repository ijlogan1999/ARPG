using System.Collections.Generic;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Items
{
    /// <summary>Everything a loot roll depends on (loot_tables.json rules, ITEMS §9).</summary>
    public struct LootContext
    {
        /// <summary>
        /// Monster level, or area level for chests. Item level = this, +1 for unique/boss monsters and encounters
        /// whose table <c>monster_rarity</c> is unique or boss (capped at 100).
        /// </summary>
        public int AreaLevel;
        /// <summary>Monster rarity of the killed enemy (informational; the table id decides the roll).</summary>
        public MonsterRarity MonsterRarity;
        /// <summary>
        /// The player's own <c>item_rarity_pct</c> (gear, unique effects such as "Unseen you kill drop items with
        /// 50% increased Rarity"). The dropper adds the table, Unseen and sanity-state (D29) bonuses itself.
        /// </summary>
        public double ItemRarityPct;
        /// <summary>The player's own item quantity bonus in percent (none in the slice); table and Unseen bonuses are added by the dropper.</summary>
        public double ItemQuantityPct;
        /// <summary>Killed enemy was Unseen (+100% rarity, +50% quantity, magic floor, reagent ×2, Shard weight ×5; Rite/Glyph chance ×2).</summary>
        public bool IsUnseen;
        /// <summary>Player class id: smart loot and the Rite pool (D41). Null = no smart loot and no Rite drops.</summary>
        public string PlayerClassId;
        /// <summary>True while the player knows nothing of magic: no Rites and no Glyphs drop.</summary>
        public bool NoMagic;
        /// <summary>The player's sanity state at the kill (D29 rarity bonus).</summary>
        public SanityState SanityState;
        /// <summary>First time this encounter is defeated (encounter unique pools, extra unique rolls, quest items).</summary>
        public bool FirstKill;
        /// <summary>Says whether a quest still needs an item of the table; null = quest items drop on the first kill.</summary>
        public System.Func<string, bool> NeedsQuestItem;
        /// <summary>Rite ids the player already owns (×4 smart-loot weight on the others). Null = none owned.</summary>
        public ICollection<string> OwnedRiteIds;
    }

    /// <summary>
    /// Rolls items from loot tables, bases, affix pools and unique pools, and applies reagent crafting.
    /// </summary>
    /// <remarks>Implemented by <see cref="ItemGenerator"/>; full loot results (dollars too) come from <c>Loot.LootDropper</c>.</remarks>
    public interface IItemGenerator
    {
        /// <summary>Rolls every item drop of one loot table (dollars are only in <c>LootDropper.Roll</c>'s result).</summary>
        List<ItemInstance> RollLoot(string lootTableId, in LootContext context, IRandom rng);

        /// <summary>Creates an item of a base at a rarity (vendor stock, quest rewards, starting gear).</summary>
        ItemInstance Create(string baseId, string rarity, int itemLevel, IRandom rng);

        /// <summary>Stat modifiers an equipped item grants (sources = item instance id). Local mods are folded into the item's own properties.</summary>
        IReadOnlyList<StatModifier> GetModifiers(ItemInstance item);
    }

    /// <summary>A grid container: the 12 × 5 inventory or a 12 × 12 stash tab.</summary>
    /// <remarks>Implemented by <see cref="InventoryGrid"/>; equipment is <see cref="Equipment"/>.</remarks>
    public interface IInventoryGrid
    {
        /// <summary>Width in cells.</summary>
        int Width { get; }
        /// <summary>Height in cells.</summary>
        int Height { get; }
        /// <summary>Items and their positions.</summary>
        IReadOnlyList<GridPlacement> Items { get; }
        /// <summary>True when the item fits at (x, y) without overlap.</summary>
        bool CanPlace(ItemInstance item, int x, int y);
        /// <summary>Places at the first free spot (row-major). Returns false when full.</summary>
        bool TryAutoPlace(ItemInstance item);
        /// <summary>Removes an item by instance id; returns it or null.</summary>
        ItemInstance Remove(string instanceId);
    }
}
