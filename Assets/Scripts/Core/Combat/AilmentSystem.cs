using DrownedStar.Core.Entities;

namespace DrownedStar.Core.Combat
{
    /// <summary>
    /// Rolls, applies, stacks, ticks and expires ailments (MECHANICS section 3) and keeps each combatant's
    /// <c>target_*</c> conditions in sync. Publishes <c>OnAilmentApplied</c>.
    /// </summary>
    // TODO(swarm): Gameplay Programmer — implement AilmentSystem (thresholds, chance model, durations,
    // stacking rules, 4 Hz DoT ticks, freeze build-up/immunity, Dread sanity drain) with the MECHANICS 3.3 unit-test anchors.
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
    }
}
