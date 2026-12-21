using System;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;

namespace DrownedStar.Core.Progression
{
    /// <summary>
    /// A character's level and XP. Adds XP, levels up (several levels at once if needed), stops accumulating at
    /// the cap, applies the death penalty (never de-levels) and publishes <see cref="OnLevelUp"/>.
    /// Restoring Life/Will and +10 sanity on level-up is the listener's job (MECHANICS 4, 5.3).
    /// </summary>
    public sealed class CharacterProgression
    {
        private readonly XpRules _rules;
        private readonly IEventBus _bus;

        /// <summary>The entity reported in events (may be null in headless use).</summary>
        public IEntity Owner { get; set; }

        /// <summary>Current level.</summary>
        public int Level { get; private set; } = 1;

        /// <summary>Total XP earned (cumulative, matches <c>xp_table.total_xp</c>).</summary>
        public long TotalXp { get; private set; }

        /// <summary>Level cap in force (defaults to the slice cap).</summary>
        public int Cap { get; }

        /// <summary>Creates a level-1 character.</summary>
        public CharacterProgression(XpRules rules, IEventBus bus = null, int? cap = null)
        {
            _rules = rules ?? throw new ArgumentNullException(nameof(rules));
            _bus = bus;
            Cap = Math.Min(cap ?? rules.SliceCap, rules.SystemCap);
        }

        /// <summary>XP earned inside the current level.</summary>
        public long XpIntoLevel => TotalXp - _rules.TotalXpForLevel(Level);

        /// <summary>XP the current level needs in total (0 at the cap).</summary>
        public long XpForThisLevel => Level >= Cap ? 0 : _rules.XpToNext(Level);

        /// <summary>Progress bar fraction 0..1 (1 at the cap).</summary>
        public double LevelProgress => Level >= Cap ? 1.0 : (double)XpIntoLevel / XpForThisLevel;

        /// <summary>Adds XP and levels up. Returns the number of levels gained. At the cap XP stops accumulating.</summary>
        public int AddXp(long amount)
        {
            if (amount < 0) throw new ArgumentOutOfRangeException(nameof(amount), "use ApplyDeathPenalty to remove XP");
            if (Level >= Cap) return 0;
            long capTotal = _rules.TotalXpForLevel(Cap);
            TotalXp = Math.Min(TotalXp + amount, capTotal);
            int newLevel = _rules.LevelForTotalXp(TotalXp, Cap);
            int gained = newLevel - Level;
            if (gained > 0)
            {
                int old = Level;
                Level = newLevel;
                _bus?.Publish(new OnLevelUp(Owner, old, newLevel, gained * _rules.PassivePointsPerLevel));
            }
            return gained;
        }

        /// <summary>
        /// Removes <c>pct</c> % of the current level's requirement, never below the level's start (no de-levelling).
        /// Returns the XP removed.
        /// </summary>
        public long ApplyDeathPenalty(double pct)
        {
            if (pct <= 0 || Level >= Cap) return 0;
            long loss = (long)Math.Floor(_rules.XpToNext(Level) * pct / 100.0);
            long floor = _rules.TotalXpForLevel(Level);
            long newTotal = Math.Max(floor, TotalXp - loss);
            long removed = TotalXp - newTotal;
            TotalXp = newTotal;
            return removed;
        }

        /// <summary>Restores from a save (validates and recomputes the level from total XP).</summary>
        public void Restore(long totalXp)
        {
            if (totalXp < 0) throw new ArgumentOutOfRangeException(nameof(totalXp));
            TotalXp = Math.Min(totalXp, _rules.TotalXpForLevel(Cap));
            Level = _rules.LevelForTotalXp(TotalXp, Cap);
        }
    }
}
