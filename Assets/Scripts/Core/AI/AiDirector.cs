using System;
using System.Collections.Generic;
using DrownedStar.Core.Actors;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Sanity;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.AI
{
    /// <summary>
    /// Owns every <see cref="AiAgent"/> and <see cref="AiPack"/> of a level: creates monsters from data, ticks agents
    /// and packs in a deterministic order, answers ally queries, and gathers this tick's telegraphs, hits and events
    /// into <see cref="Telegraphs"/>, <see cref="Attacks"/> and <see cref="Events"/>. Ticked from <c>GameLoop</c> at
    /// the AI step (ARCHITECTURE 3.6). One per loaded level.
    /// </summary>
    public sealed class AiDirector
    {
        /// <summary>No decal wind-up is shorter than this (ENEMIES.md telegraph rules).</summary>
        public const double MinDecalWindup = 0.35;

        private readonly List<AiAgent> _agents = new List<AiAgent>();
        private readonly List<AiPack> _packs = new List<AiPack>();
        private readonly List<AiAgent> _tickList = new List<AiAgent>();
        private readonly StatRegistry _registry;
        private int _nextId;
        private int _nextSeq;
        private string _zoneId;

        /// <summary>Creates a director.</summary>
        /// <param name="db">Loaded data.</param>
        /// <param name="registry">Stat registry for new monsters.</param>
        /// <param name="world">Engine facts.</param>
        /// <param name="rng">The AI random stream (fork of the run root).</param>
        /// <param name="catalog">Profiles (built from <paramref name="db"/> when null).</param>
        public AiDirector(GameDatabase db, StatRegistry registry, IAiWorld world, IRandom rng, AiCatalog catalog = null)
        {
            Db = db ?? throw new ArgumentNullException(nameof(db));
            _registry = registry ?? throw new ArgumentNullException(nameof(registry));
            World = world ?? throw new ArgumentNullException(nameof(world));
            Rng = rng ?? throw new ArgumentNullException(nameof(rng));
            Catalog = catalog ?? new AiCatalog(db);
            Packs = new PackSpawner(db);
            ZoneOrder = -1;
        }

        /// <summary>Data.</summary>
        public GameDatabase Db { get; }
        /// <summary>Engine facts.</summary>
        public IAiWorld World { get; }
        /// <summary>AI random stream.</summary>
        public IRandom Rng { get; }
        /// <summary>Profiles.</summary>
        public AiCatalog Catalog { get; }
        /// <summary>Pack roller.</summary>
        public PackSpawner Packs { get; }
        /// <summary>Seconds simulated.</summary>
        public double Time { get; private set; }
        /// <summary>Index of the current zone in <c>monster_mods.zone_order</c> (-1 when unknown/hub).</summary>
        public int ZoneOrder { get; private set; }

        /// <summary>Current zone id (attack zone gates, phantom models), or null.</summary>
        public string ZoneId
        {
            get => _zoneId;
            set { _zoneId = value; ZoneOrder = value != null ? Db.MonsterModsData.ZoneOrder.IndexOf(value) : -1; }
        }

        /// <summary>All agents (including dead ones until removed).</summary>
        public IReadOnlyList<AiAgent> Agents => _agents;
        /// <summary>All packs.</summary>
        public IReadOnlyList<AiPack> AllPacks => _packs;

        /// <summary>Telegraphs emitted this tick (all agents).</summary>
        public readonly List<TelegraphRequest> Telegraphs = new List<TelegraphRequest>(32);
        /// <summary>Hits to resolve this tick (all agents).</summary>
        public readonly List<AttackRequest> Attacks = new List<AttackRequest>(32);
        /// <summary>Events this tick (all agents).</summary>
        public readonly List<AiEvent> Events = new List<AiEvent>(32);

        /// <summary>Raised when an agent is created (the view spawns its prefab).</summary>
        public event Action<AiAgent> AgentSpawned;
        /// <summary>Raised when a pack first aggroes (roll hallucinated pack adds: <see cref="HallucinationScheduler.RollPackAdd"/>).</summary>
        public event Action<AiPack> PackAggroed;

        /// <summary>Removes dead agents' bodies after this many seconds dead (0 = never).</summary>
        public double CorpseLifetime { get; set; } = 30;

        internal int NextSequence() => ++_nextSeq;

        // ================================================================== spawning

        /// <summary>Creates a monster from data and its agent at <paramref name="position"/>.</summary>
        public AiAgent Spawn(string enemyId, int level, MonsterRarity rarity, Position3 position, AiSpawnOptions options = null)
        {
            EnemyDef e = Db.Enemies.Get(enemyId);
            options = options ?? new AiSpawnOptions();
            string id = "ai_" + (++_nextId);
            Monster m = Monster.Create(Db, _registry, e, level, rarity, id, Rng, options.Phantom, e.Tier == "unseen");
            if (options.Mods != null) foreach (MonsterModDef mod in options.Mods) m.ApplyMonsterMod(mod);
            m.SyncPools();
            m.Life.Fill();
            if (options.LifeFraction < 1.0) m.Life.Set(Math.Max(1, m.Life.Max * options.LifeFraction));
            m.SetPosition(position);
            return Add(m, options);
        }

        /// <summary>Wraps an existing monster (built elsewhere) in an agent.</summary>
        public AiAgent Add(Monster monster, AiSpawnOptions options = null, AiPack pack = null, bool leader = false)
        {
            if (monster == null) throw new ArgumentNullException(nameof(monster));
            if (monster.Enemy == null) throw new ArgumentException("monster has no enemy data", nameof(monster));
            options = options ?? new AiSpawnOptions();
            AiProfile profile = Catalog.Get(monster.Enemy.Id);
            AiBehaviour behaviour = AiBehaviours.Create(profile, options.Phantom);
            var agent = new AiAgent(this, monster, profile, behaviour, Rng.Fork((ulong)(_agents.Count + 1)), options);
            _agents.Add(agent);
            pack?.Add(agent, leader);
            behaviour.OnSpawn(agent);
            pack?.Register(agent);
            AgentSpawned?.Invoke(agent);
            return agent;
        }

        /// <summary>How far one gets on foot from a pack's middle towards a point; set by the level. Null: all the way.</summary>
        public Func<Position3, Position3, Position3> Ground { get; set; }

        /// <summary>
        /// Spawns a rolled pack around <paramref name="center"/> (members on a small ring). Rare escorts get the escort
        /// leash; kneeling packs start in <c>kneel_passive</c>. With <paramref name="roam"/> it walks between those places
        /// until it sees the player.
        /// </summary>
        /// <param name="plan">Who.</param>
        /// <param name="center">Where.</param>
        /// <param name="roam">Places the pack walks between, or null.</param>
        /// <param name="exhibitYaw">They stand as museum exhibits, turned to this angle, until the player is close.</param>
        public AiPack SpawnPack(PackPlan plan, Position3 center, IReadOnlyList<Position3> roam = null, double? exhibitYaw = null)
        {
            if (plan == null) throw new ArgumentNullException(nameof(plan));
            var pack = new AiPack(this, "pack_" + (_packs.Count + 1), plan);
            _packs.Add(pack);
            pack.Roam = roam;
            if (plan.PackRarity == MonsterRarity.Rare) pack.EscortLeash = Db.Progression.PackRules.RareEscortLeashM;
            for (int i = 0; i < plan.Members.Count; i++)
            {
                PackMemberPlan mp = plan.Members[i];
                double ang = 360.0 * i / Math.Max(1, plan.Members.Count);
                double r = i == 0 ? 0 : 1.5 + 0.3 * (i % 3);
                Position3 pos = AiMath.Offset(center, AiMath.Rotate(new Position3(0, 0, 1), ang), r);
                if (Ground != null) pos = Ground(center, pos);
                var opt = new AiSpawnOptions { Mods = mp.Mods, StartState = exhibitYaw != null ? "disguised" : plan.Kneeling ? "kneel_passive" : roam != null ? "idle" : null, ExhibitYaw = exhibitYaw };
                string id = "ai_" + (++_nextId);
                Monster m = Monster.Create(Db, _registry, mp.Enemy, plan.Level, mp.Rarity, id, Rng);
                foreach (MonsterModDef mod in mp.Mods) m.ApplyMonsterMod(mod);
                m.SyncPools();
                m.Life.Fill();
                m.SetPosition(pos);
                Add(m, opt, pack, mp.IsLeader);
            }
            return pack;
        }

        /// <summary>Spawns an ad-hoc group as one pack (encounter waves).</summary>
        public AiPack NewPack()
        {
            var pack = new AiPack(this, "pack_" + (_packs.Count + 1), null);
            _packs.Add(pack);
            return pack;
        }

        /// <summary>
        /// Spawns hallucinations for a request from <see cref="HallucinationScheduler"/>: models from the current
        /// zone's <c>enemy_pool</c> (or <paramref name="packEnemyId"/> for pack adds), 8–14 m from the player.
        /// </summary>
        public List<AiAgent> SpawnHallucinations(in HallucinationSpawnRequest request, int level, string packEnemyId = null)
        {
            var spawned = new List<AiAgent>(request.Count);
            for (int i = 0; i < request.Count; i++)
            {
                string enemy = request.IsPackAdd && packEnemyId != null ? packEnemyId : PhantomModel();
                if (enemy == null) break;
                double ang = Rng.Range(0, 360), dist = Rng.Range(request.MinDistance, request.MaxDistance);
                Position3 pos = AiMath.Offset(World.PlayerPosition, AiMath.Rotate(new Position3(0, 0, 1), ang), dist);
                MonsterRarity r = request.Rarities != null && i < request.Rarities.Length ? request.Rarities[i] : MonsterRarity.Normal;
                spawned.Add(Spawn(enemy, level, r, pos, new AiSpawnOptions { Phantom = true, Aggro = true, PhantomLifetime = request.Lifetime }));
            }
            return spawned;
        }

        /// <summary>A phantom model id from the current zone's roster (regulars only), or null when the zone has none.</summary>
        public string PhantomModel()
        {
            if (_zoneId == null) return null;
            ZoneDef z = Db.Zones.Get(_zoneId);
            if (z.EnemyPool == null || z.EnemyPool.Count == 0) return null;
            var pool = new List<string>(z.EnemyPool.Count);
            foreach (string e in z.EnemyPool) if (Db.Enemies.Get(e).Tier == "regular") pool.Add(e);
            return pool.Count == 0 ? null : Rng.Pick(pool);
        }

        internal void RaisePackAggroed(AiPack pack) => PackAggroed?.Invoke(pack);

        // ================================================================== notifications from the game

        /// <summary>The player's hit landed on this agent's monster (aggro, pack provoke, awaken).</summary>
        public void NotifyMonsterHit(AiAgent target) => target?.OnHitByPlayer();

        /// <summary>
        /// One of this director's attacks landed on the player (Star-Marked: chance to spawn a phantom copy of the
        /// attacker near the player).
        /// </summary>
        public void NotifyAttackLanded(in AttackRequest request)
        {
            AiAgent a = request.Agent;
            if (a == null || a.IsPhantom || !a.Monster.IsAlive) return;
            double chance = a.ModEffects.PhantomOnHitPct;
            if (chance > 0 && Rng.ChancePct(chance))
            {
                Position3 pos = AiMath.Offset(World.PlayerPosition, AiMath.Rotate(new Position3(0, 0, 1), Rng.Range(0, 360)), 3.0);
                Spawn(a.Profile.Enemy.Id, a.Monster.Level, MonsterRarity.Normal, pos, new AiSpawnOptions { Phantom = true, Aggro = true });
            }
        }

        /// <summary>
        /// The player died and wakes: living monsters go home and heal, phantoms vanish, and a boss that was being fought
        /// starts anew (MECHANICS 9).
        /// </summary>
        public void ResetForPlayerRespawn()
        {
            foreach (AiAgent a in _agents.ToArray())
            {
                if (!a.Monster.IsAlive || a.IsDespawned) continue;
                if (a.IsPhantom) { a.Despawn("reset"); continue; }
                if (a.Behaviour is EncounterBehaviour boss)
                {
                    if (!boss.Encounter.Started) continue;
                    boss.Encounter.Waves.DespawnAll("reset");
                    a.Despawn("reset");
                    Spawn(a.Profile.Enemy.Id, a.Monster.Level, a.Monster.Rarity, a.Home, a.Options);
                    continue;
                }
                if (!a.Engaged) continue;
                a.InterruptAttack();
                a.Disengage();
                a.Monster.ResetForPlayerRespawn();
                a.Teleport(a.Home);
                a.SetState(AiState.Idle, "idle");
            }
        }

        // ================================================================== queries

        /// <summary>Living, non-phantom allies within <paramref name="radius"/> of <paramref name="self"/> (excluding it).</summary>
        public int FindAllies(AiAgent self, double radius, List<AiAgent> buffer, bool engagedOnly = false)
        {
            buffer?.Clear();
            int n = 0;
            foreach (AiAgent a in _agents)
            {
                if (a == self || a.IsPhantom || a.IsDespawned || !a.Monster.IsAlive) continue;
                if (engagedOnly && !a.Engaged) continue;
                if (AiMath.Dist(a.Position, self.Position) > radius) continue;
                buffer?.Add(a);
                n++;
            }
            return n;
        }

        // ================================================================== tick

        /// <summary>Advances every agent and pack by <paramref name="dt"/> and gathers their output.</summary>
        public void Tick(double dt)
        {
            if (dt <= 0) return;
            Time += dt;
            Telegraphs.Clear();
            Attacks.Clear();
            Events.Clear();
            FlushOutbox();
            _tickList.Clear();
            _tickList.AddRange(_agents);
            foreach (AiAgent a in _tickList)
            {
                a.Tick(dt);
                Telegraphs.AddRange(a.Intent.Telegraphs);
                Attacks.AddRange(a.Intent.Attacks);
                Events.AddRange(a.Intent.Events);
            }
            foreach (AiPack p in _packs) p.Tick(dt);
            FlushOutbox();
            for (int i = _agents.Count - 1; i >= 0; i--)
            {
                AiAgent a = _agents[i];
                if (a.IsDespawned || (!a.Monster.IsAlive && CorpseLifetime > 0 && a.State == AiState.Dead && a.TimeInState > CorpseLifetime && !a.IsAttacking && !a.Behaviour.KeepsTicking(a)))
                    _agents.RemoveAt(i);
            }
        }

        /// <summary>Output agents produced outside their own tick (gathered into the next lists).</summary>
        internal readonly AiIntent Outbox = new AiIntent();

        private void FlushOutbox()
        {
            Telegraphs.AddRange(Outbox.Telegraphs);
            Attacks.AddRange(Outbox.Attacks);
            Events.AddRange(Outbox.Events);
            Outbox.Clear();
        }

        /// <summary>Spawns a new agent via an event so the view learns about it (used by encounter scripts).</summary>
        internal AiAgent SpawnFor(AiAgent owner, string enemyId, Position3 pos, AiSpawnOptions options, AiPack pack)
        {
            AiAgent child = Spawn(enemyId, owner.Monster.Level, MonsterRarity.Normal, pos, options);
            if (pack != null)
            {
                pack.Add(child, false);
                pack.Register(child);
            }
            owner.Emit(new AiEvent { Kind = AiEventKind.Spawned, Id = enemyId, Target = child, Position = pos, Text = options?.Tag });
            return child;
        }
    }

    /// <summary>
    /// Activates Unseen spawners (<c>zones[].unseen_points</c>, MECHANICS 5.6, ENEMIES.md 5.2): a marker spawns its
    /// Unseen while the player is within <c>unseen_rules.spawner_radius_m</c> and sanity is at or below the type's
    /// <c>unseen_min_threshold</c>, at most <c>max_alive_per_zone</c> alive (zone overrides); faded Unseen use
    /// <see cref="UnseenFadeRule"/> through their behaviour. Safe havens: call <see cref="ForceDespawnAll"/>.
    /// </summary>
    public sealed class UnseenSpawner
    {
        private readonly AiDirector _director;
        private readonly ZoneDef _zone;
        private readonly List<AiAgent> _alive = new List<AiAgent>();
        private readonly HashSet<string> _usedPoints = new HashSet<string>();

        /// <summary>Creates the spawner for a zone.</summary>
        public UnseenSpawner(AiDirector director, string zoneId)
        {
            _director = director ?? throw new ArgumentNullException(nameof(director));
            _zone = director.Db.Zones.Get(zoneId);
            EnemiesUnseenRules r = director.Db.EnemiesData.UnseenRules;
            Radius = r.SpawnerRadiusM;
            MaxAlive = r.MaxAlivePerZone;
            if (r.MaxAliveByZone?[zoneId] != null) MaxAlive = r.MaxAliveByZone[zoneId].ToObject<int>();
        }

        /// <summary>Activation radius.</summary>
        public double Radius { get; }
        /// <summary>Cap on Unseen alive in the zone.</summary>
        public int MaxAlive { get; }
        /// <summary>Living Unseen spawned by this spawner.</summary>
        public IReadOnlyList<AiAgent> Alive => _alive;

        /// <summary>Checks each marker; returns the number spawned this call.</summary>
        public int Tick(int level)
        {
            for (int i = _alive.Count - 1; i >= 0; i--) if (_alive[i].IsDespawned || !_alive[i].Monster.IsAlive) _alive.RemoveAt(i);
            IAiWorld w = _director.World;
            int spawned = 0;
            foreach (ZoneUnseenPoint p in _zone.UnseenPoints)
            {
                if (_alive.Count >= MaxAlive) break;
                if (_usedPoints.Contains(p.Id)) continue;
                Position3 pos = World.ZoneMap.Place(_zone, p.Submap, p.PosM);
                if (AiMath.Dist(pos, w.PlayerPosition) > Radius) continue;
                foreach (string enemyId in p.Enemies)
                {
                    EnemyDef e = _director.Db.Enemies.Get(enemyId);
                    SanityState min = GameIds.ParseSanityState(e.UnseenMinThreshold ?? _director.Db.Constants.Sanity.Unseen.DefaultMinThreshold);
                    if (!UnseenFadeRule.SanityAllows(w.PlayerSanityState, min)) continue;
                    _alive.Add(_director.Spawn(enemyId, level, MonsterRarity.Normal, pos, new AiSpawnOptions { Aggro = true }));
                    _usedPoints.Add(p.Id);
                    spawned++;
                    break;
                }
            }
            return spawned;
        }

        /// <summary>Safe haven: every Unseen despawns at once.</summary>
        public void ForceDespawnAll()
        {
            foreach (AiAgent a in _alive) a.Despawn("safe_haven");
            _alive.Clear();
        }
    }
}
