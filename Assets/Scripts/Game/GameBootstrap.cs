using System.Collections.Generic;
using DrownedStar.Core.Actors;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Events;
using DrownedStar.Core.Items;
using DrownedStar.Game.AI;
using DrownedStar.Game.Combat;
using DrownedStar.Game.Items;
using DrownedStar.Game.Player;
using DrownedStar.Game.Session;
using DrownedStar.Game.Skills;
using DrownedStar.Game.UI;
using DrownedStar.Game.Util;
using DrownedStar.Game.World;
using Unity.Cinemachine;
using UnityEngine;

namespace DrownedStar.Game
{
    /// <summary>
    /// The composition root of a play scene (ARCHITECTURE 4, rule 3): loads the data, creates the session, spawns the
    /// scene's packs and ticks everything in one fixed order. It holds no game rules.
    /// </summary>
    public sealed class GameBootstrap : MonoBehaviour
    {
        [SerializeField] private ViewCatalog views;
        [SerializeField] private HudView hud;
        [SerializeField] private Camera mainCamera;
        [SerializeField] private CinemachineCamera followCamera;
        [SerializeField] private Transform playerStart;
        [SerializeField] private string classId = "occult_scholar";
        [SerializeField] private int startLevel = 2;
        [SerializeField] private string zoneId = "z01_rail_cut";
        [SerializeField] private int seed = 1928;
        [SerializeField] private LayerMask worldMask = 1;

        private readonly Dictionary<AiAgent, EnemyView> _enemies = new Dictionary<AiAgent, EnemyView>();
        private readonly List<AiAgent> _gone = new List<AiAgent>();
        private readonly List<LootView> _loot = new List<LootView>();
        private System.IDisposable _itemDropped;
        private GameInput _input;
        private EnemyAttackScheduler _enemyAttacks;
        private GreyboxEffects _effects;
        private PlayerView _playerView;

        /// <summary>The running session.</summary>
        public GameSession Session { get; private set; }
        /// <summary>The player's action timeline.</summary>
        public PlayerActions Actions { get; private set; }
        /// <summary>The player's body in the scene.</summary>
        public PlayerView PlayerBody => _playerView;
        /// <summary>Views of the living and freshly dead enemies.</summary>
        public IReadOnlyDictionary<AiAgent, EnemyView> Enemies => _enemies;
        /// <summary>Items lying on the ground.</summary>
        public IReadOnlyList<LootView> GroundLoot => _loot;
        /// <summary>The HUD.</summary>
        public HudView Hud => hud;

        private void Start()
        {
            GameDatabase db;
            try { db = GameDatabase.LoadFromDirectory(Application.dataPath + "/Data"); }
            catch (DataLoadException ex)
            {
                Debug.LogError(ex.Message);
                enabled = false;
                return;
            }
            var world = new NavMeshAiWorld(worldMask);
            Session = new GameSession(db, classId, startLevel, (ulong)seed, world);
            Session.SlotAvailableRites();
            Session.Player.SetPosition(playerStart.position.ToCore());
            Session.Director.ZoneId = zoneId;

            var executor = new SkillExecutor(Session, worldMask);
            Actions = new PlayerActions(Session, executor);
            world.Bind(Session.Player, () => Actions.Facing);
            _input = new GameInput(db.KeybindsData);
            _enemyAttacks = new EnemyAttackScheduler(Session);
            _effects = new GreyboxEffects(transform, views.EffectMaterial, executor);
            executor.Unsupported += (type, rite) => Debug.LogWarning("[Game] behaviour " + type + " of " + rite + " has no grey-box view yet");

            _playerView = PlayerView.Create(views.ClassPrefab(classId), playerStart.position, Session.Player, Actions);
            followCamera.Follow = _playerView.transform;
            _itemDropped = Session.Bus.Subscribe<OnItemDropped>(OnItemDropped);
            hud.Bind(Session);

            foreach (PackSpawnPoint point in FindObjectsByType<PackSpawnPoint>(FindObjectsSortMode.InstanceID)) Spawn(point);
        }

