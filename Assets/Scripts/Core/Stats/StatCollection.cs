using System;
using System.Collections.Generic;

namespace DrownedStar.Core.Stats
{
    /// <summary>
    /// The stat sheet of one entity (player, monster, minion) or one Rite: base values plus modifiers,
    /// evaluated exactly per MECHANICS 1.1–1.2.
    /// </summary>
    /// <remarks>
    /// <para><b>Evaluation.</b> Scalable: <c>(base + Σflat) × (1 + Σincreased/100) × Π(1 + more/100)</c>.
    /// Additive: <c>base + Σflat</c> (more modifiers are not folded in; read them with
    /// <see cref="GetMoreMultiplier"/>). Then override (highest priority, ties → smaller value), clamp to the
    /// stat's min/max, and floor integer stats. Attribute bonuses and the elemental-resistance shorthands are
    /// injected from the <see cref="StatRegistry"/> rules.</para>
    /// <para><b>Caching.</b> Untagged <see cref="Get(string)"/> results are cached per stat and invalidated by
    /// dirty flags when a modifier or base value on the stat (or a stat it derives from) changes, or when the
    /// <see cref="IConditionSource"/> version changes. Tagged queries are computed on demand.</para>
    /// <para>Not thread-safe; owned by the main game thread.</para>
    /// </remarks>
    public sealed class StatCollection
    {
        private readonly StatRegistry _registry;
        private readonly Dictionary<string, double> _base = new Dictionary<string, double>(StringComparer.Ordinal);
        private readonly Dictionary<string, List<StatModifier>> _mods = new Dictionary<string, List<StatModifier>>(StringComparer.Ordinal);
        private readonly Dictionary<string, CacheEntry> _cache = new Dictionary<string, CacheEntry>(StringComparer.Ordinal);
        private static readonly List<StatModifier> NoMods = new List<StatModifier>();
        private IConditionSource _conditions;

        private struct CacheEntry
        {
            public double Value;
            public int ConditionVersion;
            public bool Valid;
        }

        /// <summary>Creates an empty sheet. Every stat starts at its registry default.</summary>
        public StatCollection(StatRegistry registry, IConditionSource conditions = null)
        {
            _registry = registry ?? throw new ArgumentNullException(nameof(registry));
            _conditions = conditions;
        }

        /// <summary>The registry this sheet validates against.</summary>
        public StatRegistry Registry => _registry;

        /// <summary>Condition source for conditional modifiers (may be null: conditional modifiers then never apply).</summary>
        public IConditionSource Conditions
        {
            get => _conditions;
            set { _conditions = value; InvalidateAll(); }
        }

        /// <summary>Incremented on every change to bases or modifiers (UI can poll it to refresh).</summary>
        public int Version { get; private set; }

        /// <summary>Raised after a stat's inputs change, with the stat id (dependents are not raised separately).</summary>
        public event Action<string> Changed;

        // ------------------------------------------------------------------ mutation

        /// <summary>Sets the base value (replaces the registry default), e.g. class base Life for the level.</summary>
        public void SetBase(string stat, double value)
        {
            _registry.Get(stat);
            _base[stat] = value;
            Touch(stat);
        }

        /// <summary>The base value (registry default unless <see cref="SetBase"/> was called).</summary>
        public double GetBase(string stat) => _base.TryGetValue(stat, out double v) ? v : _registry.Get(stat).Default;

        /// <summary>Adds a modifier.</summary>
        /// <exception cref="KeyNotFoundException">Unknown stat id.</exception>
        /// <exception cref="InvalidOperationException">An <c>increased</c> modifier on an additive/flag/override stat (MECHANICS 1.2).</exception>
        public void AddModifier(StatModifier mod)
        {
            if (mod == null) throw new ArgumentNullException(nameof(mod));
            StatDefinition def = _registry.Get(mod.Stat);
            if (mod.Kind == ModifierKind.Increased && def.Kind != StatKind.Scalable)
                throw new InvalidOperationException("Stat '" + def.Id + "' is " + def.Kind + "; 'increased' modifiers are only allowed on scalable stats (from source '" + mod.Source + "').");
            if (!_mods.TryGetValue(mod.Stat, out var list)) _mods[mod.Stat] = list = new List<StatModifier>();
            list.Add(mod);
            Touch(mod.Stat);
        }

