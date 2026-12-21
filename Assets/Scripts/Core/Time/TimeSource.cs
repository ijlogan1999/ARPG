using System;

namespace DrownedStar.Core.Time
{
    /// <summary>
    /// Game time as seen by Core. Core never reads <c>DateTime.Now</c> or Unity's <c>Time</c>; the Unity layer
    /// supplies an implementation (scaled game time, pausable), tests use <see cref="ManualTimeSource"/>.
    /// </summary>
    public interface ITimeSource
    {
        /// <summary>Seconds of game time since the session started (stops while paused).</summary>
        double Time { get; }

        /// <summary>Seconds since the previous simulation step.</summary>
        double DeltaTime { get; }

        /// <summary>Real seconds since start, unaffected by pause or time scale (UI, play-time statistics).</summary>
        double UnscaledTime { get; }
    }

    /// <summary>A clock advanced by hand. Used by tests and by headless simulations (balance bots).</summary>
    public sealed class ManualTimeSource : ITimeSource
    {
        /// <inheritdoc/>
        public double Time { get; private set; }

        /// <inheritdoc/>
        public double DeltaTime { get; private set; }

        /// <inheritdoc/>
        public double UnscaledTime { get; private set; }

        /// <summary>Advances both clocks by <paramref name="seconds"/>.</summary>
        public void Advance(double seconds)
        {
            if (seconds < 0) throw new ArgumentOutOfRangeException(nameof(seconds), "time cannot run backwards");
            DeltaTime = seconds;
            Time += seconds;
            UnscaledTime += seconds;
        }
    }

    /// <summary>A countdown measured against an <see cref="ITimeSource"/> (cooldowns, "recently" windows).</summary>
    public struct GameTimer
    {
        private double _endsAt;

        /// <summary>Starts (or restarts) the timer for <paramref name="seconds"/>.</summary>
        public void Start(ITimeSource clock, double seconds) => _endsAt = clock.Time + seconds;

        /// <summary>True while time remains.</summary>
        public bool IsRunning(ITimeSource clock) => clock.Time < _endsAt;

        /// <summary>Seconds left (0 when done).</summary>
        public double Remaining(ITimeSource clock) => Math.Max(0.0, _endsAt - clock.Time);
    }
}
