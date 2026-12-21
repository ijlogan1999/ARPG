using System;

namespace DrownedStar.Core.Stats
{
    /// <summary>How a modifier combines with others on the same stat (MECHANICS 1.1).</summary>
    public enum ModifierKind
    {
        /// <summary>Added to the base value.</summary>
        Flat,
        /// <summary>Additive percentage: all summed, applied once as ×(1 + Σ/100). Scalable stats only.</summary>
        Increased,
        /// <summary>Multiplicative percentage: each applied separately as ×(1 + v/100). Negative = less.</summary>
        More,
        /// <summary>Sets the final value; highest <see cref="StatModifier.Priority"/> wins, ties go to the smaller value.</summary>
        Override,
    }

    /// <summary>Parsing helpers for modifier kind ids used in data (<c>flat</c>, <c>increased</c>, <c>more</c>, <c>override</c>).</summary>
    public static class ModifierKinds
    {
        /// <summary>Parses a data id; throws <see cref="ArgumentException"/> on unknown values.</summary>
        public static ModifierKind Parse(string id)
        {
            switch (id)
            {
                case "flat": return ModifierKind.Flat;
                case "increased": return ModifierKind.Increased;
                case "more": return ModifierKind.More;
                case "override": return ModifierKind.Override;
                default: throw new ArgumentException("Unknown modifier kind '" + id + "'.");
            }
        }

        /// <summary>The data id for a kind.</summary>
        public static string ToId(this ModifierKind kind)
        {
            switch (kind)
            {
                case ModifierKind.Flat: return "flat";
                case ModifierKind.Increased: return "increased";
                case ModifierKind.More: return "more";
                default: return "override";
            }
        }
    }

    /// <summary>
    /// One change to one stat. Immutable. Modifiers are added to a <see cref="StatCollection"/> and removed
    /// again by <see cref="Source"/> (e.g. the item instance id, <c>node_x</c>, <c>status_y</c>), so every
    /// system that grants modifiers must give them a source it can later remove.
    /// </summary>
    public sealed class StatModifier
    {
        /// <summary>Stat id (stats.json).</summary>
        public string Stat { get; }

        /// <summary>How the value combines.</summary>
        public ModifierKind Kind { get; }

        /// <summary>Value. Percentages are whole numbers (20 = 20 %).</summary>
        public double Value { get; }

        /// <summary>Who granted it; used for bulk removal. Never null.</summary>
        public string Source { get; }

        /// <summary>Override priority (higher wins). Ignored for other kinds.</summary>
        public int Priority { get; }

        /// <summary>Applies only to queries carrying all of these tags. <see cref="SkillTags.None"/> = always.</summary>
        public SkillTags TagsRequired { get; }

        /// <summary>
        /// Named condition (MECHANICS 1.1, e.g. <c>sanity_at_or_below_fractured</c>, <c>target_shocked</c>,
        /// <c>recently_dodged</c>) that must be active in the collection's <see cref="IConditionSource"/>. Null = always.
        /// </summary>
        public string Condition { get; }

        /// <summary>Creates a modifier.</summary>
        public StatModifier(string stat, ModifierKind kind, double value, string source,
            SkillTags tagsRequired = SkillTags.None, string condition = null, int priority = 0)
        {
            if (string.IsNullOrEmpty(stat)) throw new ArgumentException("stat id is required", nameof(stat));
            if (double.IsNaN(value) || double.IsInfinity(value)) throw new ArgumentException("modifier value must be finite", nameof(value));
            Stat = stat;
            Kind = kind;
            Value = value;
            Source = source ?? string.Empty;
            TagsRequired = tagsRequired;
            Condition = string.IsNullOrEmpty(condition) ? null : condition;
            Priority = priority;
        }

        /// <summary>Builds a modifier from a data <c>mod</c> entry.</summary>
        public static StatModifier FromData(Data.StatMod mod, string source, double extraLevels = 0)
        {
            double v = mod.Value + (mod.PerLevel ?? 0) * extraLevels;
            return new StatModifier(mod.Stat, ModifierKinds.Parse(mod.Kind), v, source);
        }

        /// <inheritdoc/>
        public override string ToString()
        {
            string s = Stat + " " + Kind.ToId() + " " + Value + " [" + Source + "]";
            if (TagsRequired != SkillTags.None) s += " tags=" + TagsRequired;
            if (Condition != null) s += " if " + Condition;
            return s;
        }
    }
}