        /// <summary>Adds several modifiers.</summary>
        public void AddModifiers(IEnumerable<StatModifier> mods)
        {
            foreach (StatModifier m in mods) AddModifier(m);
        }

        /// <summary>Removes one modifier instance. Returns false if it was not present.</summary>
        public bool RemoveModifier(StatModifier mod)
        {
            if (mod == null || !_mods.TryGetValue(mod.Stat, out var list)) return false;
            if (!list.Remove(mod)) return false;
            Touch(mod.Stat);
            return true;
        }

        /// <summary>Removes every modifier granted by <paramref name="source"/> (item unequipped, node refunded, buff expired). Returns the count removed.</summary>
        public int RemoveModifiersFromSource(string source)
        {
            int removed = 0;
            foreach (var kv in _mods)
            {
                int n = kv.Value.RemoveAll(m => m.Source == source);
                if (n > 0) { removed += n; Touch(kv.Key); }
            }
            return removed;
        }

        /// <summary>All modifiers currently on a stat.</summary>
        public IReadOnlyList<StatModifier> ModifiersOf(string stat) => _mods.TryGetValue(stat, out var l) ? l : NoMods;

        /// <summary>Every modifier on the sheet.</summary>
        public IEnumerable<StatModifier> AllModifiers()
        {
            foreach (var kv in _mods) foreach (var m in kv.Value) yield return m;
        }

        // ------------------------------------------------------------------ queries

        /// <summary>Final value for an untagged query (modifiers with tag requirements are skipped). Cached.</summary>
        public double Get(string stat)
        {
            int cv = _conditions?.Version ?? 0;
            if (_cache.TryGetValue(stat, out CacheEntry e) && e.Valid && e.ConditionVersion == cv) return e.Value;
            double v = Evaluate(stat, SkillTags.None, 0);
            _cache[stat] = new CacheEntry { Value = v, ConditionVersion = cv, Valid = true };
            return v;
        }

        /// <summary>Final value for a query carrying <paramref name="tags"/>: modifiers apply when their required tags ⊆ <paramref name="tags"/>.</summary>
        public double Get(string stat, SkillTags tags) => tags == SkillTags.None ? Get(stat) : Evaluate(stat, tags, 0);

        /// <summary>Final value as an int (integer stats are already floored).</summary>
        public int GetInt(string stat) => (int)Math.Floor(Get(stat) + 1e-9);

        /// <summary>True when a flag stat is on (value ≥ 1).</summary>
        public bool IsSet(string flagStat) => Get(flagStat) >= 1.0;

        /// <summary>
        /// Product of all applicable <c>more</c> modifiers on <paramref name="stat"/>: Π(1 + v/100). For additive
        /// stats in the damage/speed/damage-taken families this is how "more" bonuses are read (MECHANICS 1.2, 2.2 step 5).
        /// For scalable stats the multiplier is already part of <see cref="Get(string)"/>.
        /// </summary>
        public double GetMoreMultiplier(string stat, SkillTags tags = SkillTags.None)
        {
            _registry.Get(stat);
            double mult = 1.0;
            foreach (StatModifier m in ModifiersOf(stat))
                if (m.Kind == ModifierKind.More && Applies(m, tags)) mult *= 1.0 + m.Value / 100.0;
            return mult;
        }

        /// <summary>Sum of several additive stats for one query, e.g. all "increased damage" stats that apply to a hit.</summary>
        public double Sum(SkillTags tags, params string[] stats)
        {
            double total = 0;
            foreach (string s in stats) total += Get(s, tags);
            return total;
        }

