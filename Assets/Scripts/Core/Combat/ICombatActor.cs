using DrownedStar.Core.Entities;

namespace DrownedStar.Core.Combat
{
    /// <summary>
    /// The extra facts the DamagePipeline and AilmentSystem read from a combatant beyond <see cref="ICombatant"/>.
    /// Implemented by <c>Actors.Character</c> and <c>Actors.Monster</c>; minions/totems may implement it too.
    /// Combatants that don't implement it get defaults (not staggered, threshold = max Life, level-based accuracy).
    /// </summary>
    public interface ICombatActor : ICombatant
    {
        /// <summary>True for the player character (evasion, sanity loss, player ailment rules).</summary>
        bool IsPlayer { get; }

        /// <summary>Currently staggered (takes 20 % more damage, MECHANICS 6.4).</summary>
        bool IsStaggered { get; }

        /// <summary>Ailment threshold (MECHANICS 3.1).</summary>
        double AilmentThreshold { get; }

        /// <summary>Accuracy used when this actor's attacks roll against player evasion.</summary>
        double Accuracy { get; }

        /// <summary>A hallucination (deals sanity damage only; gives nothing on death).</summary>
        bool IsHallucination { get; }

        /// <summary>An Unseen enemy (better rewards, +2 sanity on kill).</summary>
        bool IsUnseen { get; }

        /// <summary>enemies.json id, or null for players and non-monsters.</summary>
        string EnemyId { get; }

        /// <summary>
        /// Called by the pipeline after this actor dealt a hit or DoT tick (life on hit, leech, on-kill effects
        /// when <see cref="DamageResult.Killed"/>, tonic charges).
        /// </summary>
        void OnDealtDamage(in DamageResult result);
    }

    /// <summary>
    /// Condition ids describing an actor's own state, set on its <see cref="ICombatant.Conditions"/>. The
    /// <c>target_*</c> ids from <see cref="Stats.ConditionIds"/> are also set on the afflicted actor's own
    /// conditions ("as a target, I am chilled"); attackers read them through <see cref="CombatConditionSource"/>.
    /// </summary>
    public static class ActorConditionIds
    {
        /// <summary>Frozen: no actions, no dodge.</summary>
        public const string Frozen = "frozen";
        /// <summary>Stunned (player stagger): no actions, no dodge.</summary>
        public const string Stunned = "stunned";
        /// <summary>Staggered (monster): action interrupted, takes more damage.</summary>
        public const string Staggered = "staggered";
        /// <summary>In Breakdown: input locked.</summary>
        public const string InBreakdown = "in_breakdown";
        /// <summary>Shattered after a Breakdown.</summary>
        public const string Shattered = "shattered";
        /// <summary>Dodge i-frames active.</summary>
        public const string Dodging = "dodging";
    }
}
