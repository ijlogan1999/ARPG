using System;
using System.Collections.Generic;

namespace DrownedStar.Core.Skills
{
    /// <summary>
    /// The skill-local stat bag ("SkillStats", SKILLS 5.1/5.3) of one resolved Rite: Glyph mods and numeric Insight
    /// ops summed per key. Keys whose name starts with <c>more_</c> or ends with <c>_more_pct</c> are separate
    /// multipliers (each entry its own ×(1 + v/100)); <c>*_set</c> keys keep the last value; all others add.
    /// </summary>
    public sealed class SkillLocalStats
    {
        private readonly Dictionary<string, double> _sums = new Dictionary<string, double>(StringComparer.Ordinal);
        private readonly Dictionary<string, double> _products = new Dictionary<string, double>(StringComparer.Ordinal);
        private readonly Dictionary<string, double> _sets = new Dictionary<string, double>(StringComparer.Ordinal);

        /// <summary>True for keys that combine multiplicatively.</summary>
        public static bool IsMultiplier(string key) =>
            key.StartsWith("more_", StringComparison.Ordinal) || key.EndsWith("_more_pct", StringComparison.Ordinal);

        /// <summary>True for keys that set a value (last wins).</summary>
        public static bool IsSetter(string key) => key.EndsWith("_set", StringComparison.Ordinal) || key.EndsWith("_set_m", StringComparison.Ordinal);

        /// <summary>Adds one value under a key.</summary>
        public void Add(string key, double value)
        {
            if (IsMultiplier(key))
                _products[key] = Multiplier(key) * (1.0 + value / 100.0);
            else if (IsSetter(key))
                _sets[key] = value;
            else
                _sums[key] = Get(key) + value;
        }

        /// <summary>Sum of an additive key (0 when absent).</summary>
        public double Get(string key) => _sums.TryGetValue(key, out double v) ? v : 0.0;

        /// <summary>Product Π(1 + v/100) of a multiplier key (1 when absent).</summary>
        public double Multiplier(string key) => _products.TryGetValue(key, out double v) ? v : 1.0;

        /// <summary>Last value of a setter key, or null.</summary>
        public double? GetSet(string key) => _sets.TryGetValue(key, out double v) ? v : (double?)null;

        /// <summary>True when any value was recorded under the key.</summary>
        public bool Has(string key) => _sums.ContainsKey(key) || _products.ContainsKey(key) || _sets.ContainsKey(key);
    }
}
