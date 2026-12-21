using System;
using System.Collections.Generic;
using DrownedStar.Core.Actors;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.AI
{
    /// <summary>Totals from an <see cref="AiCombatHarness"/> run.</summary>
    public struct AiHarnessStats
    {
        /// <summary>Simulated seconds.</summary>
        public double Seconds;
        /// <summary>Telegraphs emitted.</summary>
        public int Telegraphs;
        /// <summary>Attack requests emitted.</summary>
        public int AttackRequests;
        /// <summary>Requests that hit the player (inside the area, not blocked, not evaded).</summary>
        public int HitsLanded;
        /// <summary>Life + Ward damage the player took.</summary>
        public double DamageTaken;
        /// <summary>Sanity the player lost to hits.</summary>
        public double SanityLost;
        /// <summary>Player deaths (the harness respawns him).</summary>
        public int PlayerDeaths;
        /// <summary>Player attacks made.</summary>
        public int PlayerAttacks;
        /// <summary>Monsters killed.</summary>
        public int Kills;
        /// <summary>Agents spawned (including adds and phantoms).</summary>
        public int Spawned;

        /// <inheritdoc/>
        public override string ToString() =>
            $"t={Seconds:0.0}s telegraphs={Telegraphs} requests={AttackRequests} landed={HitsLanded} dmg={DamageTaken:0} sanity={SanityLost:0.0} deaths={PlayerDeaths} playerAttacks={PlayerAttacks} kills={Kills} spawned={Spawned}";
    }

    /// <summary>
    /// Headless fight runner: an <see cref="AiDirector"/> with a <see cref="SimpleAiWorld"/>, a reference
    /// <see cref="Character"/> that hits the nearest visible monster in range at the balance reference DPS
    /// (<see cref="CombatSimulator.ReferencePlayerDps(int)"/>), agents moved straight toward their intent, and AI
    /// attack requests resolved by area containment, line of sight (unless unblockable) and the real
    /// <see cref="DamagePipeline"/>. The player respawns in place after a death. For balance soaks and tests; the
    /// Unity layer does the same work with NavMesh, colliders and projectiles.
    /// </summary>
    public sealed class AiCombatHarness
    {
        private struct Delayed
        {
            public double At;
            public AttackRequest Request;
        }

        private readonly List<Delayed> _delayed = new List<Delayed>();
        private readonly IRandom _rng;
        private double _nextPlayerAttack;
        private double _respawnTimer;
        private AiHarnessStats _stats;

        /// <summary>Creates a harness with a level-<paramref name="level"/> <paramref name="classId"/> player at the origin.</summary>
        public AiCombatHarness(GameDatabase db, StatRegistry registry, string classId, int level, ulong seed, SimpleAiWorld world = null)
        {
            Db = db ?? throw new ArgumentNullException(nameof(db));
            var root = new Pcg32(seed, 7);
            Bus = new EventBus();
            Combat = new CombatSystems(db, root.Fork(1), Bus);
            World = world ?? new SimpleAiWorld();
            Player = Character.Create(db, registry, classId, level, root.Fork(2));
            Player.Ailments = Combat.Ailments;
            Player.AttachSanity(Bus, root.Fork(3));
            Player.SyncPools();
            Player.Life.Fill();
            Player.Ward.Fill();
            Director = new AiDirector(db, registry, World, root.Fork(4));
            Director.AgentSpawned += _ => _stats.Spawned++;
            _rng = root.Fork(5);
            PlayerDps = new CombatSimulator(db, registry).ReferencePlayerDps(level);
        }

        /// <summary>Data.</summary>
        public GameDatabase Db { get; }
        /// <summary>Event bus shared by the player and combat systems.</summary>
        public EventBus Bus { get; }
        /// <summary>Combat systems (pipeline, ailments).</summary>
        public CombatSystems Combat { get; }
        /// <summary>The test world.</summary>
        public SimpleAiWorld World { get; }
        /// <summary>The reference player.</summary>
        public Character Player { get; }
        /// <summary>The AI director.</summary>
        public AiDirector Director { get; }
        /// <summary>Player single-target DPS (reference by default).</summary>
        public double PlayerDps { get; set; }
        /// <summary>Player attacks per second.</summary>
        public double PlayerAttacksPerSecond { get; set; } = 1.5;
        /// <summary>Player attack range in metres.</summary>
        public double PlayerRange { get; set; } = 12;
        /// <summary>Seconds dead before the respawn.</summary>
        public double RespawnDelay { get; set; } = 3;
        /// <summary>Totals so far.</summary>
        public AiHarnessStats Stats => _stats;
        /// <summary>Called for each request before it is resolved (tests inspect timing here).</summary>
        public Action<AttackRequest> OnRequest { get; set; }
        /// <summary>Called for each telegraph.</summary>
        public Action<TelegraphRequest> OnTelegraph { get; set; }

        /// <summary>Runs for <paramref name="seconds"/> at <paramref name="dt"/>.</summary>
        public AiHarnessStats Run(double seconds, double dt = 0.05)
        {
            int steps = (int)Math.Round(seconds / dt);
            for (int i = 0; i < steps; i++) Step(dt);
            return _stats;
        }

        /// <summary>Advances one step.</summary>
        public void Step(double dt)
        {
            _stats.Seconds += dt;
            World.PlayerAlive = Player.IsAlive;
            World.PlayerPosition = Player.Position;
            if (Player.SanitySystem != null) World.PlayerSanityState = Player.SanitySystem.State;

            Director.Tick(dt);
            foreach (TelegraphRequest t in Director.Telegraphs) { _stats.Telegraphs++; OnTelegraph?.Invoke(t); }
            foreach (AttackRequest r in Director.Attacks)
            {
                _stats.AttackRequests++;
                OnRequest?.Invoke(r);
                if (r.ImpactDelay > 0) _delayed.Add(new Delayed { At = Director.Time + r.ImpactDelay, Request = r });
                else Resolve(r);
            }
            for (int i = _delayed.Count - 1; i >= 0; i--)
                if (_delayed[i].At <= Director.Time + 1e-9)
                {
                    AttackRequest r = _delayed[i].Request;
                    _delayed.RemoveAt(i);
                    Resolve(r);
                }

            foreach (AiAgent a in Director.Agents)
            {
                AiIntent intent = a.Intent;
                if (a.Monster.IsAlive && intent.HasMoveTarget && intent.MoveSpeed > 0)
                    a.Monster.SetPosition(AiMath.MoveToward(a.Position, intent.MoveTarget, intent.MoveSpeed * dt));
                if (a.Monster.IsAlive) a.Monster.Tick(dt);
            }

            PlayerAttack(dt);
            Combat.Tick(dt);
            Player.SanitySystem?.Tick(dt);
            Player.EnemiesNearby = HasEngagedEnemy();
            Player.Tick(dt);

            if (!Player.IsAlive)
            {
                if (_respawnTimer <= 0) { _stats.PlayerDeaths++; _respawnTimer = RespawnDelay; }
                _respawnTimer -= dt;
                if (_respawnTimer <= 0) Player.Respawn(true);
            }
        }

        private bool HasEngagedEnemy()
        {
            foreach (AiAgent a in Director.Agents) if (a.Engaged && a.Monster.IsAlive) return true;
            return false;
        }

        private void PlayerAttack(double dt)
        {
            if (!Player.IsAlive) return;
            _nextPlayerAttack -= dt;
            if (_nextPlayerAttack > 0) return;
            AiAgent target = null;
            double best = PlayerRange;
            foreach (AiAgent a in Director.Agents)
            {
                if (!a.Monster.IsAlive || !a.Intent.Visible || a.IsDespawned) continue;
                double d = AiMath.Dist(a.Position, Player.Position);
                if (d <= best && World.HasLineOfSight(Player.Position, a.Position)) { best = d; target = a; }
            }
            if (target == null) return;
            _nextPlayerAttack = 1.0 / Math.Max(0.01, PlayerAttacksPerSecond);
            double perHit = PlayerDps / Math.Max(0.01, PlayerAttacksPerSecond);
            HitSpec spec = HitSpec.Create(DamageByType.Of(DamageType.Physical, perHit), SkillTags.Attack | SkillTags.Projectile, 5);
            spec.Target = target.Monster;
            Hit hit = Combat.Pipeline.BuildHit(Player, spec);
            Combat.Pipeline.Resolve(hit, target.Monster);
            _stats.PlayerAttacks++;
            Director.NotifyMonsterHit(target);
            if (!target.Monster.IsAlive) _stats.Kills++;
        }

        /// <summary>Resolves one AI attack request against the player.</summary>
        public bool Resolve(in AttackRequest r)
        {
            if (!Player.IsAlive || r.Agent == null || r.Attack == null) return false;
            Position3 p = Player.Position;
            if (!TelegraphGeometry.Contains(r.Area, p)) return false;
            if (!r.Unblockable && r.Area.Anchor != TelegraphAnchor.Target && r.Area.Anchor != TelegraphAnchor.Landing &&
                !World.HasLineOfSight(r.Area.Origin, p)) return false;
            HitSpec spec = r.BuildSpec(_rng);
            spec.Target = Player;
            Hit hit = Combat.Pipeline.BuildHit(r.Agent.Monster, spec);
            DamageResult res = Combat.Pipeline.Resolve(hit, Player);
            if (res.Ignored || res.Evaded) return false;
            _stats.HitsLanded++;
            _stats.DamageTaken += res.TotalTaken;
            _stats.SanityLost += res.SanityLost;
            if (r.SanityLossOnHit > 0 && Player.SanitySystem != null)
                _stats.SanityLost += Player.SanitySystem.Lose(r.SanityLossOnHit, r.Attack.Id);
            Director.NotifyAttackLanded(r);
            return true;
        }
    }
}
