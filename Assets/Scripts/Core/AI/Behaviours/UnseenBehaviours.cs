using System;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Sanity;

namespace DrownedStar.Core.AI
{
    /// <summary>
    /// Shared Unseen rules (MECHANICS 5.6, D27, ENEMIES.md 5.2): always aware, no leash, no pack alerts; manifests on
    /// spawn; fades with <see cref="UnseenFadeRule"/> (only after 5 s out of combat with sanity above its threshold).
    /// </summary>
    public abstract class UnseenBehaviour : AiBehaviour
    {
        /// <summary>Per-agent fade state (subclasses extend it).</summary>
        protected class UnseenMemory
        {
            /// <summary>Fade rule.</summary>
            public UnseenFadeRule Fade;
            /// <summary>Last time the agent attacked or was hit.</summary>
            public double LastCombat;
        }

        /// <summary>Creates the per-agent memory.</summary>
        protected virtual UnseenMemory NewMemory() => new UnseenMemory();

        /// <summary>Memory of this agent.</summary>
        protected UnseenMemory U(AiAgent a)
        {
            if (!(a.Memory is UnseenMemory m))
            {
                m = NewMemory();
                SanityState min = GameIds.ParseSanityState(a.Profile.Enemy.UnseenMinThreshold ?? a.Director.Db.Constants.Sanity.Unseen.DefaultMinThreshold);
                m.Fade = new UnseenFadeRule(a.Director.Db.Constants.Sanity.Unseen, min);
                m.LastCombat = a.Director.Time;
                a.Memory = m;
            }
            return m;
        }

        /// <inheritdoc/>
        public override void OnSpawn(AiAgent a)
        {
            U(a);
            a.SetState(AiState.Alert, "manifest");
            a.Engage();
            a.SetState(AiState.Alert, "manifest");
        }

        /// <inheritdoc/>
        public override void TickAlways(AiAgent a, double dt)
        {
            if (!a.Monster.IsAlive || a.IsDespawned) return;
            UnseenMemory m = U(a);
            if (a.IsAttacking || a.Monster.TimeSinceDamageTaken < 0.1) m.LastCombat = a.Director.Time;
            bool inCombat = a.World.PlayerAlive && a.Director.Time - m.LastCombat < 5.0 + 1e-9;
            UnseenPhase phase = m.Fade.Tick(dt, inCombat, a.World.PlayerSanityState);
            if (phase == UnseenPhase.Gone) a.Despawn("faded");
            else if (phase == UnseenPhase.Fading) { a.InterruptAttack(); a.SetState(AiState.Reposition, "fade"); }
        }

        /// <summary>True while the fade has begun (no actions).</summary>
        protected bool Fading(AiAgent a) => U(a).Fade.Phase != UnseenPhase.Active;

        /// <inheritdoc/>
        public override void Tick(AiAgent a, double dt)
        {
            if (Fading(a)) return;
            if (a.State == AiState.Alert && a.TimeInState < 1.0) return;
            if (!a.World.PlayerAlive) { a.SetState(AiState.Idle, "idle"); return; }
            Hunt(a, dt);
        }

        /// <summary>Engaged logic.</summary>
        protected abstract void Hunt(AiAgent a, double dt);
    }

    /// <summary>The Pale Usher: stalks at walking pace (never runs), steps behind the player at 6–20 m, hand on the shoulder, Hush.</summary>
    public sealed class StalkerBehaviour : UnseenBehaviour
    {
        private sealed class M : UnseenMemory
        {
            public double SteppedAt = -100;
        }

        /// <inheritdoc/>
        protected override UnseenMemory NewMemory() => new M();

        /// <inheritdoc/>
        public override double ScoreAttack(AiAgent a, AiAttack attack, double distance)
        {
            var m = (M)U(a);
            bool justStepped = a.Director.Time - m.SteppedAt < 2.0;
            if (attack.Trigger == AttackTrigger.Teleport) return justStepped ? 0 : 2;
            return justStepped && attack.TelegraphOf(0).Grab ? 4 : 1;
        }

        /// <inheritdoc/>
        protected override void Hunt(AiAgent a, double dt)
        {
            if (a.TryForcedAttack()) return;
            AiAttack atk = a.SelectAttack();
            if (atk != null) { a.StartAttack(atk, a.World.PlayerPosition); return; }
            a.SetState(AiState.Chase, "stalk");
            if (a.DistToPlayer > a.MeleeReach()) a.Move(a.World.PlayerPosition, a.Profile.WalkSpeed, Locomotion.Walk);
        }

        /// <inheritdoc/>
        public override void OnStepResolved(AiAgent a, AiAttack attack, int step, in AttackShape area)
        {
            if (attack.Trigger != AttackTrigger.Teleport) return;
            ((M)U(a)).SteppedAt = a.Director.Time;
            a.Teleport(area.Origin);
        }
    }

