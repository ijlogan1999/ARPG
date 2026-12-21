using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;

namespace DrownedStar.Core.Stats
{
    /// <summary>How a stat's final value is computed (stats.json <c>stat_kinds</c>, MECHANICS 1.2).</summary>
    public enum StatKind
    {
        /// <summary>(base + Σflat) × (1 + Σincreased/100) × Π(1 + more/100).</summary>
        Scalable,
        /// <summary>base + Σflat. <c>more</c> modifiers are kept aside for the consumer (<see cref="StatCollection.GetMoreMultiplier"/>).</summary>
        Additive,
        /// <summary>Boolean rule flag: on when the value is ≥ 1.</summary>
        Flag,
        /// <summary>A cap: the lowest of the default and every flat/override value wins.</summary>
        Override,
    }

    /// <summary>Runtime definition of one stat (from stats.json).</summary>
    public sealed class StatDefinition
    {
        /// <summary>Stat id.</summary>
        public string Id { get; }
        /// <summary>How the value is computed.</summary>
        public StatKind Kind { get; }
        /// <summary>Base value when nothing sets one.</summary>
        public double Default { get; }
        /// <summary>Lower clamp on the final value (null = none).</summary>
        public double? Min { get; }
        /// <summary>Upper clamp on the final value (null = none).</summary>
        public double? Max { get; }
        /// <summary>Final value is floored to an integer.</summary>
        public bool Integer { get; }
        /// <summary>Scope id (<c>character</c>, <c>item_local</c>, <c>skill_local</c>, ...).</summary>
        public string Scope { get; }

        /// <summary>Creates a definition.</summary>
        public StatDefinition(string id, StatKind kind, double defaultValue = 0, double? min = null, double? max = null, bool integer = false, string scope = "character")
        {
            Id = id; Kind = kind; Default = defaultValue; Min = min; Max = max; Integer = integer; Scope = scope;
        }

        /// <summary>Clamps then (for integer stats) floors a value.</summary>
        public double Finalize(double value)
        {
            if (Min.HasValue && value < Min.Value) value = Min.Value;
            if (Max.HasValue && value > Max.Value) value = Max.Value;
            if (Integer) value = Math.Floor(value + 1e-9); // tolerate 91.99999999 from float math
            return value;
        }
    }

    /// <summary>
    /// A derived contribution: every point of <see cref="SourceStat"/> adds <see cref="PerPoint"/> of
    /// <see cref="Kind"/> to <see cref="TargetStat"/> (attribute bonuses, MECHANICS 1.3; elemental shorthands, 1.2 step 3).
    /// </summary>
    public sealed class DerivedStatRule
    {
        /// <summary>Stat read (e.g. <c>str</c>).</summary>
        public string SourceStat { get; }
        /// <summary>Stat modified (e.g. <c>max_life</c>).</summary>
        public string TargetStat { get; }
        /// <summary>Modifier kind injected.</summary>
        public ModifierKind Kind { get; }
        /// <summary>Amount per point of the source.</summary>
        public double PerPoint { get; }
        /// <summary>When true, the source is evaluated with the same query tags as the target (shorthands); attributes are untagged.</summary>
        public bool PassTags { get; }

        /// <summary>Creates a rule.</summary>
        public DerivedStatRule(string source, string target, ModifierKind kind, double perPoint, bool passTags = false)
        {
            SourceStat = source; TargetStat = target; Kind = kind; PerPoint = perPoint; PassTags = passTags;
        }
    }

    /// <summary>
    /// All stat definitions plus the derived-stat rules. Built once from the <see cref="GameDatabase"/>
    /// and shared by every <see cref="StatCollection"/>.
    /// </summary>
    public sealed class StatRegistry
    {
        /// <summary>MECHANICS 1.2 step 3: shorthand stats expanded into their members as flat modifiers.</summary>
        public static readonly IReadOnlyList<(string shorthand, string[] members)> Shorthands = new[]
        {
            ("elemental_res_pct", new[] { "fire_res_pct", "cold_res_pct", "lightning_res_pct" }),
            ("max_elemental_res_pct", new[] { "max_fire_res_pct", "max_cold_res_pct", "max_lightning_res_pct" }),
        };

        private readonly Dictionary<string, StatDefinition> _defs = new Dictionary<string, StatDefinition>(StringComparer.Ordinal);
        private readonly Dictionary<string, List<DerivedStatRule>> _rulesByTarget = new Dictionary<string, List<DerivedStatRule>>(StringComparer.Ordinal);
        private readonly Dictionary<string, List<string>> _dependents = new Dictionary<string, List<string>>(StringComparer.Ordinal);
        private static readonly List<DerivedStatRule> NoRules = new List<DerivedStatRule>();
        private static readonly List<string> NoDependents = new List<string>();

