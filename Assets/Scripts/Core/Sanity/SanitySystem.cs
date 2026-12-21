using DrownedStar.Core.Entities;

namespace DrownedStar.Core.Sanity
{
    /// <summary>
    /// Owns the player's sanity value over time (MECHANICS section 5): drains (Eldritch damage, horror sight
    /// with its rate cap, forbidden reading, skill costs, Dread, hallucination hits, Hue zones, darkness),
    /// restores (havens, lamplight cap 75, tonics, kills, level up, respawn), threshold changes, Breakdown,
    /// Shattered and Numb. Publishes <c>OnSanityThresholdChanged</c>, <c>OnBreakdownStarted</c>, <c>OnBreakdownEnded</c>.
    /// </summary>
    // TODO(swarm): Gameplay Programmer — implement SanitySystem on top of SanityRules (state lookup, conditions,
    // threshold modifiers) and the player's IEntity.Sanity Resource. Use ITimeSource for timers.
    public interface ISanitySystem
    {
        /// <summary>Current state.</summary>
        SanityState State { get; }

        /// <summary>0–3; 0 during Breakdown and Shattered.</summary>
        int InsightLevel { get; }

        /// <summary>True during the 3 s Breakdown.</summary>
        bool InBreakdown { get; }

        /// <summary>Involuntary loss (reduced by <c>sanity_resistance_pct</c>, max 75). Returns the amount lost.</summary>
        double Lose(double amount, string reason);

        /// <summary>Skill cost (not reduced by resistance; can trigger Breakdown).</summary>
        void PayCost(double amount);

        /// <summary>Restoration (× <c>sanity_restore_pct</c>, halved while Shattered), optionally capped (lamplight 75).</summary>
        double Restore(double amount, double cap = 100);

        /// <summary>Advances timers (Breakdown, Shattered, Numb, per-second drains/restores).</summary>
        void Tick(double deltaSeconds);
    }
}
