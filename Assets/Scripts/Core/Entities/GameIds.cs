using System;
using System.Collections.Generic;

namespace DrownedStar.Core.Entities
{
    /// <summary>Damage types (CANON). Ids: <c>physical</c>, <c>fire</c>, <c>cold</c>, <c>lightning</c>, <c>eldritch</c>.</summary>
    public enum DamageType
    {
        /// <summary><c>physical</c></summary>
        Physical = 0,
        /// <summary><c>fire</c></summary>
        Fire = 1,
        /// <summary><c>cold</c></summary>
        Cold = 2,
        /// <summary><c>lightning</c></summary>
        Lightning = 3,
        /// <summary><c>eldritch</c> (Outside damage; also drains sanity)</summary>
        Eldritch = 4,
    }

    /// <summary>Ailments (CANON). Ids: <c>bleed</c>, <c>burn</c>, <c>chill</c>, <c>freeze</c>, <c>shock</c>, <c>dread</c>.</summary>
    public enum AilmentType
    {
        /// <summary><c>bleed</c> (physical DoT)</summary>
        Bleed,
        /// <summary><c>burn</c> (fire DoT)</summary>
        Burn,
        /// <summary><c>chill</c> (cold slow)</summary>
        Chill,
        /// <summary><c>freeze</c> (cold build-up)</summary>
        Freeze,
        /// <summary><c>shock</c> (increased damage taken)</summary>
        Shock,
        /// <summary><c>dread</c> (eldritch: slow, sanity drain)</summary>
        Dread,
    }

    /// <summary>Item rarities (CANON). Ids: <c>common</c>, <c>magic</c>, <c>rare</c>, <c>unique</c>.</summary>
    public enum ItemRarity
    {
        /// <summary>White.</summary>
        Common,
        /// <summary>Blue.</summary>
        Magic,
        /// <summary>Yellow.</summary>
        Rare,
        /// <summary>"Eldritch Unique".</summary>
        Unique,
    }

    /// <summary>Monster rarities. Ids: <c>normal</c>, <c>magic</c>, <c>rare</c>, <c>unique</c>, <c>boss</c>.</summary>
    public enum MonsterRarity
    {
        /// <summary><c>normal</c></summary>
        Normal,
        /// <summary><c>magic</c></summary>
        Magic,
        /// <summary><c>rare</c></summary>
        Rare,
        /// <summary><c>unique</c> (elites, mini-boss, named)</summary>
        Unique,
        /// <summary><c>boss</c> (Act boss)</summary>
        Boss,
    }

    /// <summary>Which side an entity fights for.</summary>
    public enum Team
    {
        /// <summary>The player and their minions.</summary>
        Player,
        /// <summary>Monsters (including hallucinations and Unseen).</summary>
        Monster,
        /// <summary>Townsfolk, props, destructibles.</summary>
        Neutral,
    }

    /// <summary>Sanity thresholds (CANON). Ordered from highest sanity to lowest.</summary>
    public enum SanityState
    {
        /// <summary><c>lucid</c> 100–75</summary>
        Lucid,
        /// <summary><c>unsettled</c> 74–50</summary>
        Unsettled,
        /// <summary><c>fractured</c> 49–25</summary>
        Fractured,
        /// <summary><c>mad</c> 24–1</summary>
        Mad,
        /// <summary><c>breakdown</c> 0</summary>
        Breakdown,
    }

    /// <summary>Equipment slots (CANON). Ids as in data, e.g. <c>main_hand</c>, <c>ring_l</c>.</summary>
    public enum EquipmentSlot
    {
        /// <summary><c>main_hand</c></summary>
        MainHand,
        /// <summary><c>off_hand</c></summary>
        OffHand,
        /// <summary><c>head</c></summary>
        Head,
        /// <summary><c>body</c></summary>
        Body,
        /// <summary><c>hands</c></summary>
        Hands,
        /// <summary><c>feet</c></summary>
        Feet,
        /// <summary><c>belt</c></summary>
        Belt,
        /// <summary><c>amulet</c></summary>
        Amulet,
        /// <summary><c>ring_l</c></summary>
        RingL,
        /// <summary><c>ring_r</c></summary>
        RingR,
        /// <summary><c>charm</c></summary>
        Charm,
    }

