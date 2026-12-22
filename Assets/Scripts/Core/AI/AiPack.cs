using System;
using System.Collections.Generic;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.AI
{
    /// <summary>
    /// A group of agents spawned together: group aggro (members within the caller's <c>call_radius_m</c> wake),
    /// rare escorts that stay within <c>pack_rules.rare_escort_leash_m</c> of their leader, the Kindred ally aura,
    /// and Wall-Rat streams (release from the crack, scatter when half the stream is dead, swarm-climb counts).
    /// </summary>
    public sealed class AiPack
    {
        private readonly List<AiAgent> _members = new List<AiAgent>();
        private readonly HashSet<AiAgent> _kindredApplied = new HashSet<AiAgent>();
        private readonly List<AiAgent> _hiddenSwarm = new List<AiAgent>();
        private double _releaseTimer, _roamLeft;
        private bool _scattered;
        private int _swarmTotal;

        internal AiPack(AiDirector director, string id, PackPlan plan)
        {
            Director = director;
            Id = id;
            Plan = plan;
        }

        /// <summary>Owning director.</summary>
        public AiDirector Director { get; }
        /// <summary>Pack id.</summary>
        public string Id { get; }
        /// <summary>Spawn plan, or null for ad-hoc packs.</summary>
        public PackPlan Plan { get; }
        /// <summary>Members (alive and dead).</summary>
        public IReadOnlyList<AiAgent> Members => _members;
        /// <summary>Rare leader, or null.</summary>
        public AiAgent Leader { get; private set; }
        /// <summary>Places the pack walks between until it sees the player, or null when it stays.</summary>
        public IReadOnlyList<Position3> Roam { get; internal set; }
        /// <summary>True once any member aggroed.</summary>
        public bool Aggroed { get; private set; }
        /// <summary>Escort leash around the leader (metres).</summary>
        public double EscortLeash { get; set; }
        /// <summary>True while the Wall-Rat stream is scattered.</summary>
        public bool Scattered { get; private set; }
        /// <summary>Seconds left in the current scatter.</summary>
        public double ScatterLeft { get; private set; }
        /// <summary>True when the crack spawner was destroyed (no more releases).</summary>
        public bool SpawnerDestroyed { get; private set; }
        /// <summary>Living swarm members within 0.8 m of the player (Swarm Climb).</summary>
        public int SwarmTouching { get; private set; }
        /// <summary>A swarm member is climbing (only one Swarm Climb at a time).</summary>
        public bool SwarmClimbActive { get; internal set; }

        internal void Add(AiAgent agent, bool leader)
        {
            _members.Add(agent);
            agent.Pack = this;
            if (leader) Leader = agent;
        }

        /// <summary>Called after the member's behaviour set its start state (swarm stream bookkeeping).</summary>
        internal void Register(AiAgent agent)
        {
            if (agent.Profile.Archetype != AiArchetype.Swarm) return;
            _swarmTotal++;
            if (agent.State == AiState.Hidden) _hiddenSwarm.Add(agent);
        }

        /// <summary>Living members.</summary>
        public int AliveCount
        {
            get
            {
                int n = 0;
                foreach (AiAgent a in _members) if (a.Monster.IsAlive && !a.IsDespawned) n++;
                return n;
            }
        }

        /// <summary>Swarm members that are still inside the crack.</summary>
        public int InCrack => _hiddenSwarm.Count;

        /// <summary>Destroys the Gnawed Crack: the stream stops, and those still inside never come out.</summary>
        public void DestroySpawner()
        {
            if (SpawnerDestroyed) return;
            SpawnerDestroyed = true;
            _swarmTotal -= _hiddenSwarm.Count;
            foreach (AiAgent a in _hiddenSwarm) a.Despawn("crack_destroyed");
            _hiddenSwarm.Clear();
        }

        internal void OnMemberEngaged(AiAgent caller, double callRadius)
        {
            bool first = !Aggroed;
            Aggroed = true;
            foreach (AiAgent m in _members)
            {
                if (m == caller || m.Engaged || !m.Monster.IsAlive) continue;
                if (m.State == AiState.Hidden && m.Profile.Archetype == AiArchetype.Swarm) continue;
                if (m.Options.StartState == "kneel_passive" || (m.Options.StartState == null && m.Profile.StartState == "kneel_passive")) continue;
                if (callRadius <= 0 || AiMath.Dist(m.Position, caller.Position) <= callRadius || m == Leader || caller == Leader) m.ForceAlert();
            }
            if (first) Director.RaisePackAggroed(this);
        }

        internal void OnMemberHit(AiAgent hit)
        {
            foreach (AiAgent m in _members)
            {
                if (m == hit || m.Engaged || !m.Monster.IsAlive) continue;
                double provoke = AiProfile.Or(m.Profile.Ai.ProvokeRadiusM, 0);
                if (provoke > 0 && AiMath.Dist(m.Position, hit.Position) <= provoke) m.ForceAlert();
            }
        }

        internal void OnMemberDied(AiAgent dead)
        {
            if (_kindredApplied.Remove(dead)) dead.Monster.Stats.RemoveModifiersFromSource(KindredSource);
        }

        private const string KindredSource = "mod_kindred:aura";

        internal void Tick(double dt)
        {
            TickEscort();
            TickRoam(dt);
            TickKindred();
            if (_swarmTotal > 0) TickSwarm(dt);
        }

        private void TickEscort()
        {
            if (Leader == null || !Leader.Monster.IsAlive) return;
            foreach (AiAgent m in _members)
                if (m != Leader && m.Monster.IsAlive && EscortLeash > 0 && AiMath.Dist(m.Home, Leader.Position) > 0.5)
                    m.Home = Leader.Position;
        }

        // The whole pack gets a new home now and then and strolls there (IdleOrPatrol).
        private void TickRoam(double dt)
        {
            if (Roam == null || Roam.Count == 0 || Aggroed || (_roamLeft -= dt) > 0) return;
            _roamLeft = Director.Rng.Range(9, 14);
            Position3 to = Roam[Director.Rng.NextInt(0, Roam.Count)];
            foreach (AiAgent m in _members) m.Home = to;
        }

        private void TickKindred()
        {
            AiAgent bearer = null;
            AiModEffects fx = null;
            foreach (AiAgent m in _members)
            {
                if (!m.Monster.IsAlive || m.IsDespawned) continue;
                AiModEffects e = m.ModEffects;
                if (e.KindredRadius > 0 && !m.Monster.IsStaggered) { bearer = m; fx = e; break; }
            }
            foreach (AiAgent m in _members)
            {
                bool want = bearer != null && m != bearer && m.Monster.IsAlive && AiMath.Dist(m.Position, bearer.Position) <= fx.KindredRadius;
                bool has = _kindredApplied.Contains(m);
                if (want && !has)
                {
                    m.Monster.Stats.AddModifier(new StatModifier("damage_pct", ModifierKind.Flat, fx.KindredDamagePct, KindredSource));
                    m.Monster.Stats.AddModifier(new StatModifier("movement_speed_pct", ModifierKind.Flat, fx.KindredMovePct, KindredSource));
                    _kindredApplied.Add(m);
                }
                else if (!want && has)
                {
                    m.Monster.Stats.RemoveModifiersFromSource(KindredSource);
                    _kindredApplied.Remove(m);
                }
            }
        }

        /// <summary>True when the agent currently has the Kindred bonus.</summary>
        public bool HasKindred(AiAgent agent) => _kindredApplied.Contains(agent);

        private void TickSwarm(double dt)
        {
            IAiWorld w = Director.World;
            int dead = 0, touching = 0;
            AiAgent sample = null;
            foreach (AiAgent m in _members)
            {
                if (m.Profile.Archetype != AiArchetype.Swarm) continue;
                sample = sample ?? m;
                if (!m.Monster.IsAlive) { dead++; continue; }
                if (m.State != AiState.Hidden && AiMath.Dist(m.Position, w.PlayerPosition) <= 0.8) touching++;
            }
            SwarmTouching = touching;
            if (sample == null) return;
            EnemyAiView ai = new EnemyAiView(sample.Profile);

            // Release from the crack while the player is near.
            if (!SpawnerDestroyed && _hiddenSwarm.Count > 0 && w.PlayerAlive && AiMath.Dist(sample.Home, w.PlayerPosition) <= ai.WakeRadius)
            {
                _releaseTimer -= dt;
                if (_releaseTimer <= 0)
                {
                    _releaseTimer = ai.EmitInterval;
                    int n = (int)Math.Min(ai.EmitCount, _hiddenSwarm.Count);
                    for (int i = 0; i < n; i++)
                    {
                        AiAgent r = _hiddenSwarm[0];
                        _hiddenSwarm.RemoveAt(0);
                        r.ForceAlert();
                    }
                }
            }
            for (int i = _hiddenSwarm.Count - 1; i >= 0; i--) if (!_hiddenSwarm[i].Monster.IsAlive) _hiddenSwarm.RemoveAt(i);

            // Scatter once when half the stream is dead.
            if (!_scattered && _swarmTotal > 0 && dead * 100.0 / _swarmTotal >= ai.ScatterDeadPct)
            {
                _scattered = true;
                Scattered = true;
                ScatterLeft = ai.ScatterS;
            }
            if (Scattered)
            {
                ScatterLeft -= dt;
                if (ScatterLeft <= 0) Scattered = false;
            }
        }

        private readonly struct EnemyAiView
        {
            public readonly double WakeRadius, EmitCount, EmitInterval, ScatterDeadPct, ScatterS;

            public EnemyAiView(AiProfile p)
            {
                WakeRadius = p.Need(p.Ai.WakeRadiusM, "wake_radius_m");
                EmitCount = p.Need(p.Ai.EmitCount, "emit_count");
                EmitInterval = p.Need(p.Ai.EmitIntervalS, "emit_interval_s");
                ScatterDeadPct = p.Need(p.Ai.ScatterDeadPct, "scatter_dead_pct");
                ScatterS = p.Need(p.Ai.ScatterS, "scatter_s");
            }
        }
    }
}
