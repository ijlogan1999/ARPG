using System;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;

namespace DrownedStar.Core.Progression
{
    /// <summary>
    /// XP rules from <c>progression.json</c> (MECHANICS 11.1): the level table, monster kill XP with the
    /// level-difference penalty, quest XP and the death penalty. Table numbers are authoritative; the formula
    /// strings in the data are documentation only.
    /// </summary>
    public sealed class XpRules
    {
        private readonly ProgressionFile _p;
        private readonly GameDatabase _db;

        /// <summary>Creates the rules over loaded data.</summary>
        public XpRules(GameDatabase db)
        {
            _db = db ?? throw new ArgumentNullException(nameof(db));
            _p = db.Progression;
        }

        /// <summary>Level cap of this slice (15).</summary>
        public int SliceCap => _p.LevelCapSlice;

        /// <summary>Level cap the system supports (100).</summary>
        public int SystemCap => _p.LevelCapSystem;

        /// <summary>XP needed to go from <paramref name="level"/> to the next (0 at 100).</summary>
        public long XpToNext(int level) => Row(level).XpToNext;

        /// <summary>Cumulative XP at the start of <paramref name="level"/> (level 1 = 0).</summary>
        public long TotalXpForLevel(int level) => Row(level).TotalXp;

        /// <summary>Highest level whose start total ≤ <paramref name="totalXp"/>, limited to <paramref name="cap"/>.</summary>
        public int LevelForTotalXp(long totalXp, int cap)
        {
            int level = 1;
            for (int l = 2; l <= cap && l <= _p.XpTable.Count; l++)
            {
                if (totalXp >= _p.XpTable[l - 1].TotalXp) level = l; else break;
            }
            return level;
        }

        private XpTableRow Row(int level)
        {
            if (level < 1 || level > _p.XpTable.Count)
                throw new ArgumentOutOfRangeException(nameof(level), level, "Level must be 1.." + _p.XpTable.Count + ".");
            return _p.XpTable[level - 1];
        }

        /// <summary>
        /// Level-difference XP multiplier: <c>safe = 3 + floor(P/16); d = max(|P−M| − safe, 0);
        /// mult = max(0.01, ((P+5)/(P+5+d^2.5))^1.5)</c> with the coefficients from <c>level_penalty</c>.
        /// </summary>
        public double LevelPenalty(int playerLevel, int monsterLevel)
        {
            ProgressionLevelPenalty lp = _p.LevelPenalty;
            double safe = lp.SafeBase + Math.Floor(playerLevel / lp.SafePerLevels);
            double d = Math.Max(Math.Abs(playerLevel - monsterLevel) - safe, 0.0);
            double inner = (playerLevel + 5.0) / (playerLevel + 5.0 + Math.Pow(d, lp.ExponentInner));
            return Math.Max(lp.MinMult, Math.Pow(inner, lp.ExponentOuter));
        }

        /// <summary>Share of a kill's XP that a zone gives; bosses always give all of it.</summary>
        public static double ZoneShare(ZoneDef zone, MonsterRarity rarity) => rarity == MonsterRarity.Unique ? 1 : zone.KillXpPct / 100.0;

        /// <summary>
        /// XP for one kill: <c>monster_xp(M) × rarity.xp_mult × enemy.xp_mult × penalty(P, M) × (1 + xp_gain_pct/100)
        /// × 1.25 if Unseen</c>, rounded, minimum 1. Hallucinations give 0 — do not call this for them.
        /// </summary>
        public long KillXp(int playerLevel, int monsterLevel, MonsterRarity rarity, double enemyXpMult = 1.0, double xpGainPct = 0, bool unseen = false)
        {
            MonsterScalingRow row = _db.GetMonsterScaling(monsterLevel);
            MonsterRarityDef r = _db.MonsterRarities.Get(rarity.ToId());
            double xp = row.Xp * r.XpMult * enemyXpMult * LevelPenalty(playerLevel, monsterLevel) * (1.0 + xpGainPct / 100.0);
            if (unseen) xp *= 1.0 + _p.UnseenXpMorePct / 100.0;
            return Math.Max(1L, (long)Math.Round(xp, MidpointRounding.AwayFromZero));
        }

        /// <summary>Quest reward XP: a percentage of the current level's <c>xp_to_next</c> (D72: main 15 %, side 10 %).</summary>
        public long QuestXp(int playerLevel, bool mainQuest)
        {
            double pct = mainQuest ? _p.QuestXpPctOfLevel.Main : _p.QuestXpPctOfLevel.Side;
            return (long)Math.Round(XpToNext(playerLevel) * pct / 100.0, MidpointRounding.AwayFromZero);
        }

        /// <summary>Death XP loss % for an act (1-based; Act I = 0 %, D23). Acts past the table use the last entry.</summary>
        public double DeathXpLossPct(int act)
        {
            var t = _p.DeathXpLossPctByAct;
            if (t.Count == 0) return 0;
            int i = Math.Max(1, act) - 1;
            return t[Math.Min(i, t.Count - 1)];
        }

        /// <summary>Passive points granted per level after level 1.</summary>
        public int PassivePointsPerLevel => (int)Math.Round(_p.PassivePoints.PerLevelAfter1);
    }
}
