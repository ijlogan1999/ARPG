using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Combat
{
    /// <summary>
    /// Condition source for a combatant's stat sheet: answers its own conditions from <see cref="Self"/> and
    /// <c>target_*</c> / <c>is_unseen_target</c> conditions from the current <see cref="Target"/> (set by the
    /// DamagePipeline while it builds a hit against that target). <see cref="Version"/> changes whenever any
    /// answer may have changed, so <see cref="StatCollection"/> caching stays correct.
    /// </summary>
    public sealed class CombatConditionSource : IConditionSource
    {
        private IConditionSource _target;
        private int _version;
        private int _seenSelf = -1;
        private int _seenTarget = -1;

        /// <summary>Creates a source over the actor's own condition set.</summary>
        public CombatConditionSource(ConditionState self)
        {
            Self = self ?? new ConditionState();
        }

        /// <summary>The actor's own conditions.</summary>
        public ConditionState Self { get; }

        /// <summary>Conditions of the current target (or null). Changing it bumps <see cref="Version"/>.</summary>
        public IConditionSource Target
        {
            get => _target;
            set
            {
                if (ReferenceEquals(_target, value)) return;
                _target = value;
                _version++;
                _seenTarget = value?.Version ?? -1;
            }
        }

        /// <inheritdoc/>
        public int Version
        {
            get
            {
                int sv = Self.Version, tv = _target?.Version ?? -1;
                if (sv != _seenSelf || tv != _seenTarget)
                {
                    _seenSelf = sv;
                    _seenTarget = tv;
                    _version++;
                }
                return _version;
            }
        }

        /// <inheritdoc/>
        public bool IsActive(string conditionId)
        {
            if (conditionId == null) return false;
            if (IsTargetCondition(conditionId)) return _target != null && _target.IsActive(conditionId);
            return Self.IsActive(conditionId);
        }

        /// <summary>True for ids answered by the target (<c>target_*</c>, <c>is_unseen_target</c>).</summary>
        public static bool IsTargetCondition(string id) =>
            id.StartsWith("target_", System.StringComparison.Ordinal) || id == ConditionIds.IsUnseenTarget;
    }
}
