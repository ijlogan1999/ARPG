using System.Collections.Generic;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Items
{
    /// <summary>Everything an item roll depends on (MECHANICS / loot_tables.json rules).</summary>
    public struct LootContext
    {
        /// <summary>Monster or area level that sets the item level.</summary>
        public int AreaLevel;
        /// <summary>Monster rarity of the killed enemy (chests: Normal).</summary>
        public MonsterRarity MonsterRarity;
        /// <summary>Player's item_rarity_pct plus sanity-state and Unseen bonuses.</summary>
        public double ItemRarityPct;
        /// <summary>Player's item_quantity_pct plus bonuses.</summary>
        public double ItemQuantityPct;
        /// <summary>Killed enemy was Unseen.</summary>
        public bool IsUnseen;
        /// <summary>Player class id for smart loot.</summary>
        public string PlayerClassId;
    }

    /// <summary>
    /// Rolls items from loot tables, bases, affix pools and unique pools, and applies reagent crafting.
    /// </summary>
    // TODO(swarm): Items Programmer — implement ItemGenerator (rarity weights + ilvl curve, base pick with
    // smart loot, affix count/tier weights, prefix/suffix limits, one affix per group, rare names, uniques,
    // reagents rules, tonics) with deterministic tests seeded through IRandom.
    public interface IItemGenerator
    {
        /// <summary>Rolls every drop for one loot table pull.</summary>
        List<ItemInstance> RollLoot(string lootTableId, in LootContext context, IRandom rng);

        /// <summary>Creates an item of a base at a rarity (vendor stock, quest rewards, starting gear).</summary>
        ItemInstance Create(string baseId, string rarity, int itemLevel, IRandom rng);

        /// <summary>Stat modifiers an equipped item grants (sources = item instance id). Local mods are folded into the item's own properties.</summary>
        IReadOnlyList<StatModifier> GetModifiers(ItemInstance item);
    }

    /// <summary>A grid container: the 12 × 5 inventory or a 12 × 12 stash tab.</summary>
    // TODO(swarm): Items Programmer — implement grid Inventory/Stash (shape fitting, auto-place, swap, stacking reagents)
    // and Equipment (slot rules, two-handers, attribute/level requirements, add/remove item modifiers on the StatCollection).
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