    /// <summary>
    /// Angle-Whelp: emerges from a sharp corner with Corner Lunge, hunts in straight lines with 90° turns, bites;
    /// after <c>attacks_before_recede</c> attacks it recedes into a corner and re-emerges from another within
    /// <c>reemerge_radius_m</c> after <c>reemerge_s</c>.
    /// </summary>
    public sealed class AngleHunterBehaviour : UnseenBehaviour
    {
        private sealed class M : UnseenMemory
        {
            public bool Hidden;
            public double HiddenLeft;
            public Position3 Corner;
            public bool Emerged;
        }

        /// <inheritdoc/>
        protected override UnseenMemory NewMemory() => new M();

        /// <inheritdoc/>
        public override void OnSpawn(AiAgent a)
        {
            base.OnSpawn(a);
            ((M)U(a)).Corner = a.Position;
        }

        /// <inheritdoc/>
        protected override void Hunt(AiAgent a, double dt)
        {
            var m = (M)U(a);
            if (m.Hidden)
            {
                m.HiddenLeft -= dt;
                if (m.HiddenLeft > 0) return;
                m.Hidden = false;
                if (a.World.TryFindCorner(a.World.PlayerPosition, AiProfile.Or(a.Profile.Ai.ReemergeRadiusM, 15), m.Corner, out Position3 c))
                {
                    m.Corner = c;
                    a.Teleport(c);
                }
                Emerge(a);
                return;
            }
            if (!m.Emerged) { Emerge(a); return; }
            if (a.TryForcedAttack()) return;
            AiAttack atk = a.SelectAttack();
            if (atk != null) { a.StartAttack(atk, a.World.PlayerPosition); return; }
            // Straight lines, instant 90° turns: move along the dominant axis only.
            Position3 p = a.Position, t = a.World.PlayerPosition;
            Position3 target = Math.Abs(t.X - p.X) >= Math.Abs(t.Z - p.Z) ? new Position3(t.X, p.Y, p.Z) : new Position3(p.X, p.Y, t.Z);
            a.SetState(AiState.Chase, "hunt");
            a.Move(target, a.Profile.ChaseSpeed, Locomotion.Run);
        }

        private static void Emerge(AiAgent a)
        {
            var m = (M)a.Memory;
            m.Emerged = true;
            a.Visible = true;
            a.AttacksDone = 0;
            a.SetState(AiState.Chase, "emerge");
            foreach (AiAttack atk in a.Profile.Attacks)
                if (atk.Trigger == AttackTrigger.Opener && a.IsAvailable(atk)) { a.StartAttack(atk, a.World.PlayerPosition); return; }
        }

        /// <inheritdoc/>
        public override void OnAttackFinished(AiAgent a, AiAttack attack, bool interrupted)
        {
            if (attack.Trigger != AttackTrigger.AfterAttacks || interrupted || !a.Monster.IsAlive) return;
            var m = (M)U(a);
            m.Hidden = true;
            m.HiddenLeft = AiProfile.Or(a.Profile.Ai.ReemergeS, 2);
            a.AttacksDone = 0;
            a.Visible = false;
            a.SetState(AiState.Hidden, "recede");
        }
    }

    /// <summary>The Colour That Walks: drifts straight at the player through walls; Prismatic Lance, Bloom, Drain the Light (heals per light).</summary>
    public sealed class DrifterBehaviour : UnseenBehaviour
    {
        /// <inheritdoc/>
        protected override void Hunt(AiAgent a, double dt)
        {
            if (a.TryForcedAttack()) return;
            AiAttack atk = a.SelectAttack();
            if (atk != null) { a.StartAttack(atk, a.World.PlayerPosition); return; }
            a.SetState(AiState.Chase, "drift");
            if (a.DistToPlayer > a.MeleeReach()) a.Move(a.World.PlayerPosition, a.Profile.ChaseSpeed, Locomotion.Drift);
        }

        /// <inheritdoc/>
        public override void OnStepResolved(AiAgent a, AiAttack attack, int step, in AttackShape area)
        {
            if (attack.Trigger != AttackTrigger.LightsNearby) return;
            double radius = attack.TriggerValues.Length > 0 ? attack.TriggerValues[0] : attack.Range;
            int lights = a.World.CountLights(a.Position, radius);
            if (lights <= 0) return;
            a.Emit(new AiEvent { Kind = AiEventKind.Lights, Id = "extinguished", Value = lights, Position = a.Position, Duration = radius });
            a.HealPct(AiProfile.Or(a.Profile.Ai.DrainHealPct, 0) * lights, "drain_the_light");
        }
    }
}
