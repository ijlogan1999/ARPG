using System;
using System.Collections.Generic;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;

namespace DrownedStar.Core.Skills
{
    /// <summary>
    /// What Rites need to know about the equipped main-hand weapon: damage range per type, base crit, item class,
    /// firearm chambers and reload time. Built from an item base (<see cref="FromBase"/>); the Items system can build
    /// one that includes local affixes. <see cref="Unarmed"/> is the 3–7 physical fist the Zealot falls back to (SKILLS 4).
    /// </summary>
    public sealed class WeaponProfile
    {
        private readonly HashSet<string> _tags;

        /// <summary>Creates a profile.</summary>
        public WeaponProfile(string itemClass, DamageByType min, DamageByType max, double critChancePct,
            double chambers, double reloadTimeS, IEnumerable<string> tags, string baseId = null)
        {
            ItemClass = itemClass ?? throw new ArgumentNullException(nameof(itemClass));
            Min = min;
            Max = max;
            CritChancePct = critChancePct;
            Chambers = chambers;
            ReloadTimeS = reloadTimeS;
            BaseId = baseId;
            _tags = new HashSet<string>(tags ?? Array.Empty<string>(), StringComparer.Ordinal);
        }

        /// <summary>Item base id, or null for unarmed / synthetic profiles.</summary>
        public string BaseId { get; }
        /// <summary>Item class id (<c>revolver</c>, <c>shotgun</c>, <c>tommy_gun</c>, <c>rifle</c>, <c>brass_knuckles</c>, ... or <c>unarmed</c>).</summary>
        public string ItemClass { get; }
        /// <summary>Minimum damage per type.</summary>
        public DamageByType Min { get; }
        /// <summary>Maximum damage per type.</summary>
        public DamageByType Max { get; }
        /// <summary>Base critical strike chance (%) used by attacks (MECHANICS 2.2 step 6).</summary>
        public double CritChancePct { get; }
        /// <summary>Base rounds per cylinder/magazine (0 for non-firearms).</summary>
        public double Chambers { get; }
        /// <summary>Base reload time in seconds (0 for non-firearms).</summary>
        public double ReloadTimeS { get; }
        /// <summary>True for firearms (item tag <c>firearm</c>).</summary>
        public bool IsFirearm => _tags.Contains("firearm");
        /// <summary>True for melee weapons and unarmed (item tag <c>melee</c>).</summary>
        public bool IsMelee => _tags.Contains("melee");
        /// <summary>True when the profile has the item tag.</summary>
        public bool HasTag(string tag) => _tags.Contains(tag);

        /// <summary>The Zealot's unarmed fallback: a 3–7 physical melee "weapon", 5 % base crit.</summary>
        public static WeaponProfile Unarmed { get; } = new WeaponProfile("unarmed",
            DamageByType.Of(DamageType.Physical, 3), DamageByType.Of(DamageType.Physical, 7), 5, 0, 0, new[] { "melee", "unarmed" });

        /// <summary>Builds a profile from an item base's <c>base_stats</c> (no affixes).</summary>
        public static WeaponProfile FromBase(ItemBaseDef def)
        {
            if (def == null) throw new ArgumentNullException(nameof(def));
            ItemBaseBaseStats s = def.BaseStats;
            if (s == null || !s.PhysicalMin.HasValue)
                throw new ArgumentException("item base '" + def.Id + "' has no weapon damage (base_stats.physical_min)");
            return new WeaponProfile(def.ItemClass,
                DamageByType.Of(DamageType.Physical, s.PhysicalMin ?? 0), DamageByType.Of(DamageType.Physical, s.PhysicalMax ?? 0),
                s.CritChancePct ?? 5, s.Chambers ?? 0, s.ReloadTimeS ?? 0, def.Tags, def.Id);
        }

        /// <summary>Whether this weapon satisfies a Rite's <c>use.requires_weapon</c> (null weapon = unarmed).</summary>
        public static bool Satisfies(WeaponProfile weapon, string requirement)
        {
            if (string.IsNullOrEmpty(requirement)) return true;
            switch (requirement)
            {
                case "firearm": return weapon != null && weapon.IsFirearm;
                case "melee_or_unarmed": return weapon == null || weapon.IsMelee;
                default: throw new ArgumentException("Unknown requires_weapon '" + requirement + "'.");
            }
        }
    }
}