        private void Update()
        {
            if (Session == null) return;
            float dt = Time.deltaTime;
            if (dt <= 0) return;

            // Fixed order (ARCHITECTURE 3.6): input, skills, AI, combat and ailments, sanity, progression, UI.
            Vector3 velocity = Actions.Tick(_input.Read(mainCamera, _playerView.transform.position, hud.PointerOverPanel), dt);
            _playerView.Move(velocity, dt);
            _effects.TickSkills(dt);

            foreach (KeyValuePair<AiAgent, EnemyView> e in _enemies) e.Value.SyncToCore();
            Session.Director.Tick(dt);
            foreach (AiAgent agent in Session.Director.Agents)
                if (!_enemies.ContainsKey(agent)) _enemies[agent] = EnemyView.Create(views.EnemyPrefab(agent.Profile.Enemy.Id), agent, transform);
            foreach (AiEvent e in Session.Director.Events)
                if (e.Kind == AiEventKind.Teleported && e.Agent != null && _enemies.TryGetValue(e.Agent, out EnemyView moved)) moved.Warp(e.Position.ToUnity());
            foreach (TelegraphRequest t in Session.Director.Telegraphs) _effects.ShowTelegraph(t);
            _enemyAttacks.Tick();
            Session.TickSystems(dt);
            SyncEnemyViews(dt);
            _effects.TickVisuals(dt);

            if (_input.Pressed("interact")) PickUpNearest();
            if (_input.Pressed("inventory")) hud.ToggleInventory();
            if (Session.Player.CanRespawn) Respawn();
            hud.Refresh();
        }

        private void OnDestroy()
        {
            _itemDropped?.Dispose();
            _input?.Dispose();
            Session?.Dispose();
        }

        private void Spawn(PackSpawnPoint point)
        {
            PackPlan plan = Session.Director.Packs.Plan(point.Template, zoneId, point.Level, 0, 0, Session.Director.Rng);
            Session.Director.SpawnPack(plan, point.transform.position.ToCore());
        }

        private void SyncEnemyViews(float dt)
        {
            _gone.Clear();
            foreach (KeyValuePair<AiAgent, EnemyView> e in _enemies)
            {
                e.Value.Apply(dt);
                if (e.Key.IsDespawned || e.Value.Finished) _gone.Add(e.Key);
            }
            foreach (AiAgent a in _gone)
            {
                // A dead agent stays in the director as a corpse, so its view entry must stay too.
                if (!a.IsDespawned && Contains(Session.Director.Agents, a)) continue;
                Destroy(_enemies[a].gameObject);
                _enemies.Remove(a);
            }
        }

        private static bool Contains(IReadOnlyList<AiAgent> agents, AiAgent agent)
        {
            for (int i = 0; i < agents.Count; i++) if (agents[i] == agent) return true;
            return false;
        }

        private void OnItemDropped(OnItemDropped e) =>
            _loot.Add(LootView.Create(e.Item, Session.Catalog.DisplayName(e.Item), e.Position.ToUnity(), _loot.Count, views.EffectMaterial, transform));

        /// <summary>Picks up the nearest item in reach; false when nothing is close or the inventory is full.</summary>
        public bool PickUpNearest()
        {
            LootView best = null;
            float bestDistance = LootView.PickupRange;
            foreach (LootView l in _loot)
            {
                float d = Vector3.Distance(l.transform.position, _playerView.transform.position);
                if (d <= bestDistance) { best = l; bestDistance = d; }
            }
            if (best == null) return false;
            ItemInstance item = best.Item;
            if (!Session.Items.TryPickUp(item, Session.Bus, Session.Player)) { hud.Say("Inventory full"); return false; }
            _loot.Remove(best);
            Destroy(best.gameObject);
            hud.Say("Picked up " + Session.Catalog.DisplayName(item));
            return true;
        }

        private void Respawn()
        {
            Character player = Session.Player;
            if (!player.Respawn()) return;
            _playerView.Warp(playerStart.position);
            foreach (AiAgent a in Session.Director.Agents) a.Disengage();
            hud.Say("You wake where you began.");
        }
    }
}
