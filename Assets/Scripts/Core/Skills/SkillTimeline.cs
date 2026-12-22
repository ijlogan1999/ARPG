using System;
using DrownedStar.Core.Data;

namespace DrownedStar.Core.Skills
{
    /// <summary>Timing rules inside one Rite use (constants.movement.skill_timeline, MECHANICS 6.1).</summary>
    public static class SkillTimeline
    {
        /// <summary>
        /// Seconds at the end of a use during which the user may walk: a share of the use time with a floor, never longer
        /// than the recovery, so the wind-up always roots. It does not change when the next use may start.
        /// </summary>
        public static double MoveWindow(ConstantsMovement cfg, double useTimeS) =>
            Math.Min(Math.Max(cfg.SkillTimeline.MoveWindowRatio * useTimeS, cfg.SkillTimeline.MoveWindowMinS), cfg.RecoveryCancelRatio * useTimeS);
    }
}
