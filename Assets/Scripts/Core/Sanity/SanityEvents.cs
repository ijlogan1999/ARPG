using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;

namespace DrownedStar.Core.Sanity
{
    /// <summary>Why every hallucination should be removed now.</summary>
    public enum HallucinationClearReason
    {
        /// <summary>The player reached Lucid (1 s fade).</summary>
        ReachedLucid,
        /// <summary>Breakdown started (cleared instantly).</summary>
        Breakdown,
        /// <summary>The player respawned.</summary>
        Respawn,
    }

    /// <summary>All hallucinations must despawn (MECHANICS 5.5, 5.7, 9). Published by the SanitySystem; the AI/World layer obeys.</summary>
    public readonly struct OnHallucinationsCleared : IGameEvent
    {
        /// <summary>Whose hallucinations.</summary>
        public readonly IEntity Entity;
        /// <summary>Why.</summary>
        public readonly HallucinationClearReason Reason;

        /// <summary>Creates the event.</summary>
        public OnHallucinationsCleared(IEntity entity, HallucinationClearReason reason) { Entity = entity; Reason = reason; }
    }

    /// <summary>The player lost or regained sanity (any source). For HUD flashes and audio stingers.</summary>
    public readonly struct OnSanityChanged : IGameEvent
    {
        /// <summary>Whose sanity.</summary>
        public readonly IEntity Entity;
        /// <summary>Signed change (negative = loss).</summary>
        public readonly double Delta;
        /// <summary>Value now.</summary>
        public readonly double Sanity;
        /// <summary>Reason id (e.g. <c>eldritch_damage</c>, <c>horror_sight</c>, <c>skill_cost</c>, <c>safe_haven</c>).</summary>
        public readonly string Reason;

        /// <summary>Creates the event.</summary>
        public OnSanityChanged(IEntity entity, double delta, double sanity, string reason) { Entity = entity; Delta = delta; Sanity = sanity; Reason = reason; }
    }
}
