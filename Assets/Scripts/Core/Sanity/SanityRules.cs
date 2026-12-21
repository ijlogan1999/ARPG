using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Sanity
{
    /// <summary>
    /// Pure sanity-threshold rules from <c>constants.json sanity.thresholds</c> (MECHANICS 5.1, 5.4): which state a
    /// sanity value is in, the conditions that state switches on, and the threshold bonus/penalty modifiers.
    /// Stateless; the SanitySystem owns the changing value.
    /// </summary>
    public sealed class SanityRules
    {
        /// <summary>Modifier source used for every threshold modifier (remove with this id).</summary>
        public const string ModifierSource = "sanity_threshold";

        private readonly ConstantsSanityThreshold[] _rows = new ConstantsSanityThreshold[5];

        /// <summary>Reads the thresholds from the database.</summary>
        public SanityRules(GameDatabase db)
        {
            foreach (ConstantsSanityThreshold t in db.Constants.Sanity.Thresholds)
                _rows[(int)GameIds.ParseSanityState(t.Id)] = t;
            for (int i = 0; i < _rows.Length; i++)
                if (_rows[i] == null) throw new DataLoadException(new[] { "constants.json sanity.thresholds: missing state " + ((SanityState)i).ToId() });
        }

        /// <summary>The data row for a state (insight level, bonuses, hallucination tuning, distortion level).</summary>
        public ConstantsSanityThreshold Row(SanityState state) => _rows[(int)state];

        /// <summary>
        /// State for a sanity value: chosen from <c>ceil(sanity)</c> using the CANON ranges, so 74.2 is Lucid and
        /// any value in (0, 1) is Mad (MECHANICS 5.1).
        /// </summary>
        public SanityState StateFor(double sanity)
        {
            double c = Math.Ceiling(sanity - 1e-9);
            for (int i = 0; i < _rows.Length; i++)
                if (c >= _rows[i].Min && c <= _rows[i].Max) return (SanityState)i;
            return c > _rows[0].Max ? SanityState.Lucid : SanityState.Breakdown;
        }

        /// <summary>Insight level 0–3 that Rites read (0 during Breakdown; the caller forces 0 while Shattered).</summary>
        public int InsightLevel(SanityState state) => (int)Math.Round(_rows[(int)state].InsightLevel);

        /// <summary>
        /// Switches the <c>sanity_is_*</c> and <c>sanity_at_or_below_*</c> conditions for <paramref name="state"/>.
        /// Call whenever the state changes.
        /// </summary>
        public static void ApplyConditions(ConditionState conditions, SanityState state)
        {
            for (int i = 0; i <= (int)SanityState.Breakdown; i++)
            {
                string id = ((SanityState)i).ToId();
                conditions.Set(ConditionIds.SanityIs(id), i == (int)state);
                conditions.Set(ConditionIds.SanityAtOrBelow(id), (int)state >= i);
            }
        }

        /// <summary>
        /// The threshold modifiers for every state, each gated by its <c>sanity_is_&lt;state&gt;</c> condition, so
        /// they can be added to the player's sheet once and switched by <see cref="ApplyConditions"/>.
        /// Bonuses (more damage, crit chance, crit multiplier) are scaled by
        /// <c>(1 + sanity_bonus_effect_pct/100)</c>; penalties (more damage taken) are never scaled (MECHANICS 5.4).
        /// Rebuild them when <c>sanity_bonus_effect_pct</c> changes.
        /// </summary>
        public List<StatModifier> CreateThresholdModifiers(double sanityBonusEffectPct = 0)
        {
            double scale = 1.0 + sanityBonusEffectPct / 100.0;
            var mods = new List<StatModifier>();
            for (int i = 0; i < _rows.Length; i++)
            {
                ConstantsSanityThreshold r = _rows[i];
                string cond = ConditionIds.SanityIs(r.Id);
                if (r.MoreDamagePct != 0) mods.Add(new StatModifier("damage_pct", ModifierKind.More, r.MoreDamagePct * scale, ModifierSource, condition: cond));
                if (r.CritChanceBase != 0) mods.Add(new StatModifier("crit_chance_base", ModifierKind.Flat, r.CritChanceBase * scale, ModifierSource, condition: cond));
                if (r.CritMultiplierPct != 0) mods.Add(new StatModifier("crit_multiplier_pct", ModifierKind.Flat, r.CritMultiplierPct * scale, ModifierSource, condition: cond));
                if (r.PlayerDamageTakenMorePct != 0) mods.Add(new StatModifier("damage_taken_pct", ModifierKind.More, r.PlayerDamageTakenMorePct, ModifierSource, condition: cond));
            }
            return mods;
        }
    }
}