        /// <summary>
        /// Effective resistance for a damage type: <c>min(res, max_res)</c> (MECHANICS 2.3 step 5, before penetration and the hard cap).
        /// </summary>
        public double GetEffectiveResistance(string damageTypeId)
        {
            double res = Get(damageTypeId + "_res_pct");
            double cap = Get("max_" + damageTypeId + "_res_pct");
            return Math.Min(res, cap);
        }

        // ------------------------------------------------------------------ evaluation

        private bool Applies(StatModifier m, SkillTags tags)
        {
            if (!tags.Satisfies(m.TagsRequired)) return false;
            if (m.Condition != null && (_conditions == null || !_conditions.IsActive(m.Condition))) return false;
            return true;
        }

        private double Evaluate(string stat, SkillTags tags, int depth)
        {
            if (depth > 8) throw new InvalidOperationException("Derived stat rules are cyclic around '" + stat + "'.");
            StatDefinition def = _registry.Get(stat);
            double baseValue = GetBase(stat);
            double flat = 0, increased = 0, more = 1.0;
            StatModifier winningOverride = null;
            double overrideCap = double.PositiveInfinity; // StatKind.Override: lowest value wins

            foreach (StatModifier m in ModifiersOf(stat))
            {
                if (!Applies(m, tags)) continue;
                switch (m.Kind)
                {
                    case ModifierKind.Flat: flat += m.Value; break;
                    case ModifierKind.Increased: increased += m.Value; break;
                    case ModifierKind.More: more *= 1.0 + m.Value / 100.0; break;
                    case ModifierKind.Override:
                        if (winningOverride == null || m.Priority > winningOverride.Priority ||
                            (m.Priority == winningOverride.Priority && m.Value < winningOverride.Value))
                            winningOverride = m;
                        break;
                }
                if (def.Kind == StatKind.Override && (m.Kind == ModifierKind.Flat || m.Kind == ModifierKind.Override))
                    overrideCap = Math.Min(overrideCap, m.Value);
            }

            foreach (DerivedStatRule r in _registry.RulesFor(stat))
            {
                // Attributes are read untagged (and cached); shorthands follow the query's tags.
                double src = r.PassTags && tags != SkillTags.None ? Evaluate(r.SourceStat, tags, depth + 1) : Get(r.SourceStat);
                double amount = src * r.PerPoint;
                switch (r.Kind)
                {
                    case ModifierKind.Flat: flat += amount; break;
                    case ModifierKind.Increased: increased += amount; break;
                    case ModifierKind.More: more *= 1.0 + amount / 100.0; break;
                    default: throw new InvalidOperationException("Derived rules cannot override (stat '" + stat + "').");
                }
            }

            double value;
            switch (def.Kind)
            {
                case StatKind.Scalable:
                    value = (baseValue + flat) * (1.0 + increased / 100.0) * more;
                    if (winningOverride != null) value = winningOverride.Value;
                    break;
                case StatKind.Override:
                    value = Math.Min(baseValue, overrideCap);
                    break;
                default: // Additive, Flag: "more" is exposed separately via GetMoreMultiplier
                    value = baseValue + flat;
                    if (winningOverride != null) value = winningOverride.Value;
                    break;
            }
            return def.Finalize(value);
        }

        // ------------------------------------------------------------------ invalidation

        private void Touch(string stat)
        {
            Version++;
            MarkDirty(stat, 0);
            Changed?.Invoke(stat);
        }

        private void MarkDirty(string stat, int depth)
        {
            if (_cache.TryGetValue(stat, out CacheEntry e) && e.Valid)
            {
                e.Valid = false;
                _cache[stat] = e;
            }
            if (depth > 8) return;
            foreach (string dep in _registry.DependentsOf(stat)) MarkDirty(dep, depth + 1);
        }

        /// <summary>Drops every cached value (rarely needed; changes are tracked automatically).</summary>
        public void InvalidateAll() => _cache.Clear();
    }
}
