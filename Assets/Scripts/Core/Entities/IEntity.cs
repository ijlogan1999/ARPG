using DrownedStar.Core.Combat;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Entities
{
    /// <summary>
    /// Anything that exists in the simulation with a stat sheet: the player, monsters, minions, totems.
    /// Implemented by plain C# classes in Core (e.g. a future <c>PlayerCharacter</c>, <c>Monster</c>); the Unity
    /// MonoBehaviour adapter holds one of these and never owns game rules itself.
    /// </summary>
    public interface IEntity
    {
        /// <summary>Unique runtime id (stable for the save when the entity is saved).</summary>
        string EntityId { get; }

        /// <summary>Side.</summary>
        Team Team { get; }

        /// <summary>Character or monster level.</summary>
        int Level { get; }

        /// <summary>The stat sheet.</summary>
        StatCollection Stats { get; }

        /// <summary>Life pool (max from <c>max_life</c>).</summary>
        Resource Life { get; }

        /// <summary>Will pool (mana). Monsters may return a zero pool.</summary>
        Resource Will { get; }

        /// <summary>Ward pool (energy-shield layer). Zero when the entity has none.</summary>
        Resource Ward { get; }

        /// <summary>Sanity pool, 0..100. Null for entities without sanity (monsters).</summary>
        Resource Sanity { get; }

        /// <summary>Where it is (written by the Unity adapter each frame).</summary>
        Position3 Position { get; }
    }

    /// <summary>
    /// An entity that can be hit. The DamagePipeline computes mitigation and calls <see cref="ApplyDamage"/>
    /// with the final numbers; the implementation updates its pools, raises death, and publishes events.
    /// </summary>
    public interface IDamageable : IEntity
    {
        /// <summary>False once dead.</summary>
        bool IsAlive { get; }

        /// <summary>True during dodge i-frames: hits are ignored entirely (MECHANICS 2.3 step 1). DoTs still tick.</summary>
        bool IsInvulnerable { get; }

        /// <summary>Monster rarity (players report <see cref="MonsterRarity.Normal"/>); drives ailment thresholds/durations.</summary>
        MonsterRarity Rarity { get; }

        /// <summary>
        /// Per-defender evasion entropy counter (MECHANICS 2.3 step 2), starts uniform 0–99 and is saved.
        /// Only players evade; monsters can ignore it.
        /// </summary>
        double EvasionEntropy { get; set; }

        /// <summary>Applies the pipeline's final result (Ward, Life, sanity loss). Must handle death.</summary>
        void ApplyDamage(in DamageResult result);
    }

    /// <summary>Something that deals damage: an entity, or a skill/trap/ground effect acting for one.</summary>
    public interface IDamageSource
    {
        /// <summary>The entity credited with the damage (kills, leech, on-hit). May be null for world hazards.</summary>
        IEntity Owner { get; }

        /// <summary>The stat sheet used for attacker-side math (usually <c>Owner.Stats</c>; a Rite may supply its own).</summary>
        StatCollection SourceStats { get; }

        /// <summary>Id of the Rite, attack or hazard (for logs, events and death recaps).</summary>
        string SourceId { get; }
    }

    /// <summary>An entity that both deals and takes damage (player, monsters, minions).</summary>
    public interface ICombatant : IDamageable, IDamageSource
    {
        /// <summary>Active ailments and statuses on this combatant (owned by the AilmentSystem).</summary>
        ConditionState Conditions { get; }
    }
}
