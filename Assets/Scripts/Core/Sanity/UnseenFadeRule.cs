using System;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;

namespace DrownedStar.Core.Sanity
{
    /// <summary>Lifecycle of one Unseen enemy (or Unseen spawner group).</summary>
    public enum UnseenPhase
    {
        /// <summary>Present and fighting.</summary>
        Active,
        /// <summary>Fading out (no longer targetable once the view says so).</summary>
        Fading,
        /// <summary>Faded: despawn it.</summary>
        Gone,
    }

    /// <summary>
    /// Fade rule for Unseen enemies (MECHANICS 5.6 as amended by D27): an Unseen fades only after
    /// <c>fade_out_delay</c> seconds (5) <b>out of combat with the player</b> while sanity is above its threshold,
    /// then fades over <c>fade_out_duration</c> (1 s) and is gone. Being in combat or back at/below the threshold
    /// resets the delay. Once fading has begun it completes. One instance per Unseen.
    /// </summary>
    public sealed class UnseenFadeRule
    {
        private readonly double _delay;
        private readonly double _duration;
        private readonly bool _requiresOutOfCombat;
        private double _calm;
        private double _fade;

        /// <summary>Creates the rule for an Unseen whose spawner threshold is <paramref name="minThreshold"/>.</summary>
        public UnseenFadeRule(ConstantsSanityUnseen cfg, SanityState minThreshold)
        {
            if (cfg == null) throw new ArgumentNullException(nameof(cfg));
            _delay = cfg.FadeOutDelay;
            _duration = cfg.FadeOutDuration;
            _requiresOutOfCombat = cfg.FadeRequiresOutOfCombat;
            MinThreshold = minThreshold;
        }

        /// <summary>The threshold the player's sanity must be at or below for this Unseen to stay.</summary>
        public SanityState MinThreshold { get; }

        /// <summary>Current phase.</summary>
        public UnseenPhase Phase { get; private set; }

        /// <summary>Fade progress 0..1 while <see cref="UnseenPhase.Fading"/> (1 when gone).</summary>
        public double FadeProgress => Phase == UnseenPhase.Gone ? 1 : _duration > 0 ? Math.Min(1, _fade / _duration) : 1;

        /// <summary>True when the player's state keeps this Unseen around (state at or below the threshold).</summary>
        public static bool SanityAllows(SanityState player, SanityState minThreshold) => (int)player >= (int)minThreshold;

        /// <summary>Advances the rule; returns the phase.</summary>
        public UnseenPhase Tick(double deltaSeconds, bool inCombatWithPlayer, SanityState playerState)
        {
            if (Phase == UnseenPhase.Gone) return Phase;
            if (Phase == UnseenPhase.Fading)
            {
                _fade += deltaSeconds;
                if (_fade >= _duration) Phase = UnseenPhase.Gone;
                return Phase;
            }
            bool keep = SanityAllows(playerState, MinThreshold) || (_requiresOutOfCombat && inCombatWithPlayer);
            if (keep) { _calm = 0; return Phase; }
            _calm += deltaSeconds;
            if (_calm >= _delay)
            {
                Phase = UnseenPhase.Fading;
                _fade = _calm - _delay;
                if (_fade >= _duration) Phase = UnseenPhase.Gone;
            }
            return Phase;
        }
    }
}
