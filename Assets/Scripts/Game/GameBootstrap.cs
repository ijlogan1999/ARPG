using System.Collections.Generic;
using DrownedStar.Core.Actors;
using DrownedStar.Core.AI;
using DrownedStar.Core.ClassMechanics;
using DrownedStar.Core.Data;
using DrownedStar.Core.Events;
using DrownedStar.Core.Items;
using DrownedStar.Core.Session;
using DrownedStar.Core.Skills;
using DrownedStar.Game.AI;
using DrownedStar.Game.Items;
using DrownedStar.Game.Player;
using DrownedStar.Game.Skills;
using DrownedStar.Game.UI;
using DrownedStar.Game.Util;
using DrownedStar.Game.World;
using Unity.Cinemachine;
using UnityEngine;
using UnityEngine.SceneManagement;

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
        private RiteEffects _effects;
        private ClassEffects _classEffects;
        private PlayerView _playerView;
        private LootView _walkTo;
        private float _walkLeft;
        private bool _clickSpent;

        /// <summary>Class and level of the next start of a play scene (null = what the scene says).</summary>
        public static (string classId, int level)? Next;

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
        /// <summary>Camera target, zoom and shake.</summary>
        public CameraRig CameraRig { get; private set; }
        /// <summary>Hit stop and shake.</summary>
        public HitFeedback Feedback { get; private set; }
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
            if (Next.HasValue) (classId, startLevel) = Next.Value;
            var world = new NavMeshAiWorld(worldMask);
            Session = new GameSession(db, classId, startLevel, (ulong)seed, world, new UnitySkillWorld(worldMask));
            Session.SlotAvailableRites();
            Session.Player.SetPosition(playerStart.position.ToCore());
            Session.Director.ZoneId = zoneId;

            Actions = new PlayerActions(Session);
            world.Bind(Session.Player, () => Actions.Facing);
            _input = new GameInput(db.KeybindsData);

            _playerView = PlayerView.Create(views, playerStart.position, Session, Actions);
            _effects = new RiteEffects(transform, views.EffectMaterial, Session);
            _classEffects = new ClassEffects(transform, views.EffectMaterial, Session, _playerView);
            Actions.Committed += a => { _classEffects.OnUse(a); Feedback.OnUse(a); };
            CameraRig = CameraRig.Create(followCamera, _playerView.transform, db.Constants.Camera);
            Feedback = new HitFeedback(Session, CameraRig, _playerView, _enemies);
            Session.EnemyAttacks.Impact += a => Feedback.OnImpact(a);
            Session.Rites.PlayerTeleported += p => _playerView.Warp(p.ToUnity());
            Actions.Refused += OnRefused;
            Actions.ClassActionUsed += o => { if (!o.Success) hud.Say(o.Signature == "marginalia" ? AnnotateMessage(o.Annotate) : "Not ready"); };
            Actions.TonicUsed += (slot, result) => { if (result != TonicUseResult.Ok) hud.Say("Tonic: " + result); };
            _itemDropped = Session.Bus.Subscribe<OnItemDropped>(OnItemDropped);
            hud.Bind(Session);
            hud.StartOver += Restart;

            foreach (PackSpawnPoint point in FindObjectsByType<PackSpawnPoint>(FindObjectsSortMode.InstanceID)) Spawn(point);
        }

        private void Update()
        {
            if (Session == null) return;
            float dt = Time.deltaTime;
            if (dt <= 0) return;

            // Fixed order (ARCHITECTURE 3.6): input, skills, AI, combat and ailments, sanity, progression, UI.
            PlayerCommand command = _input.Read(mainCamera, _playerView.transform.position, hud.PointerOverPanel);
            ClickToInteract(ref command, dt);
            Vector3 velocity = Actions.Tick(command, dt);
            _playerView.Move(velocity, dt);
            if (!hud.PointerOverPanel) CameraRig.Zoom(GameInput.Wheel());
            CameraRig.Tick(command.Aim, dt);

            foreach (KeyValuePair<AiAgent, EnemyView> e in _enemies) e.Value.SyncToCore();
            Session.Director.Tick(dt);
            foreach (AiAgent agent in Session.Director.Agents)
                if (!_enemies.ContainsKey(agent)) _enemies[agent] = EnemyView.Create(views, agent, transform);
            foreach (AiEvent e in Session.Director.Events)
                if (e.Kind == AiEventKind.Teleported && e.Agent != null && _enemies.TryGetValue(e.Agent, out EnemyView moved)) moved.Warp(e.Position.ToUnity());
            foreach (TelegraphRequest t in Session.Director.Telegraphs) _effects.ShowTelegraph(t);
            Session.EnemyAttacks.Tick();
            Session.TickSystems(dt);
            SyncEnemyViews(dt);
            _effects.Tick(dt);
            _classEffects.Tick(dt);
            Feedback.Tick(dt);

            if (_input.Pressed("interact")) PickUpNearest();
            if (_input.Pressed("inventory")) hud.ToggleInventory();
            if (Session.Player.CanRespawn) Respawn();
            hud.Refresh();
        }

        private void OnDestroy()
        {
            _itemDropped?.Dispose();
            Feedback?.Dispose();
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
            return best != null && PickUp(best);
        }

        private bool PickUp(LootView best)
        {
            ItemInstance item = best.Item;
            if (!Session.Items.TryPickUp(item, Session.Bus, Session.Player)) { hud.Say("Inventory full"); return false; }
            _loot.Remove(best);
            Destroy(best.gameObject);
            hud.Say("Picked up " + Session.Catalog.DisplayName(item));
            return true;
        }

        // D141: a left click on an interactable walks to it and uses it instead of firing slot 1. Moving by hand cancels.
        private void ClickToInteract(ref PlayerCommand command, float dt)
        {
            if (_input.Pressed("rite_slot_1") && !hud.PointerOverPanel)
            {
                _walkTo = UnderCursor(command.Aim);
                _walkLeft = 3;
                _clickSpent = _walkTo != null;
            }
            if (_clickSpent && command.RiteSlot == 0) command.RiteSlot = -1;
            if (!_input.Held("rite_slot_1")) _clickSpent = false;
            if (_walkTo == null) return;
            if (command.Move.sqrMagnitude > 0.01f || command.Dodge || command.RiteSlot >= 0 || (_walkLeft -= dt) <= 0) { _walkTo = null; return; }
            Vector3 to = _walkTo.transform.position - _playerView.transform.position;
            to.y = 0;
            if (to.magnitude > LootView.PickupRange * 0.8f) { command.Move = to.normalized; return; }
            PickUp(_walkTo);
            _walkTo = null;
        }

        private LootView UnderCursor(Vector3 aim)
        {
            LootView best = null;
            float bestDistance = LootView.ClickRadius;
            foreach (LootView l in _loot)
            {
                Vector3 to = l.transform.position - aim;
                to.y = 0;
                if (to.magnitude <= bestDistance) { best = l; bestDistance = to.magnitude; }
            }
            return best;
        }

        private static string AnnotateMessage(AnnotateResult result) =>
            result == AnnotateResult.NotEnoughStacks ? "Annotate needs 3 Marginalia. A troubled mind holds more." : "Annotate: not ready";

        private void OnRefused(SkillUseResult result)
        {
            switch (result)
            {
                case SkillUseResult.NotEnoughWill: hud.Say("Not enough Will"); break;
                case SkillUseResult.NotEnoughSanity: hud.Say("Not enough Sanity"); break;
                case SkillUseResult.Reloading: hud.Say("Reloading"); break;
                case SkillUseResult.WeaponRequirement: hud.Say("Wrong weapon for this Rite"); break;
            }
        }

        private static void Restart(string nextClass, int level)
        {
            Next = (nextClass, level);
            SceneManager.LoadScene(SceneManager.GetActiveScene().name);
        }

        private void Respawn()
        {
            if (!Session.Respawn()) return;
            _playerView.Warp(playerStart.position);
            foreach (AiAgent a in Session.Director.Agents) a.Disengage();
            hud.Say("You wake where you began.");
        }
    }
}