        /// <summary>Creates a registry from explicit definitions and rules (tests, tools).</summary>
        public StatRegistry(IEnumerable<StatDefinition> definitions, IEnumerable<DerivedStatRule> rules = null)
        {
            foreach (StatDefinition d in definitions)
            {
                if (_defs.ContainsKey(d.Id)) throw new ArgumentException("duplicate stat definition '" + d.Id + "'");
                _defs[d.Id] = d;
            }
            if (rules != null) foreach (DerivedStatRule r in rules) AddRule(r);
        }

        /// <summary>
        /// Builds the registry from stats.json, the attribute rules in constants.json <c>attributes.per_point</c>,
        /// and the shorthand expansions.
        /// </summary>
        public static StatRegistry FromDatabase(GameDatabase db)
        {
            var defs = new List<StatDefinition>();
            foreach (StatDef s in db.Stats)
                defs.Add(new StatDefinition(s.Id, ParseKind(s.Kind), s.Default, s.Min, s.Max, s.Integer, s.Scope));
            var rules = new List<DerivedStatRule>();
            var pp = db.Constants.Attributes.PerPoint;
            void AddAttr(string attr, List<StatMod> mods)
            {
                foreach (StatMod m in mods) rules.Add(new DerivedStatRule(attr, m.Stat, ModifierKinds.Parse(m.Kind), m.Value));
            }
            AddAttr("str", pp.Str);
            AddAttr("dex", pp.Dex);
            AddAttr("int", pp.Int);
            var reg = new StatRegistry(defs, rules);
            reg.AddShorthands();
            return reg;
        }

        /// <summary>Adds the MECHANICS shorthand rules for any shorthand whose stats are all registered.</summary>
        public void AddShorthands()
        {
            foreach (var (shorthand, members) in Shorthands)
            {
                if (!_defs.ContainsKey(shorthand)) continue;
                foreach (string m in members)
                    if (_defs.ContainsKey(m)) AddRule(new DerivedStatRule(shorthand, m, ModifierKind.Flat, 1.0, passTags: true));
            }
        }

        private void AddRule(DerivedStatRule r)
        {
            if (!_defs.ContainsKey(r.SourceStat)) throw new ArgumentException("derived rule source stat '" + r.SourceStat + "' is not registered");
            if (!_defs.ContainsKey(r.TargetStat)) throw new ArgumentException("derived rule target stat '" + r.TargetStat + "' is not registered");
            if (r.SourceStat == r.TargetStat || DependsOn(r.SourceStat, r.TargetStat, 0))
                throw new ArgumentException("derived rule " + r.SourceStat + " -> " + r.TargetStat + " would create a cycle");
            if (!_rulesByTarget.TryGetValue(r.TargetStat, out var list)) _rulesByTarget[r.TargetStat] = list = new List<DerivedStatRule>();
            list.Add(r);
            if (!_dependents.TryGetValue(r.SourceStat, out var deps)) _dependents[r.SourceStat] = deps = new List<string>();
            if (!deps.Contains(r.TargetStat)) deps.Add(r.TargetStat);
        }

        // True when 'stat' (transitively) derives from 'source'.
        private bool DependsOn(string stat, string source, int depth)
        {
            if (depth > 16) return true;
            foreach (DerivedStatRule r in RulesFor(stat))
                if (r.SourceStat == source || DependsOn(r.SourceStat, source, depth + 1)) return true;
            return false;
        }

        /// <summary>Parses a stats.json kind id.</summary>
        public static StatKind ParseKind(string id)
        {
            switch (id)
            {
                case "scalable": return StatKind.Scalable;
                case "additive": return StatKind.Additive;
                case "flag": return StatKind.Flag;
                case "override": return StatKind.Override;
                default: throw new ArgumentException("Unknown stat kind '" + id + "'.");
            }
        }

        /// <summary>Number of stats.</summary>
        public int Count => _defs.Count;

        /// <summary>The definition, or throws <see cref="KeyNotFoundException"/> naming the stat.</summary>
        public StatDefinition Get(string id)
        {
            if (id != null && _defs.TryGetValue(id, out var d)) return d;
            throw new KeyNotFoundException("Unknown stat id '" + (id ?? "<null>") + "' (not in stats.json).");
        }

        /// <summary>Looks up a definition without throwing.</summary>
        public bool TryGet(string id, out StatDefinition def) => _defs.TryGetValue(id ?? string.Empty, out def);

        /// <summary>True when the stat exists.</summary>
        public bool Contains(string id) => id != null && _defs.ContainsKey(id);

        /// <summary>Derived rules that feed <paramref name="targetStat"/>.</summary>
        public IReadOnlyList<DerivedStatRule> RulesFor(string targetStat) =>
            _rulesByTarget.TryGetValue(targetStat, out var l) ? l : NoRules;

        /// <summary>Stats whose value depends on <paramref name="sourceStat"/>.</summary>
        public IReadOnlyList<string> DependentsOf(string sourceStat) =>
            _dependents.TryGetValue(sourceStat, out var l) ? l : NoDependents;
    }
}
