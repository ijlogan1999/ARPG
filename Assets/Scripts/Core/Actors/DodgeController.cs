using System;
using DrownedStar.Core.Data;

namespace DrownedStar.Core.Actors
{
    /// <summary>Dodge roll phases.</summary>
    public enum DodgePhase
    {
        /// <summary>Not rolling (may be on cooldown).</summary>
        Ready,
        /// <summary>Rolling.</summary>
        Rolling,
    }

    /// <summary>
    /// The dodge roll as pure logic (MECHANICS 6.2, D22): 0.45 s roll scaled by action speed (chill lengthens it,
    /// distance unchanged), i-frames 0.05–0.35 s scaled the same way, skill cancel from 0.35 s, and a 0.5 s
    /// cooldown that starts at roll end ÷ (1 + dodge_cooldown_recovery_pct/100). No stamina. The Unity layer moves
    /// the body along the ease-out curve using <see cref="Progress"/> and <see cref="Distance"/>.
    /// </summary>
    public sealed class DodgeController
    {
        private readonly ConstantsMovementDodge _cfg;
        private readonly double _baseDistance, _baseDuration;
        private double _elapsed, _duration, _scale = 1, _cooldownLeft, _cooldownRecoveryPct;

        /// <summary>Creates a controller from <c>constants.json movement.dodge</c>; <paramref name="feel"/> gives the class's own distance and duration.</summary>
        public DodgeController(ConstantsMovementDodge cfg, ClassFeel feel = null)
        {
            _cfg = cfg ?? throw new ArgumentNullException(nameof(cfg));
            _baseDistance = feel?.DodgeDistanceM ?? cfg.Distance;
            _baseDuration = feel?.DodgeDurationS ?? cfg.Duration;
        }

        /// <summary>Current phase.</summary>
        public DodgePhase Phase { get; private set; }

        /// <summary>True while rolling.</summary>
        public bool IsRolling => Phase == DodgePhase.Rolling;

        /// <summary>Seconds since the roll started.</summary>
        public double Elapsed => _elapsed;

        /// <summary>Total duration of the current roll (scaled by action speed).</summary>
        public double Duration => _duration;

        /// <summary>Roll progress 0..1.</summary>
        public double Progress => IsRolling && _duration > 0 ? Math.Min(1, _elapsed / _duration) : 0;

        /// <summary>Roll distance in metres for the current roll.</summary>
        public double Distance { get; private set; }

        /// <summary>True where a dodge moves but does not protect (deep water).</summary>
        public bool Unprotected { get; set; }

        /// <summary>True inside the i-frame window: hits are ignored (DoTs still tick).</summary>
        public bool InIFrames => !Unprotected && IsRolling && _elapsed >= _cfg.IframeStart * _scale - 1e-9 && _elapsed < _cfg.IframeEnd * _scale - 1e-9;

        /// <summary>True when a skill may cancel the roll (from 0.35 s, scaled).</summary>
        public bool CanCancelIntoSkill => IsRolling && _elapsed >= _cfg.CancelIntoSkillFrom * _scale - 1e-9;

        /// <summary>Seconds of cooldown left (counts only after the roll ends).</summary>
        public double CooldownRemaining => _cooldownLeft;

        /// <summary>True when a roll can start (not rolling, cooldown done).</summary>
        public bool IsReady => !IsRolling && _cooldownLeft <= 0;

        /// <summary>Raised when a roll starts.</summary>
        public event Action Started;

        /// <summary>Raised when a roll ends (normally or cancelled).</summary>
        public event Action Ended;

        /// <summary>
        /// Starts a roll if ready and not <paramref name="blocked"/> (frozen, stunned, staggered, Breakdown).
        /// </summary>
        /// <param name="actionSpeedPct">Current <c>action_speed_pct</c> (≤ 0; −30 when chilled at max).</param>
        /// <param name="dodgeDistancePct">Current <c>dodge_distance_pct</c>.</param>
        /// <param name="cooldownRecoveryPct">Current <c>dodge_cooldown_recovery_pct</c>.</param>
        /// <param name="blocked">The actor cannot dodge now.</param>
        public bool TryStart(double actionSpeedPct, double dodgeDistancePct, double cooldownRecoveryPct, bool blocked = false)
        {
            if (blocked || !IsReady) return false;
            double speed = Math.Max(0.05, 1 + actionSpeedPct / 100.0);
            _scale = 1.0 / speed;
            _duration = _baseDuration * _scale;
            _elapsed = 0;
            _cooldownRecoveryPct = cooldownRecoveryPct;
            Distance = _baseDistance * Math.Max(0, 1 + dodgeDistancePct / 100.0);
            Phase = DodgePhase.Rolling;
            Started?.Invoke();
            return true;
        }

        /// <summary>Ends the roll early (cancel into a skill); the cooldown starts now.</summary>
        public void Cancel()
        {
            if (IsRolling) Finish();
        }

        /// <summary>Clears everything (respawn).</summary>
        public void Reset()
        {
            Phase = DodgePhase.Ready;
            _elapsed = 0;
            _cooldownLeft = 0;
        }

        /// <summary>Advances the roll and the cooldown.</summary>
        public void Tick(double deltaSeconds)
        {
            if (deltaSeconds <= 0) return;
            if (IsRolling)
            {
                _elapsed += deltaSeconds;
                if (_elapsed >= _duration - 1e-9)
                {
                    double over = _elapsed - _duration;
                    Finish();
                    _cooldownLeft = Math.Max(0, _cooldownLeft - over);
                }
                return;
            }
            if (_cooldownLeft > 0) _cooldownLeft = Math.Max(0, _cooldownLeft - deltaSeconds);
        }

        private void Finish()
        {
            Phase = DodgePhase.Ready;
            _cooldownLeft = _cfg.Cooldown / Math.Max(0.01, 1 + _cooldownRecoveryPct / 100.0);
            Ended?.Invoke();
        }
    }
}
