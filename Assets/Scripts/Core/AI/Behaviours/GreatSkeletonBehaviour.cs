using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;

namespace DrownedStar.Core.AI
{
    /// <summary>
    /// The Unclassified, centrepiece of the museum: an exhibit until the player is within <c>wake_radius_m</c>, walks up to
    /// the way out behind it (<see cref="WayOut"/>, <c>way_out_radius_m</c>) or hits it. It then tears itself off its stand
    /// (<c>ai.alert_s</c>, nothing hurts it meanwhile); the fight counts from that moment, so its name and the shut gates come
    /// with it. The lunge carries it along its own length; half dead it is faster and lets bones rain (data phases).
    /// </summary>
    public sealed class GreatSkeletonBehaviour : EncounterBehaviour
    {
        private double _wake, _wayOut, _lungeSpeed, _reach;

        /// <summary>Where the player would leave without having met it (level placement), or null.</summary>
        public Position3? WayOut { get; set; }

        /// <summary>True from the first twitch until it is dead.</summary>
        public bool IsAwake => Encounter.Started && Agent.Monster.IsAlive && !Agent.IsDespawned;

        /// <inheritdoc/>
        protected override void Setup(AiAgent a)
        {
            _wake = a.Profile.Param("wake_radius_m");
            _wayOut = a.Profile.Param("way_out_radius_m");
            _lungeSpeed = a.Profile.Param("lunge_mps");
            _reach = a.Profile.Param("reach_m");
        }

        /// <inheritdoc/>
        public override double BodyHalfLength(AiAgent a) => System.Math.Max(0, (a.Profile.Enemy.SizeM ?? 0) / 2 - 1.2);

        /// <inheritdoc/>
        public override void OnEngaged(AiAgent a)
        {
            base.OnEngaged(a);
            if (!a.IsExhibit) return;
            a.AwakenSeconds = AiProfile.Or(a.Profile.Ai.AlertS, 0);
            a.SetState(AiState.Alert, "awaken");
            a.Monster.Invulnerable = true;
        }

        /// <inheritdoc/>
        public override void Tick(AiAgent a, double dt)
        {
            if (a.IsDisguised)
            {
                if (a.World.PlayerAlive && (Near(a, a.Position, _wake) || (WayOut != null && Near(a, WayOut.Value, _wayOut)))) a.Engage();
                return;
            }
            if (a.State != AiState.Alert) a.Monster.Invulnerable = false;
            else if (!a.AlertDone()) return;
            else a.Monster.Invulnerable = false;
            base.Tick(a, dt);
        }

        private static bool Near(AiAgent a, Position3 place, double radius) =>
            AiMath.Dist(place, a.World.PlayerPosition) <= radius && a.World.HasLineOfSight(place, a.World.PlayerPosition);

        /// <inheritdoc/>
        public override void OnStepResolved(AiAgent a, AiAttack attack, int step, in AttackShape area)
        {
            if (attack.Trigger != AttackTrigger.Charge) return;
            // The mark is as long as the body reaches at the end; the body itself moves less.
            Position3 end = a.Position;
            for (double d = 0.5; d <= area.Length - _reach + 1e-9; d += 0.5)
            {
                Position3 next = AiMath.Offset(a.Position, area.Direction, d);
                if (!a.World.IsPathClear(a.Position, next)) break;
                end = next;
            }
            a.SetActionMove(end, _lungeSpeed, Locomotion.Charge);
        }
    }
}
