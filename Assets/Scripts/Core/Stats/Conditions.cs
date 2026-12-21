using System;
using System.Collections.Generic;

namespace DrownedStar.Core.Stats
{
    /// <summary>
    /// Answers whether a named condition (MECHANICS 1.1) is currently true. <see cref="Version"/> must change
    /// whenever any answer may have changed; <see cref="StatCollection"/> uses it to invalidate its cache.
    /// </summary>
    public interface IConditionSource
    {
        /// <summary>True when the condition is active.</summary>
        bool IsActive(string conditionId);

        /// <summary>Incremented on every change.</summary>
        int Version { get; }
    }

    /// <summary>
    /// A simple set of active condition ids. Gameplay systems switch conditions on and off
    /// (e.g. SanitySystem sets <c>sanity_at_or_below_*</c>, the dodge code sets <c>recently_dodged</c>).
    /// </summary>
    public sealed class ConditionState : IConditionSource
    {
        private readonly HashSet<string> _active = new HashSet<string>(StringComparer.Ordinal);

        /// <inheritdoc/>
        public int Version { get; private set; }

        /// <inheritdoc/>
        public bool IsActive(string conditionId) => conditionId != null && _active.Contains(conditionId);

        /// <summary>Turns a condition on or off. Bumps <see cref="Version"/> only on an actual change.</summary>
        public void Set(string conditionId, bool active)
        {
            bool changed = active ? _active.Add(conditionId) : _active.Remove(conditionId);
            if (changed) Version++;
        }

        /// <summary>All active conditions.</summary>
        public IEnumerable<string> Active => _active;
    }

    /// <summary>Well-known condition ids from MECHANICS 1.1.</summary>
    public static class ConditionIds
    {
        /// <summary>Target is chilled.</summary>
        public const string TargetChilled = "target_chilled";
        /// <summary>Target is shocked.</summary>
        public const string TargetShocked = "target_shocked";
        /// <summary>Target is bleeding.</summary>
        public const string TargetBleeding = "target_bleeding";
        /// <summary>Target is burning.</summary>
        public const string TargetBurning = "target_burning";
        /// <summary>Target has Dread.</summary>
        public const string TargetDreaded = "target_dreaded";
        /// <summary>Target is staggered.</summary>
        public const string TargetStaggered = "target_staggered";
        /// <summary>At full Life.</summary>
        public const string FullLife = "full_life";
        /// <summary>At or below 35 % Life.</summary>
        public const string LowLife = "low_life";
        /// <summary>Dodged in the last 4 s.</summary>
        public const string RecentlyDodged = "recently_dodged";
        /// <summary>Killed in the last 4 s.</summary>
        public const string RecentlyKilled = "recently_killed";
        /// <summary>Inside a safe haven.</summary>
        public const string InSafeHaven = "in_safe_haven";
        /// <summary>Inside lamplight.</summary>
        public const string InLamplight = "in_lamplight";
        /// <summary>The target is an Unseen enemy.</summary>
        public const string IsUnseenTarget = "is_unseen_target";

        /// <summary><c>sanity_at_or_below_&lt;state&gt;</c>: true at that sanity state or any lower one.</summary>
        public static string SanityAtOrBelow(string sanityStateId) => "sanity_at_or_below_" + sanityStateId;

        /// <summary><c>sanity_is_&lt;state&gt;</c>: true only at exactly that sanity state (threshold bonuses use this).</summary>
        public static string SanityIs(string sanityStateId) => "sanity_is_" + sanityStateId;
    }
}
