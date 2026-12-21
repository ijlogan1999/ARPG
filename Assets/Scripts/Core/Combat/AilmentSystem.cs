using DrownedStar.Core.Entities;

namespace DrownedStar.Core.Combat
{
    /// <summary>
    /// Rolls, applies, stacks, ticks and expires ailments (MECHANICS section 3) and keeps each combatant's
    /// <c>target_*</c> conditions in sync. Publishes <c>OnAilmentApplied</c>.
    /// </summary>
    /// <remarks>Implemented by <see cref="AilmentSystem"/>.</remarks>
    public interface IAilmentSystem
    {
        /// <summary>Rolls every ailment a resolved hit can cause and applies the ones that land.</summary>
        void OnHitResolved(in DamageResult result);

        /// <summary>Advances timers and ticks DoTs. Call once per simulation step.</summary>
        void Tick(double deltaSeconds);

        /// <summary>True when the target currently has the ailment.</summary>
        bool Has(IDamageable target, AilmentType ailment);

        /// <summary>Removes every ailment from a target (respawn, tonic cures, Breakdown clears Dread).</summary>
        void Clear(IDamageable target, AilmentType? only = null);

        /// <summary>Number of active Dread stacks on a target (0–3).</summary>
        int DreadStacks(IDamageable target);

        /// <summary>
        /// Unresisted sanity drain per second from Dread on a target: Σ stacks × 1.0 × (1 + dread_effect_pct/100).
        /// The SanitySystem applies <c>sanity_resistance_pct</c>.
        /// </summary>
        double DreadSanityDrainPerSecond(IDamageable target);
    }
}
