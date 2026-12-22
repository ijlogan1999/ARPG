using System;
using DrownedStar.Core.Data;

namespace DrownedStar.Core.Skills
{
    /// <summary>
    /// Timing inside one Rite use (MECHANICS 6.1): wind-up, strike, recovery, and the move window at the end of the
    /// recovery. The shares come from the class (classes.json <c>feel</c>), so each class has its own rhythm.
    /// </summary>
    public sealed class SkillTimeline
    {
        private readonly double _windup, _window, _windowMin;

        /// <summary>Creates the timeline of a class; without a feel the shares of constants.movement apply.</summary>
        public SkillTimeline(ConstantsMovement cfg, ClassFeel feel = null)
        {
            _windup = feel?.WindupRatio ?? 1 - cfg.RecoveryCancelRatio;
            _window = feel?.MoveWindowRatio ?? cfg.SkillTimeline.MoveWindowRatio;
            _windowMin = feel?.MoveWindowMinS ?? cfg.SkillTimeline.MoveWindowMinS;
        }

        /// <summary>Seconds from the start of a use to its strike.</summary>
        public double Windup(double useTimeS) => _windup * useTimeS;

        /// <summary>Seconds from the strike to the end of the use, when the next use may start.</summary>
        public double Recovery(double useTimeS) => (1 - _windup) * useTimeS;

        /// <summary>
        /// Seconds at the end of a use during which the user may walk: a share of the use time with a floor, never longer
        /// than the recovery, so the wind-up always roots. It does not change when the next use may start.
        /// </summary>
        public double MoveWindow(double useTimeS) => Math.Min(Math.Max(_window * useTimeS, _windowMin), Recovery(useTimeS));
    }
}
