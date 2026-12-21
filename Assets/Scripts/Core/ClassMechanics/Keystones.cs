using System;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.ClassMechanics
{
    /// <summary>What the dodge key does for this character.</summary>
    public enum DodgeKind
    {
        /// <summary>Normal roll (MECHANICS 6.2).</summary>
        Roll,
        /// <summary>Wrong Angles: instant blink toward the cursor.</summary>
        Blink,
        /// <summary>The Unbending Vow: Brace in place.</summary>
        Brace,
    }

    /// <summary>A resolved dodge action for the movement layer.</summary>
    public sealed class DodgeAction
    {
        /// <summary>Kind.</summary>
        public DodgeKind Kind;
        /// <summary>Travel distance (m); 0 for Brace.</summary>
        public double DistanceM;
        /// <summary>Action duration (s): roll time, 0 for an instant blink, brace hold time.</summary>
        public double DurationS;
        /// <summary>I-frame window start (s from the start; for Blink, from arrival).</summary>
        public double IFrameStartS;
        /// <summary>I-frame window end (s).</summary>
        public double IFrameEndS;
        /// <summary>Cooldown (s) after the action: base ÷ (1 + <c>dodge_cooldown_recovery_pct</c>/100).</summary>
        public double CooldownS;
        /// <summary>Sanity cost (Wrong Angles: 3 per blink); pay through the sanity system.</summary>
        public double SanityCost;
        /// <summary>Wrong Angles while Mad: spawn one hallucinated phantom at the departure point.</summary>
        public bool SpawnPhantomAtOrigin;
        /// <summary>Gaps (m) a blink can cross.</summary>
        public double MaxGapM;
    }

    /// <summary>
    /// Keystone rules that replace the dodge (CONSTELLATION 3): Wrong Angles (blink, 6 m, 0.25 s arrival i-frames,
    /// 3 Sanity, phantom while Mad) and The Unbending Vow (Brace 1.0 s: 50 % less damage taken, no stagger/knockback,
    /// +10 Fervour per hit taken). Numbers come from constants.json <c>movement.dodge.blink</c> / <c>.brace</c>.
    /// </summary>
    public static class DodgeResolver
    {
        /// <summary>Resolves the dodge for a character's stats and sanity state. Unbending Vow wins over Wrong Angles if both are taken.</summary>
        public static DodgeAction Resolve(StatCollection stats, SanityState state, ConstantsMovementDodge dodge)
        {
            if (stats == null) throw new ArgumentNullException(nameof(stats));
            if (dodge == null) throw new ArgumentNullException(nameof(dodge));
            double cd = dodge.Cooldown / Math.Max(0.05, 1 + stats.Get("dodge_cooldown_recovery_pct") / 100.0);
            if (stats.IsSet(dodge.Brace.KeystoneFlag))
                return new DodgeAction { Kind = DodgeKind.Brace, DurationS = dodge.Brace.DurationS, CooldownS = cd };
            ConstantsMovementDodgeBlink blink = dodge.Blink;
            if (stats.IsSet(blink.KeystoneFlag))
                return new DodgeAction
                {
                    Kind = DodgeKind.Blink, DistanceM = blink.DistanceM, DurationS = 0, IFrameStartS = 0, IFrameEndS = blink.ArrivalIframesS,
                    CooldownS = cd, SanityCost = blink.SanityCost, SpawnPhantomAtOrigin = state == SanityState.Mad, MaxGapM = blink.MaxGapM,
                };
            return new DodgeAction
            {
                Kind = DodgeKind.Roll, DistanceM = dodge.Distance * (1 + stats.Get("dodge_distance_pct") / 100.0),
                DurationS = dodge.Duration, IFrameStartS = dodge.IframeStart, IFrameEndS = dodge.IframeEnd, CooldownS = cd,
            };
        }
    }

    /// <summary>
    /// The Unbending Vow's Brace state: while active the owner takes less damage (<c>damage_taken_pct</c> more
    /// <c>damage_taken_more_pct</c>, −50) and is stagger-immune (<c>stagger_immune</c>), and each hit taken grants
    /// <c>fervour_per_hit_taken</c> (+10) Fervour to a linked <see cref="Fervour"/> (constants.json <c>movement.dodge.brace</c>).
    /// </summary>
    public sealed class BraceState
    {
        /// <summary>Modifier source while bracing.</summary>
        public const string ModifierSource = "keystone:unbending_vow:brace";

        private readonly StatCollection _stats;
        private readonly ConstantsMovementDodgeBrace _cfg;
        private double _remaining;

        /// <summary>Creates the state for an owner.</summary>
        /// <param name="ownerStats">The bracing character's stats.</param>
        /// <param name="brace">Brace numbers (<c>db.Constants.Movement.Dodge.Brace</c>).</param>
        /// <param name="fervour">Linked Fervour (Zealot), or null.</param>
        public BraceState(StatCollection ownerStats, ConstantsMovementDodgeBrace brace, Fervour fervour = null)
        {
            _stats = ownerStats ?? throw new ArgumentNullException(nameof(ownerStats));
            _cfg = brace ?? throw new ArgumentNullException(nameof(brace));
            Fervour = fervour;
        }

        /// <summary>Damage taken while bracing (more %).</summary>
        public double DamageTakenMorePct => _cfg.DamageTakenMorePct;

        /// <summary>Fervour per hit taken while bracing.</summary>
        public double FervourPerHitTaken => _cfg.FervourPerHitTaken;

        /// <summary>Linked Fervour (Zealot), or null.</summary>
        public Fervour Fervour { get; set; }

        /// <summary>True while bracing.</summary>
        public bool IsActive => _remaining > 0;

        /// <summary>Starts (or restarts) a Brace for the data duration (<c>duration_s</c>).</summary>
        public void Start() => Start(_cfg.DurationS);

        /// <summary>Starts (or restarts) a Brace for an explicit duration.</summary>
        public void Start(double durationS)
        {
            _remaining = durationS;
            _stats.RemoveModifiersFromSource(ModifierSource);
            _stats.AddModifier(new StatModifier("damage_taken_pct", ModifierKind.More, DamageTakenMorePct, ModifierSource));
            _stats.AddModifier(new StatModifier("stagger_immune", ModifierKind.Flat, 1, ModifierSource));
        }

        /// <summary>A hit was taken: +<c>fervour_per_hit_taken</c> Fervour while bracing. Returns the Fervour gained.</summary>
        public double OnHitTaken() => IsActive && Fervour != null ? Fervour.Add(FervourPerHitTaken) : 0;

        /// <summary>Advances the timer; removes the modifiers at the end.</summary>
        public void Tick(double dt)
        {
            if (_remaining <= 0) return;
            _remaining -= dt;
            if (_remaining <= 0) { _remaining = 0; _stats.RemoveModifiersFromSource(ModifierSource); }
        }
    }
}
