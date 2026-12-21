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
    /// +10 Fervour per hit taken). Numbers not in data come from the keystone descriptions and are constants here.
    /// </summary>
    public static class DodgeResolver
    {
        /// <summary>Wrong Angles blink distance (m).</summary>
        public const double BlinkDistanceM = 6.0;
        /// <summary>Wrong Angles arrival i-frames (s).</summary>
        public const double BlinkIFramesS = 0.25;
        /// <summary>Wrong Angles sanity cost per blink.</summary>
        public const double BlinkSanityCost = 3.0;
        /// <summary>Wrong Angles: gaps up to this width (m) can be crossed.</summary>
        public const double BlinkMaxGapM = 1.0;
        /// <summary>Unbending Vow Brace duration (s).</summary>
        public const double BraceDurationS = 1.0;

        /// <summary>Resolves the dodge for a character's stats and sanity state. Unbending Vow wins over Wrong Angles if both are taken.</summary>
        public static DodgeAction Resolve(StatCollection stats, SanityState state, ConstantsMovementDodge dodge)
        {
            if (stats == null) throw new ArgumentNullException(nameof(stats));
            if (dodge == null) throw new ArgumentNullException(nameof(dodge));
            double cd = dodge.Cooldown / Math.Max(0.05, 1 + stats.Get("dodge_cooldown_recovery_pct") / 100.0);
            if (stats.IsSet("keystone_unbending_vow"))
                return new DodgeAction { Kind = DodgeKind.Brace, DurationS = BraceDurationS, CooldownS = cd };
            if (stats.IsSet("keystone_wrong_angles"))
                return new DodgeAction
                {
                    Kind = DodgeKind.Blink, DistanceM = BlinkDistanceM, DurationS = 0, IFrameStartS = 0, IFrameEndS = BlinkIFramesS,
                    CooldownS = cd, SanityCost = BlinkSanityCost, SpawnPhantomAtOrigin = state == SanityState.Mad, MaxGapM = BlinkMaxGapM,
                };
            return new DodgeAction
            {
                Kind = DodgeKind.Roll, DistanceM = dodge.Distance * (1 + stats.Get("dodge_distance_pct") / 100.0),
                DurationS = dodge.Duration, IFrameStartS = dodge.IframeStart, IFrameEndS = dodge.IframeEnd, CooldownS = cd,
            };
        }
    }

    /// <summary>
    /// The Unbending Vow's Brace state: while active the owner takes 50 % less damage (<c>damage_taken_pct</c> more
    /// −50) and is stagger-immune (<c>stagger_immune</c>), and each hit taken grants +10 Fervour to a linked
    /// <see cref="Fervour"/>.
    /// </summary>
    public sealed class BraceState
    {
        /// <summary>Modifier source while bracing.</summary>
        public const string ModifierSource = "keystone:unbending_vow:brace";
        /// <summary>Damage taken while bracing (more %).</summary>
        public const double DamageTakenMorePct = -50;
        /// <summary>Fervour per hit taken while bracing.</summary>
        public const double FervourPerHitTaken = 10;

        private readonly StatCollection _stats;
        private double _remaining;

        /// <summary>Creates the state for an owner.</summary>
        public BraceState(StatCollection ownerStats, Fervour fervour = null)
        {
            _stats = ownerStats ?? throw new ArgumentNullException(nameof(ownerStats));
            Fervour = fervour;
        }

        /// <summary>Linked Fervour (Zealot), or null.</summary>
        public Fervour Fervour { get; set; }

        /// <summary>True while bracing.</summary>
        public bool IsActive => _remaining > 0;

        /// <summary>Starts (or restarts) a Brace.</summary>
        public void Start(double durationS = DodgeResolver.BraceDurationS)
        {
            _remaining = durationS;
            _stats.RemoveModifiersFromSource(ModifierSource);
            _stats.AddModifier(new StatModifier("damage_taken_pct", ModifierKind.More, DamageTakenMorePct, ModifierSource));
            _stats.AddModifier(new StatModifier("stagger_immune", ModifierKind.Flat, 1, ModifierSource));
        }

        /// <summary>A hit was taken: +10 Fervour while bracing. Returns the Fervour gained.</summary>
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