    /// <summary>
    /// Conversions between the enums above and their snake_case data ids. Every <c>ToId</c>/<c>Parse</c> pair
    /// round-trips; <c>Parse</c> throws <see cref="ArgumentException"/> naming the bad id.
    /// </summary>
    public static class GameIds
    {
        /// <summary>All damage types in id order.</summary>
        public static readonly IReadOnlyList<DamageType> DamageTypes = new[] { DamageType.Physical, DamageType.Fire, DamageType.Cold, DamageType.Lightning, DamageType.Eldritch };

        /// <summary>Conversion order (MECHANICS 2.2 step 2): damage only converts forward along this list.</summary>
        public static readonly IReadOnlyList<DamageType> ConversionOrder = new[] { DamageType.Physical, DamageType.Lightning, DamageType.Cold, DamageType.Fire, DamageType.Eldritch };

        private static readonly string[] DamageIds = { "physical", "fire", "cold", "lightning", "eldritch" };
        private static readonly string[] AilmentIds = { "bleed", "burn", "chill", "freeze", "shock", "dread" };
        private static readonly string[] ItemRarityIds = { "common", "magic", "rare", "unique" };
        private static readonly string[] MonsterRarityIds = { "normal", "magic", "rare", "unique", "boss" };
        private static readonly string[] SanityIds = { "lucid", "unsettled", "fractured", "mad", "breakdown" };
        private static readonly string[] SlotIds = { "main_hand", "off_hand", "head", "body", "hands", "feet", "belt", "amulet", "ring_l", "ring_r", "charm" };

        /// <summary>Data id of a damage type.</summary>
        public static string ToId(this DamageType t) => DamageIds[(int)t];
        /// <summary>Data id of an ailment.</summary>
        public static string ToId(this AilmentType t) => AilmentIds[(int)t];
        /// <summary>Data id of an item rarity.</summary>
        public static string ToId(this ItemRarity t) => ItemRarityIds[(int)t];
        /// <summary>Data id of a monster rarity.</summary>
        public static string ToId(this MonsterRarity t) => MonsterRarityIds[(int)t];
        /// <summary>Data id of a sanity state.</summary>
        public static string ToId(this SanityState t) => SanityIds[(int)t];
        /// <summary>Data id of an equipment slot.</summary>
        public static string ToId(this EquipmentSlot t) => SlotIds[(int)t];

        /// <summary>Parses a damage type id.</summary>
        public static DamageType ParseDamageType(string id) => (DamageType)IndexOf(DamageIds, id, "damage type");
        /// <summary>Parses an ailment id.</summary>
        public static AilmentType ParseAilment(string id) => (AilmentType)IndexOf(AilmentIds, id, "ailment");
        /// <summary>Parses an item rarity id.</summary>
        public static ItemRarity ParseItemRarity(string id) => (ItemRarity)IndexOf(ItemRarityIds, id, "item rarity");
        /// <summary>Parses a monster rarity id.</summary>
        public static MonsterRarity ParseMonsterRarity(string id) => (MonsterRarity)IndexOf(MonsterRarityIds, id, "monster rarity");
        /// <summary>Parses a sanity state id.</summary>
        public static SanityState ParseSanityState(string id) => (SanityState)IndexOf(SanityIds, id, "sanity state");
        /// <summary>Parses an equipment slot id.</summary>
        public static EquipmentSlot ParseEquipmentSlot(string id) => (EquipmentSlot)IndexOf(SlotIds, id, "equipment slot");

        private static int IndexOf(string[] ids, string id, string what)
        {
            int i = Array.IndexOf(ids, id);
            if (i < 0) throw new ArgumentException("Unknown " + what + " id '" + id + "'.");
            return i;
        }
    }
}
