using System;
using System.Collections.Generic;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.AI
{
    /// <summary>
    /// Shared flow for regular enemies (ENEMIES.md 4): dormant/hidden starts wake on <c>wake_radius_m</c> (rising for
    /// <c>wake_s</c>), idle agents wander and aggro on sight, Alert lasts <c>alert_s</c>, then the archetype's
    /// <see cref="Engaged"/> logic runs.
    /// </summary>
    public abstract class RegularBehaviour : AiBehaviour
    {
        /// <inheritdoc/>
        public override void Tick(AiAgent a, double dt)
        {
            if (a.State == AiState.Dormant || a.State == AiState.Hidden)
            {
                TickDormant(a, dt);
                return;
            }
            if (!a.Engaged)
            {
                TickIdle(a, dt);
                return;
            }
            if (!a.World.PlayerAlive)
            {
                a.Disengage();
                a.SetState(AiState.Idle, "idle");
                return;
            }
            if (!a.AlertDone()) return;
            Engaged(a, dt);
        }

        /// <summary>Not yet aggroed and awake.</summary>
        protected virtual void TickIdle(AiAgent a, double dt) => a.IdleOrPatrol(dt);

        /// <summary>
        /// Dormant/hidden: wakes when the player comes within <c>wake_radius_m</c> (and is seen), rises for
        /// <c>wake_s</c>, then engages. Kneeling (passive) agents only wake when provoked.
        /// </summary>
        protected virtual void TickDormant(AiAgent a, double dt)
        {
            if (a.BehaviourState == "kneel_passive" || a.BehaviourState == "chant") return;
            if (a.BehaviourState == "rise" || a.BehaviourState == "awaken")
            {
                if (a.TimeInState >= AiProfile.Or(a.Profile.Ai.WakeS, 0)) Wake(a);
                return;
            }
            double wake = AiProfile.Or(a.Profile.Ai.WakeRadiusM, a.Profile.AggroRadius);
            if (a.World.PlayerAlive && a.DistToPlayer <= wake && (a.Profile.AlwaysAware || a.World.HasLineOfSight(a.Position, a.World.PlayerPosition)))
                BeginWake(a);
        }

        /// <summary>Starts rising (or wakes at once when <c>wake_s</c> is 0).</summary>
        protected virtual void BeginWake(AiAgent a)
        {
            if (AiProfile.Or(a.Profile.Ai.WakeS, 0) <= 0) { Wake(a); return; }
            a.SetState(AiState.Dormant, "rise");
        }

        /// <summary>Finishes waking: visible, free to move, engaged.</summary>
        protected virtual void Wake(AiAgent a)
        {
            a.Visible = true;
            a.Rooted = false;
            a.Engage();
        }

        /// <inheritdoc/>
        public override void OnPackAlert(AiAgent a)
        {
            if (a.State == AiState.Dormant && a.BehaviourState != "kneel_passive" && a.BehaviourState != "chant" && AiProfile.Or(a.Profile.Ai.WakeS, 0) > 0)
            {
                if (a.BehaviourState != "rise" && a.BehaviourState != "awaken") BeginWake(a);
                return;
            }
            base.OnPackAlert(a);
        }

        /// <summary>Engaged logic (alert finished, player alive).</summary>
        protected abstract void Engaged(AiAgent a, double dt);

        /// <summary>Moves away from the player.</summary>
        protected static void BackAway(AiAgent a, double speed, string name, AiState state = AiState.Kite)
        {
            Position3 away = AiMath.Offset(a.Position, AiMath.Dir(a.World.PlayerPosition, a.Position), 3.0);
            a.SetState(state, name);
            a.Move(away, speed, Locomotion.Strafe);
        }
    }

    /// <summary>Tidebound Dockhand: dormant face-down, rises in 1.4 s, gurgling call, lurching chase, gaff/lunge.</summary>
    public sealed class BruteBehaviour : RegularBehaviour
    {
        /// <inheritdoc/>
        protected override void Engaged(AiAgent a, double dt) => a.ChaseAndAttack(a.MeleeReach());
    }

    /// <summary>
    /// Gill-Touched Gutter: orbits the player at <c>orbit_m</c>, prefers attacking from the player's back arc,
    /// skulks to water below <c>flee_below_pct</c>, regenerates there, returns above <c>return_above_pct</c>.
    /// </summary>
    public sealed class FlankerBehaviour : RegularBehaviour
    {
        private sealed class M
        {
            public bool Fleeing;
            public bool NoWater;
            public Position3 Water;
            public double OrbitSign = 1;
            public bool Rushing;
        }

        // Circling is chasing a point this far ahead; its radius is stretched so the path itself keeps the orbit.
        private const double LeadDeg = 40, PatienceS = 4;
        private static readonly double Stretch = 1 / Math.Cos(LeadDeg * Math.PI / 180);

        /// <summary>True when the agent stands in the player's back arc.</summary>
        public static bool IsBehindPlayer(AiAgent a)
        {
            double arc = AiProfile.Or(a.Profile.Ai.BehindArcDeg, 120);
            Position3 back = new Position3(-a.World.PlayerForward.X, 0, -a.World.PlayerForward.Z);
            return AiMath.AngleBetween(back, AiMath.Dir(a.World.PlayerPosition, a.Position)) <= arc / 2.0;
        }

        /// <inheritdoc/>
        public override double ScoreAttack(AiAgent a, AiAttack attack, double distance) => IsBehindPlayer(a) ? 2.0 : 1.0;

        /// <inheritdoc/>
        protected override void Engaged(AiAgent a, double dt)
        {
            M m = Mem<M>(a);
            double lifePct = a.LifeFraction * 100;
            double fleeBelow = AiProfile.Or(a.Profile.Ai.FleeBelowPct, 0);
            if (!m.Fleeing && !m.NoWater && lifePct < fleeBelow)
            {
                if (a.World.TryFindWater(a.Position, AiProfile.Or(a.Profile.Ai.FleeSearchM, 15), out m.Water)) m.Fleeing = true;
                else m.NoWater = true;
            }
            if (m.Fleeing)
            {
                if (lifePct >= AiProfile.Or(a.Profile.Ai.ReturnAbovePct, 60)) { m.Fleeing = false; m.NoWater = false; }
                else
                {
                    if (a.World.IsInWater(a.Position))
                    {
                        a.SetState(AiState.Flee, "regen_in_water");
                        a.HealPct(AiProfile.Or(a.Profile.Ai.RegenPctPerS, 0) * dt, "water");
                    }
                    else
                    {
                        a.SetState(AiState.Flee, "skulk_flee");
                        a.Move(m.Water, a.Profile.ChaseSpeed, Locomotion.Run);
                    }
                    return;
                }
            }
            if (a.TryForcedAttack()) return;
            bool behind = IsBehindPlayer(a);
            double d = a.DistToPlayer;
            // A player who never turns away is rushed from the front once patience runs out.
            if (a.State == AiState.Reposition && a.TimeInState > PatienceS) m.Rushing = true;
            if (behind || m.Rushing)
            {
                AiAttack atk = a.SelectAttack();
                if (atk != null) { m.Rushing = false; a.StartAttack(atk, a.World.PlayerPosition); return; }
                a.SetState(AiState.Chase, "chase");
                if (d > a.MeleeReach()) a.Move(a.World.PlayerPosition, a.Profile.ChaseSpeed, Locomotion.Run);
                return;
            }
            // Leap from the orbit when it fits; otherwise circle toward the player's back.
            AiAttack leap = a.SelectAttack();
            if (leap != null && leap.MinRange > 0) { a.StartAttack(leap, a.World.PlayerPosition); return; }
            double lo = 4, hi = 6;
            if (a.Profile.Ai.OrbitM != null && a.Profile.Ai.OrbitM.Count == 2) { lo = a.Profile.Ai.OrbitM[0]; hi = a.Profile.Ai.OrbitM[1]; }
            double r = (lo + hi) / 2;
            Position3 fromPlayer = AiMath.Dir(a.World.PlayerPosition, a.Position);
            Position3 back = new Position3(-a.World.PlayerForward.X, 0, -a.World.PlayerForward.Z);
            double cross = fromPlayer.X * back.Z - fromPlayer.Z * back.X;
            m.OrbitSign = cross >= 0 ? 1 : -1;
            Position3 next = AiMath.Rotate(fromPlayer, LeadDeg * m.OrbitSign);
            Position3 target = AiMath.Offset(a.World.PlayerPosition, next, d > hi + 2 ? Math.Max(r, d - 3) : r * Stretch);
            if (a.State != AiState.Reposition || a.BehaviourState != "circle_flank") a.SetState(AiState.Reposition, "circle_flank");
            a.Move(target, a.Profile.ChaseSpeed, Locomotion.Run);
        }
    }

    /// <summary>
    /// Brine Spitter: holds <c>preferred_range_m</c>, backpedals (<c>kite_backpedals</c>) when the player is within
    /// <c>kite_within_m</c>, then sprays; side-steps <c>reposition_m</c> after each glob or to regain sight.
    /// </summary>
    public sealed class KiterBehaviour : RegularBehaviour
    {
        private sealed class M
        {
            public int Backpedals;
            public double KiteTime;
            public bool Repositioning;
            public Position3 RepositionTo;
        }

        /// <inheritdoc/>
        protected override void Engaged(AiAgent a, double dt)
        {
            M m = Mem<M>(a);
            if (a.TryForcedAttack()) return;
            double d = a.DistToPlayer;
            if (m.Repositioning)
            {
                if (AiMath.Dist(a.Position, m.RepositionTo) <= 0.4 || a.TimeInState > 2.0) m.Repositioning = false;
                else
                {
                    a.SetState(AiState.Reposition, "reposition");
                    a.Move(m.RepositionTo, a.Profile.WalkSpeed, Locomotion.Strafe);
                    return;
                }
            }
            double kite = AiProfile.Or(a.Profile.Ai.KiteWithinM, 0);
            int maxBack = (int)AiProfile.Or(a.Profile.Ai.KiteBackpedals, 0);
            if (d < kite && m.Backpedals < maxBack)
            {
                m.KiteTime += dt;
                BackAway(a, AiProfile.Or(a.Profile.Ai.BackpedalMps, a.Profile.WalkSpeed), "kite");
                if (m.KiteTime >= 1.0) { m.KiteTime = 0; m.Backpedals++; }
                return;
            }
            AiAttack atk = a.SelectAttack();
            if (atk != null)
            {
                if (atk.Range <= kite) m.Backpedals = 0;
                a.StartAttack(atk, a.World.PlayerPosition);
                return;
            }
            if (d < kite)
            {
                // Out of backpedals: close to spray range.
                a.SetState(AiState.Chase, "chase");
                if (d > a.MeleeReach()) a.Move(a.World.PlayerPosition, a.Profile.ChaseSpeed, Locomotion.Run);
                return;
            }
            if (d > a.Profile.PreferredMax || !a.World.HasLineOfSight(a.Position, a.World.PlayerPosition))
            {
                if (d <= a.Profile.PreferredMax) { StartReposition(a, m); return; }
                a.SetState(AiState.Chase, "chase");
                a.Move(a.World.PlayerPosition, a.Profile.ChaseSpeed, Locomotion.Run);
                return;
            }
            if (d < a.Profile.PreferredMin) BackAway(a, a.Profile.WalkSpeed, "keep_range", AiState.Reposition);
            else a.SetState(AiState.Chase, "hold");
        }

        private static void StartReposition(AiAgent a, M m)
        {
            double step = AiProfile.Or(a.Profile.Ai.RepositionM, 3);
            Position3 perp = AiMath.Perp(AiMath.Dir(a.Position, a.World.PlayerPosition));
            m.RepositionTo = AiMath.Offset(a.Position, perp, a.Rng.ChancePct(50) ? step : -step);
            m.Repositioning = true;
            a.SetState(AiState.Reposition, "reposition");
        }

        /// <inheritdoc/>
        public override void OnAttackFinished(AiAgent a, AiAttack attack, bool interrupted)
        {
            if (!interrupted && attack.IsProjectile && a.Monster.IsAlive) StartReposition(a, Mem<M>(a));
        }
    }

    /// <summary>
    /// Wall-Rats: wait in the crack until the pack releases them, swarm (boids-like offsets) and nip; scatter to the
    /// wall when the pack says so; Swarm Climb when enough members touch the player.
    /// </summary>
    public sealed class SwarmBehaviour : RegularBehaviour
    {
        /// <inheritdoc/>
        public override void OnSpawn(AiAgent a)
        {
            base.OnSpawn(a);
            if (a.Pack != null) return;
            // A lone swarm (no pack spawner) is just visible rats.
            a.Visible = true;
            if (a.State == AiState.Hidden) a.SetState(AiState.Idle, "idle");
        }

        /// <inheritdoc/>
        protected override void TickDormant(AiAgent a, double dt)
        {
            if (a.Pack == null) base.TickDormant(a, dt);
            else a.SetState(AiState.Hidden, "in_crack");
        }

        /// <inheritdoc/>
        public override void OnPackAlert(AiAgent a)
        {
            a.Visible = true;
            a.Rooted = false;
            a.Engage();
            a.SetState(AiState.Chase, "emerge");
        }

        /// <inheritdoc/>
        public override bool AllowAttack(AiAgent a, AiAttack attack, double distance)
        {
            if (attack.Trigger == AttackTrigger.Swarm)
                return a.Pack != null && !a.Pack.SwarmClimbActive && attack.TriggerValues.Length > 0 && a.Pack.SwarmTouching >= attack.TriggerValues[0];
            return base.AllowAttack(a, attack, distance);
        }

        /// <inheritdoc/>
        public override void OnAttackStarted(AiAgent a, AiAttack attack)
        {
            if (attack.Trigger == AttackTrigger.Swarm && a.Pack != null) a.Pack.SwarmClimbActive = true;
        }

        /// <inheritdoc/>
        public override void OnAttackFinished(AiAgent a, AiAttack attack, bool interrupted)
        {
            if (attack.Trigger == AttackTrigger.Swarm && a.Pack != null) a.Pack.SwarmClimbActive = false;
        }

        /// <inheritdoc/>
        public override void OnDeath(AiAgent a)
        {
            if (a.CurrentAttack != null && a.CurrentAttack.Trigger == AttackTrigger.Swarm && a.Pack != null) a.Pack.SwarmClimbActive = false;
        }

        /// <inheritdoc/>
        protected override void Engaged(AiAgent a, double dt)
        {
            if (a.Pack != null && a.Pack.Scattered)
            {
                a.SetState(AiState.Flee, "scatter");
                a.Move(a.Home, a.Profile.ChaseSpeed, Locomotion.Run);
                return;
            }
            if (a.TryForcedAttack()) return;
            AiAttack atk = a.SelectAttack();
            if (atk != null) { a.StartAttack(atk, a.World.PlayerPosition); return; }
            // Spread around the player so the stream reads as a carpet.
            int idx = StableIndex(a.Id) % 12;
            Position3 offset = AiMath.Rotate(new Position3(0, 0, 1), idx * 30);
            a.SetState(AiState.Chase, "swarm");
            a.Move(AiMath.Offset(a.World.PlayerPosition, offset, 0.4), a.Profile.ChaseSpeed, Locomotion.Run);
        }

        private static int StableIndex(string id)
        {
            int h = 0;
            foreach (char c in id) h = h * 31 + c;
            return h & 0x7fffffff;
        }
    }

    /// <summary>
    /// Lath-Crawler: hidden in a wall anchor (scratching) until the player passes within <c>wake_radius_m</c>, then
    /// Wall Burst; after <c>retreat_after_s</c> of combat or below <c>retreat_below_pct</c> it sinks into the wall
    /// (<c>retreat_s</c>, interruptible), waits <c>reemerge_s</c> and bursts from another anchor within
    /// <c>reemerge_radius_m</c>; at most <c>retreats_max</c> times. Pin only on a disabled player.
    /// </summary>
    public sealed class AmbusherBehaviour : RegularBehaviour
    {
        private sealed class M
        {
            public int Retreats;
            public double EmergedAt;
            public bool Retreating;
            public bool Hidden;
            public double HiddenLeft;
            public Position3 Anchor;
        }

        /// <inheritdoc/>
        public override void OnSpawn(AiAgent a)
        {
            base.OnSpawn(a);
            Mem<M>(a).Anchor = a.Position;
        }

        /// <inheritdoc/>
        protected override void TickDormant(AiAgent a, double dt)
        {
            if (a.IsExhibit) { TickExhibit(a); return; }
            M m = Mem<M>(a);
            if (m.Hidden)
            {
                m.HiddenLeft -= dt;
                if (m.HiddenLeft > 0) return;
                m.Hidden = false;
                if (a.World.TryFindWallAnchor(a.Position, AiProfile.Or(a.Profile.Ai.ReemergeRadiusM, 12), m.Anchor, out Position3 next))
                {
                    m.Anchor = next;
                    a.Teleport(next);
                }
                Burst(a, m);
                return;
            }
            a.SetState(AiState.Hidden, "hidden_in_wall");
            double wake = AiProfile.Or(a.Profile.Ai.WakeRadiusM, 6);
            if (a.World.PlayerAlive && a.DistToPlayer <= wake)
            {
                a.Engage();
                Burst(a, m);
            }
        }

        /// <inheritdoc/>
        public override void OnPackAlert(AiAgent a)
        {
            if (a.IsExhibit && a.State == AiState.Dormant) { if (a.IsDisguised) BeginWake(a); return; }
            M m = Mem<M>(a);
            if (a.State == AiState.Hidden && !m.Hidden) { a.Engage(); Burst(a, m); return; }
            base.OnPackAlert(a);
        }

        // In the museum it stands among real skeletons. Only somebody very close, or a hit, brings it down from its stand.
        private void TickExhibit(AiAgent a)
        {
            if (!a.IsDisguised) { if (a.AwakenProgress >= 1) Wake(a); }
            else if (a.World.PlayerAlive && a.DistToPlayer <= AiProfile.Or(a.Profile.Ai.ExhibitRadiusM, 3) && a.World.HasLineOfSight(a.Position, a.World.PlayerPosition)) BeginWake(a);
        }

        /// <inheritdoc/>
        protected override void BeginWake(AiAgent a)
        {
            if (!a.IsExhibit) { base.BeginWake(a); return; }
            a.AwakenSeconds = AiProfile.Or(a.Profile.Ai.ExhibitWakeS, 1);
            a.SetState(AiState.Dormant, "awaken");
            a.Emit(new AiEvent { Kind = AiEventKind.Cue, Id = "awaken" });
        }

        private static void Burst(AiAgent a, M m)
        {
            a.Visible = true;
            m.EmergedAt = a.Director.Time;
            if (!a.Engaged) a.Engage();
            a.SetState(AiState.Chase, "burst");
            foreach (AiAttack atk in a.Profile.Attacks)
                if (atk.Trigger == AttackTrigger.Opener && a.IsAvailable(atk)) { a.StartAttack(atk, a.World.PlayerPosition); return; }
        }

        /// <inheritdoc/>
        protected override void Engaged(AiAgent a, double dt)
        {
            M m = Mem<M>(a);
            if (m.Retreating)
            {
                a.SetState(AiState.Reposition, "retreat_into_wall");
                if (a.TimeInState >= AiProfile.Or(a.Profile.Ai.RetreatS, 1.0))
                {
                    m.Retreating = false;
                    m.Hidden = true;
                    m.HiddenLeft = AiProfile.Or(a.Profile.Ai.ReemergeS, 1.5);
                    m.Retreats++;
                    a.Visible = false;
                    a.SetState(AiState.Hidden, "hidden_in_wall");
                }
                return;
            }
            int max = a.IsExhibit ? 0 : (int)AiProfile.Or(a.Profile.Ai.RetreatsMax, 0); // it came from a stand, not out of a wall
            bool timeUp = a.Director.Time - m.EmergedAt >= AiProfile.Or(a.Profile.Ai.RetreatAfterS, double.MaxValue);
            bool low = a.LifeFraction * 100 < AiProfile.Or(a.Profile.Ai.RetreatBelowPct, 0);
            if (m.Retreats < max && (timeUp || low))
            {
                m.Retreating = true;
                a.SetState(AiState.Reposition, "retreat_into_wall");
                return;
            }
            a.ChaseAndAttack(a.MeleeReach());
        }

        /// <inheritdoc/>
        public override void OnStaggered(AiAgent a) => Mem<M>(a).Retreating = false;
    }

    /// <summary>
    /// Congregation Gunman: guards, shouts (20 m call), takes cover within <c>cover_search_m</c> that sees the player,
    /// suppresses with the Tommy gun, reloads exposed, repositions every <c>reposition_every_s</c>; the second gunman
    /// of a pack flanks; pistol-whips at <c>melee_within_m</c> then backs off; flees when alone below
    /// <c>flee_below_pct</c> and returns after <c>flee_return_s</c>.
    /// </summary>
    public sealed class GunnerBehaviour : RegularBehaviour
    {
        private sealed class M
        {
            public bool HasCover;
            public Position3 Cover;
            public double CoverAge;
            public bool Fled;
            public double FleeLeft;
            public double BackOffLeft;
        }

        /// <inheritdoc/>
        protected override void TickIdle(AiAgent a, double dt)
        {
            if (a.CanPerceivePlayer()) { a.Engage(); return; }
            a.SetState(AiState.Idle, "guard");
        }

        /// <inheritdoc/>
        public override string RecoveryName(AiAgent a, AiAttack attack) => attack.ExtraHits > 0 ? "reload" : "recovery";

        /// <inheritdoc/>
        protected override void Engaged(AiAgent a, double dt)
        {
            M m = Mem<M>(a);
            m.CoverAge += dt;
            double d = a.DistToPlayer;
            if (m.FleeLeft > 0)
            {
                m.FleeLeft -= dt;
                BackAway(a, a.Profile.ChaseSpeed, "flee", AiState.Flee);
                return;
            }
            if (!m.Fled && a.LifeFraction * 100 < AiProfile.Or(a.Profile.Ai.FleeBelowPct, 0) && AlliesAlive(a) == 0)
            {
                m.Fled = true;
                m.FleeLeft = AiProfile.Or(a.Profile.Ai.FleeReturnS, 6);
                return;
            }
            if (a.TryForcedAttack()) return;
            if (m.BackOffLeft > 0)
            {
                m.BackOffLeft -= dt;
                BackAway(a, a.Profile.ChaseSpeed, "back_off", AiState.Reposition);
                return;
            }
            if (d <= AiProfile.Or(a.Profile.Ai.MeleeWithinM, 0))
            {
                AiAttack melee = a.SelectAttack();
                if (melee != null && melee.Range <= AiProfile.Or(a.Profile.Ai.MeleeWithinM, 0)) { a.StartAttack(melee, a.World.PlayerPosition); return; }
                m.BackOffLeft = 1.0;
                return;
            }
            double every = AiProfile.Or(a.Profile.Ai.RepositionEveryS, double.MaxValue);
            if (!m.HasCover || m.CoverAge >= every)
            {
                m.CoverAge = 0;
                Position3 near = a.Position;
                string name = "take_cover";
                if (IsFlanker(a))
                {
                    near = AiMath.Offset(a.World.PlayerPosition, AiMath.Perp(AiMath.Dir(a.World.PlayerPosition, a.Position)), 8);
                    name = "flank";
                }
                m.HasCover = a.World.TryFindCover(near, a.World.PlayerPosition, AiProfile.Or(a.Profile.Ai.CoverSearchM, 8), out m.Cover);
                if (m.HasCover) a.SetState(AiState.Reposition, name);
            }
            if (m.HasCover && AiMath.Dist(a.Position, m.Cover) > 0.5)
            {
                a.SetState(AiState.Reposition, a.BehaviourState == "flank" ? "flank" : "take_cover");
                a.Move(m.Cover, a.Profile.ChaseSpeed, Locomotion.Run);
                return;
            }
            AiAttack atk = a.SelectAttack();
            if (atk != null) { a.StartAttack(atk, a.World.PlayerPosition); return; }
            if (!a.World.HasLineOfSight(a.Position, a.World.PlayerPosition) || d > a.Profile.PreferredMax)
            {
                m.HasCover = false;
                a.SetState(AiState.Chase, "chase");
                a.Move(a.World.PlayerPosition, a.Profile.ChaseSpeed, Locomotion.Run);
                return;
            }
            a.SetState(AiState.Chase, "suppress");
        }

        private static int AlliesAlive(AiAgent a)
        {
            if (a.Pack == null) return 0;
            int n = 0;
            foreach (AiAgent o in a.Pack.Members) if (o != a && o.Monster.IsAlive && !o.IsDespawned) n++;
            return n;
        }

        private static bool IsFlanker(AiAgent a)
        {
            if (a.Pack == null) return false;
            int gunmen = 0;
            foreach (AiAgent o in a.Pack.Members)
            {
                if (o.Profile.Archetype != AiArchetype.Gunner || !o.Monster.IsAlive) continue;
                if (o == a) return gunmen % 2 == 1;
                gunmen++;
            }
            return false;
        }
    }

    /// <summary>
    /// Hearer (and Nell Greeley): kneels (passive in z05: only provoked) or prays, keeps <c>preferred_range_m</c>,
    /// blinks away when the player closes within <c>blink_trigger_m</c>, sings Hymn of the Deep when
    /// enough allies are engaged (channel, staggered = cancelled), wards hurt allies (ward pops on its death),
    /// Drowning Word otherwise. Add waves (Nell's gutters) run from data.
    /// </summary>
    public sealed class CasterBehaviour : RegularBehaviour
    {
        private sealed class M
        {
            public double BlinkCd;
            public AiAgent WardTarget;
            public readonly List<AiAgent> Warded = new List<AiAgent>();
            public WaveRunner Waves;
            public readonly List<AiAgent> Allies = new List<AiAgent>(8);
        }

        /// <inheritdoc/>
        public override void OnSpawn(AiAgent a)
        {
            base.OnSpawn(a);
            if (a.Profile.Enemy.AddWaves != null && a.Profile.Enemy.AddWaves.Count > 0) Mem<M>(a).Waves = new WaveRunner(a);
        }

        /// <inheritdoc/>
        public override void TickAlways(AiAgent a, double dt)
        {
            M m = Mem<M>(a);
            if (m.BlinkCd > 0) m.BlinkCd -= dt;
            if (m.Waves != null && a.Engaged && a.Monster.IsAlive) m.Waves.Tick(dt, a.PhaseId);
        }

        /// <inheritdoc/>
        protected override void TickIdle(AiAgent a, double dt)
        {
            if (a.CanPerceivePlayer()) { a.Engage(); return; }
            a.SetState(AiState.Idle, "idle_pray");
        }

        /// <inheritdoc/>
        public override bool AllowAttack(AiAgent a, AiAttack attack, double distance) =>
            attack.Trigger != AttackTrigger.SupportBuff && attack.Trigger != AttackTrigger.SupportWard && base.AllowAttack(a, attack, distance);

        /// <inheritdoc/>
        protected override void Engaged(AiAgent a, double dt)
        {
            M m = Mem<M>(a);
            if (a.TryForcedAttack()) return;
            double d = a.DistToPlayer;
            if (d < AiProfile.Or(a.Profile.Ai.BlinkTriggerM, 0) && m.BlinkCd <= 0)
            {
                m.BlinkCd = AiProfile.Or(a.Profile.Ai.BlinkCooldownS, 8);
                a.SetState(AiState.Reposition, "blink_away");
                a.Teleport(AiMath.Offset(a.Position, AiMath.Dir(a.World.PlayerPosition, a.Position), AiProfile.Or(a.Profile.Ai.BlinkM, 6)));
                return;
            }
            foreach (AiAttack atk in a.Profile.Attacks)
            {
                if (!a.IsAvailable(atk)) continue;
                if (atk.Trigger == AttackTrigger.SupportBuff && atk.TriggerValues.Length > 0
                    && a.Director.FindAllies(a, atk.TelegraphOf(0).Radius > 0 ? atk.TelegraphOf(0).Radius : atk.Range, m.Allies, true) >= atk.TriggerValues[0])
                {
                    a.StartAttack(atk, a.Position);
                    return;
                }
                if (atk.Trigger == AttackTrigger.SupportWard && atk.TriggerValues.Length > 0)
                {
                    a.Director.FindAllies(a, atk.Range, m.Allies, true);
                    foreach (AiAgent ally in m.Allies)
                    {
                        if (ally.Behaviour is EncounterBehaviour || ally.LifeFraction * 100 >= atk.TriggerValues[0] || ally.Monster.Ward.Current > 0) continue;
                        m.WardTarget = ally;
                        a.StartAttack(atk, ally.Position);
                        return;
                    }
                }
            }
            if (d < a.Profile.PreferredMin) { BackAway(a, a.Profile.WalkSpeed, "keep_range"); return; }
            AiAttack pick = a.SelectAttack();
            if (pick != null) { a.StartAttack(pick, a.World.PlayerPosition); return; }
            if (d > a.Profile.PreferredMax || !a.World.HasLineOfSight(a.Position, a.World.PlayerPosition))
            {
                a.SetState(AiState.Chase, "keep_range");
                a.Move(a.World.PlayerPosition, a.Profile.ChaseSpeed, Locomotion.Run);
                return;
            }
            a.SetState(AiState.Chase, "keep_range");
        }

        /// <inheritdoc/>
        public override Position3? AllyTarget(AiAgent a, out AiAgent ally)
        {
            ally = Mem<M>(a).WardTarget;
            return ally?.Position;
        }

        /// <inheritdoc/>
        public override void OnStepResolved(AiAgent a, AiAttack attack, int step, in AttackShape area)
        {
            M m = Mem<M>(a);
            EnemyAiAccess ai = new EnemyAiAccess(a.Profile);
            if (attack.Trigger == AttackTrigger.SupportBuff)
            {
                a.Director.FindAllies(a, attack.TelegraphOf(0).Radius > 0 ? attack.TelegraphOf(0).Radius : attack.Range, m.Allies);
                m.Allies.Add(a);
                foreach (AiAgent ally in m.Allies)
                {
                    const string src = "ai:hymn"; // several hymns do not add up
                    ally.AddTimedModifier(new StatModifier("attack_speed_pct", ModifierKind.Flat, ai.BuffAttackSpeed, src), ai.BuffS);
                    // A share of a boss's life is more than a player can deal, so hymns do not heal bosses.
                    if (!(ally.Behaviour is EncounterBehaviour)) ally.AddTimedModifier(new StatModifier("life_regen_pct", ModifierKind.Flat, ai.BuffRegen, src + ":regen"), ai.BuffS);
                    a.Emit(new AiEvent { Kind = AiEventKind.Buff, Target = ally, Id = attack.Id, Duration = ai.BuffS });
                }
            }
            else if (attack.Trigger == AttackTrigger.SupportWard && m.WardTarget != null && m.WardTarget.Monster.IsAlive)
            {
                AiAgent ally = m.WardTarget;
                ally.AddTimedModifier(new StatModifier("max_ward", ModifierKind.Flat, ally.Monster.Life.Max * ai.WardPct / 100.0, "ai:ward:" + a.Id), ai.WardS);
                ally.Monster.Ward.Fill();
                m.Warded.Add(ally);
                a.Emit(new AiEvent { Kind = AiEventKind.Buff, Target = ally, Id = attack.Id, Duration = ai.WardS });
            }
        }

        /// <inheritdoc/>
        public override void ModifyHit(AiAgent a, ref AttackRequest r)
        {
            double n = AiProfile.Or(a.Profile.Ai.ProjectileCount, 1);
            if (n > 1 && r.Attack != null && r.Attack.Tags.Contains("projectile"))
            {
                r.ProjectileCount = (int)n;
                r.FanDeg = AiProfile.Or(a.Profile.Ai.ProjectileFanDeg, 30);
            }
        }

        /// <inheritdoc/>
        public override void OnDeath(AiAgent a)
        {
            M m = Mem<M>(a);
            foreach (AiAgent ally in m.Warded)
                if (ally.Monster.IsAlive) { ally.RemoveTimedModifier("ai:ward:" + a.Id); ally.Monster.Ward.Set(0); }
            m.Warded.Clear();
            if (a.Profile.Ai.KillSanityLoss.HasValue && (a.BehaviourStateAtDeath == "kneel_passive" || a.BehaviourStateAtDeath == "chant") && !a.IsPhantom)
                a.Emit(new AiEvent { Kind = AiEventKind.SanityLoss, Value = a.Profile.Ai.KillSanityLoss.Value, Id = "killed_passive_hearer" });
        }

        private readonly struct EnemyAiAccess
        {
            public readonly double BuffAttackSpeed, BuffRegen, BuffS, WardPct, WardS;

            public EnemyAiAccess(AiProfile p)
            {
                BuffAttackSpeed = AiProfile.Or(p.Ai.BuffAttackSpeedPct, 0);
                BuffRegen = AiProfile.Or(p.Ai.BuffRegenPctPerS, 0);
                BuffS = AiProfile.Or(p.Ai.BuffS, 0);
                WardPct = AiProfile.Or(p.Ai.WardPct, 0);
                WardS = AiProfile.Or(p.Ai.WardS, 0);
            }
        }
    }

    /// <summary>
    /// Hue-Touched Scarecrow: disguised on its post (head follows the player) until the player is within
    /// <c>wake_radius_m</c> or hits it; tears free over <c>wake_s</c> (the player loses <c>awaken_sanity_loss</c>
    /// Sanity), then fights; never flees.
    /// </summary>
    public sealed class DisguisedBehaviour : RegularBehaviour
    {
        /// <inheritdoc/>
        protected override void TickDormant(AiAgent a, double dt)
        {
            if (a.BehaviourState == "awaken")
            {
                if (a.TimeInState >= AiProfile.Or(a.Profile.Ai.WakeS, 0)) Wake(a);
                return;
            }
            if (a.World.PlayerAlive && a.DistToPlayer <= AiProfile.Or(a.Profile.Ai.WakeRadiusM, 7)) BeginWake(a);
        }

        /// <inheritdoc/>
        protected override void BeginWake(AiAgent a)
        {
            a.SetState(AiState.Dormant, "awaken");
            if (!a.IsPhantom && a.TryUseOnce("awaken_sanity") && a.Profile.Ai.AwakenSanityLoss.HasValue)
                a.Emit(new AiEvent { Kind = AiEventKind.SanityLoss, Value = a.Profile.Ai.AwakenSanityLoss.Value, Id = "scarecrow_awakens" });
        }

        /// <inheritdoc/>
        public override void OnPackAlert(AiAgent a)
        {
            if (a.State == AiState.Dormant && a.BehaviourState == "disguised") { BeginWake(a); return; }
            if (a.State == AiState.Dormant) return;
            base.OnPackAlert(a);
        }

        /// <inheritdoc/>
        public override void OnDamaged(AiAgent a)
        {
            if (a.State == AiState.Dormant) { if (a.BehaviourState == "disguised") BeginWake(a); return; }
            base.OnDamaged(a);
        }

        /// <inheritdoc/>
        protected override void Engaged(AiAgent a, double dt) => a.ChaseAndAttack(a.MeleeReach());
    }

    /// <summary>
    /// Blighted Heifer: grazes; charges (Stampede) at 6–18 m with a clear path; a charge that meets a wall stuns it
    /// for <c>stun_s</c> with +<c>stun_damage_taken_pct</c>% damage taken; a herdmate charges <c>herd_delay_s</c>
    /// later on a parallel line; melee or bellow otherwise.
    /// </summary>
    public sealed class ChargerBehaviour : RegularBehaviour
    {
        private sealed class M
        {
            public bool WillStun;
            public double StunLeft;
            public double HerdChargeAt = -1;
            public Position3 HerdOffset;
        }

        /// <inheritdoc/>
        protected override void TickIdle(AiAgent a, double dt)
        {
            if (a.CanPerceivePlayer()) { a.Engage(); return; }
            a.SetState(AiState.Idle, "graze");
        }

        /// <inheritdoc/>
        public override double ScoreAttack(AiAgent a, AiAttack attack, double distance)
        {
            if (attack.Trigger != AttackTrigger.Charge) return 1;
            return a.World.IsPathClear(a.Position, a.World.PlayerPosition) ? 3 : 0.5;
        }

        /// <inheritdoc/>
        protected override void Engaged(AiAgent a, double dt)
        {
            M m = Mem<M>(a);
            if (m.StunLeft > 0)
            {
                m.StunLeft -= dt;
                a.SetState(AiState.Stunned, "stunned");
                return;
            }
            if (m.HerdChargeAt >= 0 && a.Director.Time >= m.HerdChargeAt)
            {
                m.HerdChargeAt = -1;
                foreach (AiAttack atk in a.Profile.Attacks)
                    if (atk.Trigger == AttackTrigger.Charge && a.IsAvailable(atk))
                    {
                        a.StartAttack(atk, AiMath.Offset(a.World.PlayerPosition, m.HerdOffset, 1.0));
                        return;
                    }
            }
            a.ChaseAndAttack(a.MeleeReach());
        }

        /// <inheritdoc/>
        public override void OnAttackStarted(AiAgent a, AiAttack attack)
        {
            if (attack.Trigger != AttackTrigger.Charge || a.Pack == null) return;
            foreach (AiAgent o in a.Pack.Members)
            {
                if (o == a || o.Profile.Archetype != AiArchetype.Charger || !o.Monster.IsAlive || !o.Engaged || o.IsAttacking) continue;
                M om = Mem<M>(o);
                if (om.HerdChargeAt >= 0) continue;
                om.HerdChargeAt = a.Director.Time + AiProfile.Or(o.Profile.Ai.HerdDelayS, 1.0);
                om.HerdOffset = AiMath.Perp(AiMath.Dir(a.Position, a.World.PlayerPosition));
                break;
            }
        }

        /// <inheritdoc/>
        public override void OnStepResolved(AiAgent a, AiAttack attack, int step, in AttackShape area)
        {
            if (attack.Trigger != AttackTrigger.Charge) return;
            M m = Mem<M>(a);
            Position3 end = AiMath.Offset(a.Position, area.Direction, area.Length);
            m.WillStun = false;
            if (!a.World.IsPathClear(a.Position, end))
            {
                m.WillStun = true;
                double travel = 0;
                Position3 p = a.Position;
                while (travel < area.Length)
                {
                    Position3 next = AiMath.Offset(p, area.Direction, 0.5);
                    if (!a.World.IsPathClear(p, next)) break;
                    p = next;
                    travel += 0.5;
                }
                end = p;
            }
            a.SetActionMove(end, a.Profile.ChargeSpeed, Locomotion.Charge);
        }

        /// <inheritdoc/>
        public override void OnAttackFinished(AiAgent a, AiAttack attack, bool interrupted)
        {
            M m = Mem<M>(a);
            if (attack.Trigger != AttackTrigger.Charge || interrupted || !m.WillStun || !a.Monster.IsAlive) return;
            m.WillStun = false;
            double stun = AiProfile.Or(a.Profile.Ai.StunS, 2.0);
            m.StunLeft = stun;
            a.AddTimedModifier(new StatModifier("damage_taken_pct", ModifierKind.Flat, AiProfile.Or(a.Profile.Ai.StunDamageTakenPct, 0), "ai:stunned:" + a.Id), stun);
            a.SetState(AiState.Stunned, "stunned");
        }
    }

    /// <summary>Grey Husk: wanders staring skyward, shambles in a crowd, grasps; bursts into Dread ash on death (data on_death attack).</summary>
    public sealed class HordeBehaviour : RegularBehaviour
    {
        /// <inheritdoc/>
        protected override void TickIdle(AiAgent a, double dt)
        {
            if (a.CanPerceivePlayer()) { a.Engage(); return; }
            a.SetState(AiState.Idle, "wander_skyward");
        }

        /// <inheritdoc/>
        protected override void Engaged(AiAgent a, double dt) => a.ChaseAndAttack(a.MeleeReach(), "shamble");
    }

    /// <summary>
    /// Hue-Moth Swarm: pursues and engulfs (contact ticks every <c>hit_interval_s</c>), Dust Veil; diverts to a
    /// light within <c>lure_radius_m</c> of the player for <c>lure_s</c> (+<c>lure_damage_taken_pct</c>% damage taken);
    /// at <c>split_at_pct</c> splits into two swarms with half the remaining life each.
    /// </summary>
    public sealed class MothBehaviour : RegularBehaviour
    {
        private sealed class M
        {
            public double LureLeft;
            public double LureCd;
            public Position3 Light;
            public double EngulfTimer;
            public bool InContact;
            public int EngulfSeq;
        }

        /// <inheritdoc/>
        protected override void TickIdle(AiAgent a, double dt)
        {
            if (a.CanPerceivePlayer()) { a.Engage(); return; }
            a.SetState(AiState.Idle, "drift");
        }

        /// <inheritdoc/>
        protected override void Engaged(AiAgent a, double dt)
        {
            M m = Mem<M>(a);
            if (m.LureCd > 0) m.LureCd -= dt;
            double split = AiProfile.Or(a.Profile.Ai.SplitAtPct, 0);
            if (split > 0 && !a.Options.NoSplit && !a.IsPhantom && a.LifeFraction * 100 <= split && a.TryUseOnce("split"))
            {
                double half = a.LifeFraction / 2.0;
                for (int i = 0; i < 2; i++)
                {
                    Position3 pos = AiMath.Offset(a.Position, AiMath.Rotate(new Position3(1, 0, 0), i * 180), 1.0);
                    AiAgent child = a.Director.SpawnFor(a, a.Profile.Enemy.Id, pos, new AiSpawnOptions { NoSplit = true, Aggro = true, LifeFraction = half }, a.Pack);
                    child.Monster.SetPosition(pos);
                }
                a.Despawn("split");
                return;
            }
            if (m.LureLeft > 0)
            {
                m.LureLeft -= dt;
                a.SetState(AiState.Reposition, "lure_to_light");
                a.Move(m.Light, a.Profile.ChaseSpeed, Locomotion.Run);
                if (m.LureLeft <= 0) m.LureCd = AiProfile.Or(a.Profile.Ai.LureS, 3);
                return;
            }
            if (m.LureCd <= 0 && a.World.TryFindLight(a.World.PlayerPosition, AiProfile.Or(a.Profile.Ai.LureRadiusM, 0), out m.Light))
            {
                double s = AiProfile.Or(a.Profile.Ai.LureS, 3);
                m.LureLeft = s;
                a.AddTimedModifier(new StatModifier("damage_taken_pct", ModifierKind.Flat, AiProfile.Or(a.Profile.Ai.LureDamageTakenPct, 0), "ai:lured:" + a.Id), s);
                a.SetState(AiState.Reposition, "lure_to_light");
                return;
            }
            AiAttack engulf = null;
            foreach (AiAttack atk in a.Profile.Attacks) if (atk.Trigger == AttackTrigger.Continuous) { engulf = atk; break; }
            if (engulf != null && a.DistToPlayer <= engulf.Range)
            {
                a.SetState(AiState.Active, "engulf");
                AttackShape area = a.BuildArea(engulf.TelegraphOf(0), 0, 1);
                m.EngulfTimer += dt;
                if (!m.InContact) { m.InContact = true; m.EngulfTimer = 0; m.EngulfSeq = a.EmitDirectHit(engulf, area, 1.0, engulf.SanityLossOnHit, true); }
                else if (m.EngulfTimer >= engulf.HitInterval) { m.EngulfTimer -= engulf.HitInterval; a.EmitDirectHit(engulf, area, 1.0, engulf.SanityLossOnHit, false, m.EngulfSeq); }
                a.Move(a.World.PlayerPosition, a.Profile.ChaseSpeed, Locomotion.Run);
                AiAttack veil = a.SelectAttack();
                if (veil != null && veil != engulf) a.StartAttack(veil, a.World.PlayerPosition);
                return;
            }
            m.InContact = false;
            a.ChaseAndAttack(engulf != null ? engulf.Range * 0.8 : 1.0, "pursue");
        }
    }

    /// <summary>
    /// Drowned Diver: dormant until close, advances slowly, holds stagger for <c>stagger_s</c>, Helmet Flood once
    /// below 50 % (data trigger), +<c>enrage_attack_speed_pct</c>% attack speed below <c>enrage_below_pct</c>.
    /// </summary>
    public sealed class HeavyBehaviour : RegularBehaviour
    {
        /// <inheritdoc/>
        protected override void Engaged(AiAgent a, double dt)
        {
            double below = AiProfile.Or(a.Profile.Ai.EnrageBelowPct, 0);
            if (below > 0 && a.LifeFraction * 100 < below && a.TryUseOnce("enrage"))
            {
                a.AttackSpeedBonusPct += AiProfile.Or(a.Profile.Ai.EnrageAttackSpeedPct, 0);
                a.Emit(new AiEvent { Kind = AiEventKind.Cue, Id = "enraged" });
            }
            a.ChaseAndAttack(a.MeleeReach(), "advance");
        }

        /// <inheritdoc/>
        public override void OnStaggered(AiAgent a)
        {
            double s = AiProfile.Or(a.Profile.Ai.StaggerS, 0);
            if (s > 0) a.ForceStagger(s);
        }
    }
}
