using System;
using DrownedStar.Core.Data;

namespace DrownedStar.Core.Actors
{
    /// <summary>
    /// Death and respawn rules (MECHANICS 9, D23): 2 s death screen, respawn at the last checkpoint with full
    /// pools, sanity 75, full tonics, cleared ailments/buffs/hallucinations; XP loss per act (Act I 0 %), never
    /// de-levelling; no item loss.
    /// </summary>
    public static class DeathRules
    {
        /// <summary>XP loss percentage for an act (1-based). Acts past the table use its last entry.</summary>
        public static double XpLossPct(GameDatabase db, int act)
        {
            var table = db.Constants.Death.XpLossPctByAct;
            if (table == null || table.Count == 0) return 0;
            int i = Math.Max(1, act) - 1;
            return table[Math.Min(i, table.Count - 1)];
        }

        /// <summary>
        /// XP to remove on death: <c>xp_loss_pct</c> of the XP needed for the next level, but never more than the XP
        /// earned inside the current level (no de-levelling).
        /// </summary>
        /// <param name="db">Data.</param>
        /// <param name="act">Act number (1 = Act I: always 0, D23).</param>
        /// <param name="xpIntoLevel">XP earned since the current level started.</param>
        /// <param name="xpToNextLevel">XP the current level needs in total.</param>
        public static long XpLoss(GameDatabase db, int act, long xpIntoLevel, long xpToNextLevel)
        {
            double pct = XpLossPct(db, act);
            if (pct <= 0 || xpIntoLevel <= 0) return 0;
            long loss = (long)Math.Floor(xpToNextLevel * pct / 100.0);
            return Math.Min(loss, xpIntoLevel);
        }

        /// <summary>Seconds of death screen before "Rise" is offered.</summary>
        public static double DeathScreenDelay(GameDatabase db) => db.Constants.Death.DeathScreenDelay;

        /// <summary>Sanity after respawn (75).</summary>
        public static double RespawnSanity(GameDatabase db) => db.Constants.Death.RespawnSanity;
    }
}
