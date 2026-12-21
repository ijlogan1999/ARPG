using System;
using System.Collections.Generic;

namespace DrownedStar.Core.Stats
{
    /// <summary>
    /// Tags carried by skills, hits and stat queries: the damage tags from <c>constants.json damage_tags</c>
    /// plus the Rite tags from <c>rites.json tags</c>. A <see cref="StatModifier"/> with
    /// <see cref="StatModifier.TagsRequired"/> applies only to queries whose tags include all of them (MECHANICS 1.1, 2.1).
    /// </summary>
    [Flags]
    public enum SkillTags : uint
    {
        /// <summary>No tags.</summary>
        None = 0,
        /// <summary><c>attack</c></summary>
        Attack = 1u << 0,
        /// <summary><c>spell</c></summary>
        Spell = 1u << 1,
        /// <summary><c>melee</c></summary>
        Melee = 1u << 2,
        /// <summary><c>projectile</c></summary>
        Projectile = 1u << 3,
        /// <summary><c>area</c></summary>
        Area = 1u << 4,
        /// <summary><c>minion</c></summary>
        Minion = 1u << 5,
        /// <summary><c>dot</c> (damage over time)</summary>
        Dot = 1u << 6,
        /// <summary><c>heavy</c></summary>
        Heavy = 1u << 7,
        /// <summary><c>channel</c></summary>
        Channel = 1u << 8,
        /// <summary><c>trap</c></summary>
        Trap = 1u << 9,
        /// <summary><c>totem</c></summary>
        Totem = 1u << 10,
        /// <summary><c>buff</c></summary>
        Buff = 1u << 11,
        /// <summary><c>curse</c></summary>
        Curse = 1u << 12,
        /// <summary><c>defensive</c></summary>
        Defensive = 1u << 13,
        /// <summary><c>duration</c></summary>
        Duration = 1u << 14,
        /// <summary><c>insight</c></summary>
        Insight = 1u << 15,
        /// <summary><c>movement</c></summary>
        Movement = 1u << 16,
        /// <summary><c>physical</c></summary>
        Physical = 1u << 17,
        /// <summary><c>fire</c></summary>
        Fire = 1u << 18,
        /// <summary><c>cold</c></summary>
        Cold = 1u << 19,
        /// <summary><c>lightning</c></summary>
        Lightning = 1u << 20,
        /// <summary><c>eldritch</c></summary>
        Eldritch = 1u << 21,
        /// <summary><c>firearm</c>: hits of Rites that require a firearm (gun shots); used by "to Firearm Attacks" modifiers.</summary>
        Firearm = 1u << 22,
    }

    /// <summary>Conversions between <see cref="SkillTags"/> and data tag ids.</summary>
    public static class SkillTagIds
    {
        private static readonly Dictionary<string, SkillTags> ById = new Dictionary<string, SkillTags>(StringComparer.Ordinal)
        {
            { "attack", SkillTags.Attack }, { "spell", SkillTags.Spell }, { "melee", SkillTags.Melee },
            { "projectile", SkillTags.Projectile }, { "area", SkillTags.Area }, { "minion", SkillTags.Minion },
            { "dot", SkillTags.Dot }, { "heavy", SkillTags.Heavy }, { "channel", SkillTags.Channel },
            { "trap", SkillTags.Trap }, { "totem", SkillTags.Totem }, { "buff", SkillTags.Buff },
            { "curse", SkillTags.Curse }, { "defensive", SkillTags.Defensive }, { "duration", SkillTags.Duration },
            { "insight", SkillTags.Insight }, { "movement", SkillTags.Movement }, { "physical", SkillTags.Physical },
            { "fire", SkillTags.Fire }, { "cold", SkillTags.Cold }, { "lightning", SkillTags.Lightning },
            { "eldritch", SkillTags.Eldritch }, { "firearm", SkillTags.Firearm },
        };

        /// <summary>Parses one tag id; throws <see cref="ArgumentException"/> on an unknown id.</summary>
        public static SkillTags Parse(string id)
        {
            if (id != null && ById.TryGetValue(id, out SkillTags t)) return t;
            throw new ArgumentException("Unknown skill tag id '" + id + "'.");
        }

        /// <summary>True when <paramref name="id"/> is a known tag.</summary>
        public static bool TryParse(string id, out SkillTags tag) => ById.TryGetValue(id ?? string.Empty, out tag);

        /// <summary>Combines a list of tag ids (e.g. <c>RiteDef.Tags</c>).</summary>
        public static SkillTags ParseAll(IEnumerable<string> ids)
        {
            SkillTags all = SkillTags.None;
            if (ids == null) return all;
            foreach (string id in ids) all |= Parse(id);
            return all;
        }

        /// <summary>True when <paramref name="query"/> contains every tag in <paramref name="required"/>.</summary>
        public static bool Satisfies(this SkillTags query, SkillTags required) => (query & required) == required;
    }
}
