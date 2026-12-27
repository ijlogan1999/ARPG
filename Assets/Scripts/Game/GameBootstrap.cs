using System.Collections.Generic;
using DrownedStar.Core.Actors;
using DrownedStar.Core.AI;
using DrownedStar.Core.ClassMechanics;
using DrownedStar.Core.Data;
using DrownedStar.Core.Events;
using DrownedStar.Core.Items;
using DrownedStar.Core.Save;
using DrownedStar.Core.Session;
using DrownedStar.Core.Skills;
using DrownedStar.Game.AI;
using DrownedStar.Game.Audio;
using DrownedStar.Game.Items;
using DrownedStar.Game.Player;
using DrownedStar.Game.Skills;
using DrownedStar.Game.UI;
using DrownedStar.Game.Util;
using DrownedStar.Game.Vfx;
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
    public sealed class GameBootstrap : MonoBehaviour, IUiHost
    {
        [SerializeField] private ViewCatalog views;
        [SerializeField] private GameUi ui;
        [SerializeField] private Camera mainCamera;
        [SerializeField] private CinemachineCamera followCamera;
        [SerializeField] private Transform playerStart;
        [SerializeField] private string classId = "occult_scholar";
        [SerializeField] private int startLevel = 2;
        [SerializeField] private string zoneId = "z01_rail_cut";
        [SerializeField] private int seed = 1928;
        [SerializeField] private LayerMask worldMask = 1;
        [SerializeField] private bool testLevel;

        private readonly Dictionary<AiAgent, EnemyView> _enemies = new Dictionary<AiAgent, EnemyView>();
        private readonly List<AiAgent> _gone = new List<AiAgent>();
        private readonly List<LootView> _loot = new List<LootView>();
        private System.IDisposable _itemDropped, _levelUp;
        private GameInput _input;
        private RiteEffects _effects;
        private ClassEffects _classEffects;
        private Particles _particles;
        private SanityVision _vision;
        private BossEffects _bossEffects;
        private PlayerView _playerView;
        private LootView _walkTo;
        private float _walkLeft;
        private bool _clickSpent;
        private readonly List<Interactable> _interactables = new List<Interactable>();
        private string _saveId, _afterTalk;
        private Interactable _meeting;
        private const string HomeZone = "z00_marrow_harbor";
        private bool _ending, _fleeing;
        private Interactable _lighting;
        private float _lightLeft;
        private GameAudio _audio;
        private float _autosaveIn = AutosaveSeconds;
        private const float AutosaveSeconds = 120;

        /// <summary>Who enters the next play scene (null = what the scene says).</summary>
        public static GameLaunch Next;

        /// <summary>The zone around the player, or null in the test level.</summary>
        public ZoneRuntime Zone { get; private set; }

        /// <summary>True when a zone's scene is part of this build.</summary>
        public static bool HasScene(string zone) => Application.CanStreamedLevelBeLoaded(ZoneRuntime.ScenePath(zone));

        /// <summary>Loads the scene a character is in: a new one begins on the train.</summary>
        public static void Load(GameLaunch launch, GameDatabase db)
        {
            string zone = launch.Save?.World.CurrentZone;
            if (zone == null)
                foreach (ZoneDef z in db.Zones)
                    foreach (ZoneEntrance e in z.Entrances) if (e.From == null) zone = z.Id;
            Next = launch;
            SceneManager.LoadScene(ZoneRuntime.ScenePath(zone));
        }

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
        /// <summary>Everything that flies about.</summary>
        public Particles Particles => _particles;
        /// <summary>What a failing mind does to the picture.</summary>
        public SanityVision Vision => _vision;
        /// <summary>Everything that is heard.</summary>
        public GameAudio Audio => _audio;
        /// <summary>The UI.</summary>
        public GameUi Screens => ui;
        public GameDatabase Db => Session.Db;
        public SaveStore Saves => GameFiles.Store;
        public Camera WorldCamera => mainCamera;
        public bool IsTestLevel => testLevel;
        public Vector3 PlayerFacing => Actions.Facing;
        public IReadOnlyList<Interactable> Ways => Zone != null ? Zone.Ways : _noWays;
        private static readonly List<Interactable> _noWays = new List<Interactable>();

        private static bool IsWay(Interactable i) => i.Kind == InteractKind.Exit || i.Kind == InteractKind.Stairs;

        public string WhyClosed(Interactable way)
        {
            if (way.Kind == InteractKind.Stairs)
            {
                ZoneStair s = Zone.Zone.Stairs[int.Parse(way.Id)];
                return Session.IsStairOpen(s) ? null : s.LockedText ?? "It is locked.";
            }
            return Session.World.WhyClosed(Session.World.CurrentZone, way.Id) ?? (HasScene(way.Id) ? null : "The road ends here for now.");
        }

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
            GameLaunch launch = Next ?? new GameLaunch { ClassId = classId, Level = startLevel, Name = "Test" };
            Next = null;
            _saveId = launch.SaveId;
            var world = new NavMeshAiWorld(worldMask);
            Session = new GameSession(db, launch.ClassId, launch.Save != null ? 1 : launch.Level, testLevel || launch.FixedSeed ? (ulong)seed : (ulong)System.DateTime.Now.Ticks, world, new UnitySkillWorld(worldMask));
            if (launch.Save != null) Session.Load(launch.Save);
            else
            {
                Session.CharacterName = launch.Name;
                if (zoneId == GameSession.RuinZone && !testLevel) Session.BeginUnarmed();
                else Session.SlotAvailableRites(testLevel);
                if (testLevel) Session.Items.Wallet.Add(200); // something to try the shop with
            }
            Vector3 start = playerStart.position;
            bool newGame = false;
            if (!testLevel)
            {
                newGame = Session.World.CurrentZone == null;
                if (newGame) Session.World.StartNewGame();
                if (newGame && zoneId != GameSession.RuinZone) Session.SkipOpening();
                if (Session.World.CurrentZone != zoneId) Session.World.PlaceIn(zoneId); // the scene was started on its own
                start = Awakening.ArriveAt ?? Arrival();
            }
            Session.Player.SetPosition(start.ToCore());
            Session.Director.ZoneId = zoneId;

            Actions = new PlayerActions(Session);
            world.Bind(Session.Player, () => Actions.Facing);
            SettingsSave settings = GameFiles.Settings(db);
            _input = new GameInput(db.KeybindsData, settings);

            _playerView = PlayerView.Create(views, start, Session, Actions);
            _particles = new Particles(views.Effects, transform);
            _effects = new RiteEffects(transform, views, Session, _particles);
            _bossEffects = new BossEffects(transform, views.Effects, Session, _particles);
            _classEffects = new ClassEffects(transform, views.Effects, Session, _playerView, _particles);
            _vision = new SanityVision(Session.Player.SanitySystem, transform);
            Actions.Committed += a => { _classEffects.OnUse(a); Feedback.OnUse(a); };
            CameraRig = CameraRig.Create(followCamera, _playerView.transform, db.Constants.Camera);
            Feedback = new HitFeedback(Session, CameraRig, _playerView, _enemies);
            Session.EnemyAttacks.Impact += a => Feedback.OnImpact(a);
            Session.Rites.PlayerTeleported += p => _playerView.Warp(p.ToUnity());
            Actions.Refused += OnRefused;
            Actions.ClassActionUsed += o => { if (!o.Success) ui.Say(o.Signature == "marginalia" ? AnnotateMessage(o.Annotate) : "Not ready"); };
            Actions.TonicUsed += (slot, result) => { if (result != TonicUseResult.Ok) ui.Say("Tonic: " + GameUi.Spaced(result.ToString())); };
            _itemDropped = Session.Bus.Subscribe<OnItemDropped>(OnItemDropped);
            ui.Bind(this, Session, settings, _input);
            ui.Hud.Overlay.Loot = _loot;
            ui.SettingsChanged += ApplyFeel;
            ApplyFeel();
            GameFiles.ApplySettings();
            foreach (Interactable i in FindObjectsByType<Interactable>(FindObjectsSortMode.InstanceID)) { i.Dress(views); _interactables.Add(i); }
            if (!testLevel)
            {
                Zone = new ZoneRuntime(Session, views, transform);
                _interactables.AddRange(Zone.Interactables);
                ui.Say(Session.Db.Zones.Get(zoneId).EntryTitle);
                if (newGame && zoneId == GameSession.RuinZone) PlayScene("intro_museum");
                else if (zoneId == "z01_rail_cut" && !Session.Quests.HasMet("intro_arrival")) PlayScene("intro_arrival");
            }
            if (testLevel) Session.Quests.SetFlag("flag_hub_unlocked");
            if (testLevel) _levelUp = Session.Bus.Subscribe<OnLevelUp>(_ => Session.SlotAvailableRites(true));

            _audio = new GameAudio(Session, views.Sounds, settings.Audio, Actions, _playerView.transform, mainCamera, transform) { Loot = _loot };
            if (Zone != null) Zone.Broke += OnBroke;
            if (_byWaystone) _audio.Travelled();
            _byWaystone = false;
            if (Session.IsFirstWeaponWaiting) DropFirstWeapon();
            if (Awakening.ArriveAt != null) _awakening = new Awakening(ui, _particles, _audio, start, settings.Accessibility.ReduceFlashing, true, transform);
            Awakening.ArriveAt = null;

            foreach (PackSpawnPoint point in FindObjectsByType<PackSpawnPoint>(FindObjectsSortMode.InstanceID)) Spawn(point);
        }

        // Names for the parts of a frame in the profiler.
        private static readonly Unity.Profiling.ProfilerMarker AiTime = new("Game.Ai"), ArrivalTime = new("Game.Arrivals"), EnemyTime = new("Game.Enemies"), AttackTime = new("Game.Attacks"), ActionTime = new("Game.Actions"), SaveTime = new("Game.Save"), UiTime = new("Game.Ui");

        private void Update()
        {
            if (Session == null) return;
            float dt = Time.deltaTime;
            if (dt <= 0 || ui.Paused) { _audio.Tick(Time.unscaledDeltaTime, true, Zone); ui.Tick(); return; }

            if (_nextScene != null) { TickAwakening(dt); return; }

            // Fixed order (ARCHITECTURE 3.6): input, skills, AI, combat and ailments, sanity, progression, UI.
            PlayerCommand command = _input.Read(mainCamera, _playerView.transform.position, ui.PointerOverUi);
            if (ui.Find<DialogueScreen>() != null) command = new PlayerCommand { Aim = command.Aim, RiteSlot = -1, Tonic = -1 };
            if (_awakening != null) command = new PlayerCommand { Aim = command.Aim, RiteSlot = -1, Tonic = -1 };
            if (!Session.HasMagic) { command.ClassAction = false; if (command.RiteSlot > 0) command.RiteSlot = -1; }
            string hint = (_hints ??= new Hints(Session, _input)).Next(Zone, command, dt);
            ui.Hud.Hint = ui.OpenCount > 0 || _awakening != null ? null : hint;
            ClickToInteract(ref command, dt);
            Vector3 velocity;
            using (ActionTime.Auto()) velocity = Actions.Tick(command, dt);
            if (velocity.sqrMagnitude < 0.01f) velocity += Session.WaterDrift.ToUnity();
            _playerView.Move(velocity, dt);
            if (!ui.PointerOverUi) CameraRig.Zoom(GameInput.Wheel());
            CameraRig.Tick(command.Aim, dt);
            Occluder.Tick(mainCamera.transform.position, _playerView.transform.position + Vector3.up);

            foreach (KeyValuePair<AiAgent, EnemyView> e in _enemies) e.Value.SyncToCore();
            using (AiTime.Auto()) Session.Director.Tick(dt);
            using (ArrivalTime.Auto())
                foreach (AiAgent agent in Session.Director.Agents)
                    if (!_enemies.ContainsKey(agent)) _enemies[agent] = EnemyView.Create(views, agent, transform);
            foreach (AiEvent e in Session.Director.Events)
                if (e.Kind == AiEventKind.Teleported && e.Agent != null && _enemies.TryGetValue(e.Agent, out EnemyView moved)) moved.Warp(e.Position.ToUnity());
            foreach (TelegraphRequest t in Session.Director.Telegraphs) _effects.ShowTelegraph(t);
            using (AttackTime.Auto()) Session.EnemyAttacks.Tick();
            Zone?.Tick(_playerView.transform.position);
            Session.TickSystems(dt);
            using (EnemyTime.Auto()) SyncEnemyViews(dt);
            _effects.Surface = _bossEffects.Surface;
            _effects.Tick(dt);
            _classEffects.Tick(dt);
            _bossEffects.Tick(Zone);
            _vision.Tick(dt);
            Feedback.Tick(dt);
            _audio.Tick(dt, false, Zone);

            Interactable near = Nearest();
            LightBrazier(command, dt);
            ui.Hud.Prompt = _lighting != null ? "Stand still: lighting the brazier" : near == null || ui.OpenCount > 0 ? null : "[" + _input.KeyName("interact") + "] " + near.Prompt(Session.Db) + (IsWay(near) && WhyClosed(near) != null ? " (closed)" : "");
            ui.Hud.Overlay.ShowAllLabels = _input.Held("show_labels");
            if (_input.Pressed("interact") && !PickUpNearest() && near != null) Use(near);
            if (!Session.Player.IsAlive && ui.Find<DeathScreen>() == null) { ui.CloseAll(); ui.Open(new DeathScreen()); }
            if (_afterTalk != null && !Session.Dialogue.IsActive) AfterTalk();
            if (_meeting != null && !Session.Dialogue.IsActive) AfterMeeting();
            if (_ending && !Session.Dialogue.IsActive) { AfterEnding(); return; }
            if (!testLevel && ui.OpenCount == 0) TellStory();
            if (_awakening != null) EndAwakening(dt);
            if (Session.PendingRewards.Count > 0 && ui.OpenCount == 0) ui.Open(new RewardScreen());
            if ((_autosaveIn -= dt) <= 0) using (SaveTime.Auto()) SaveNow();
            using (UiTime.Auto()) ui.Tick();
        }

        private void OnDestroy()
        {
            _itemDropped?.Dispose();
            _levelUp?.Dispose();
            Feedback?.Dispose();
            _audio?.Dispose();
            _effects?.Dispose();
            _vision?.Dispose();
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
            _loot.Add(LootView.Create(e.Item, ItemClass(e.Item), Session.Catalog.DisplayName(e.Item), e.Position.ToUnity(), _loot.Count, views, _effects.Beams.Light, transform));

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
            if (!Session.Items.TryPickUp(item, Session.Bus, Session.Player)) { ui.Say("The inventory is full"); return false; }
            best.Taken = true;
            _loot.Remove(best);
            Destroy(best.gameObject);
            return true;
        }

        // D141: a left click on an interactable walks to it and uses it instead of firing slot 1. Moving by hand cancels.
        private void ClickToInteract(ref PlayerCommand command, float dt)
        {
            if (ui.Held != null && _input.Pressed("rite_slot_1") && !ui.PointerOverWindow) { ui.DropHeld(); _clickSpent = true; }
            if (_input.Pressed("rite_slot_1") && !ui.PointerOverUi)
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
                case SkillUseResult.NotEnoughWill: ui.Say("Not enough Will"); ui.Hud.FlashWill(); break;
                case SkillUseResult.NotEnoughSanity: ui.Say("Not enough Sanity"); break;
                case SkillUseResult.Reloading: ui.Say("Reloading"); break;
                case SkillUseResult.WeaponRequirement: ui.Say("Wrong weapon for this Rite"); break;
            }
        }

        // ------------------------------------------------------------------ people and things

        private Interactable Nearest()
        {
            Interactable best = null;
            float bestDistance = float.MaxValue;
            foreach (Interactable i in _interactables)
            {
                float d = Vector3.Distance(i.transform.position, _playerView.transform.position);
                if (!i.Idle && d <= i.Range && d < bestDistance) { best = i; bestDistance = d; }
            }
            return best;
        }

        /// <summary>Uses a person or thing in reach.</summary>
        public void Use(Interactable target)
        {
            if (!IsWay(target) || WhyClosed(target) == null) _audio.Used(target.Kind);
            else Ui.Sound?.Invoke("sfx_ui_error");
            switch (target.Kind)
            {
                case InteractKind.Stash: ui.Open(new StashScreen()); break;
                case InteractKind.Lore: ui.Open(new LoreScreen(Session.Db.LorePickups.Get(target.Id))); break;
                case InteractKind.Waypoint:
                    if (Session.World.DiscoverWaypoint(target.Id)) ui.Say("Waystone found");
                    else Session.World.TryTravelToWaypoint(target.Id);
                    ui.Open(new WaypointScreen(target.Id));
                    break;
                case InteractKind.Haven:
                    ui.Say(Session.World.LightHaven(target.Id) ? "The lamp is lit. Nothing comes near it." : "The lamp burns steadily");
                    break;
                case InteractKind.Chest:
                    Session.OpenContainer(target.Id, target.Label, Session.AreaLevelAt(target.transform.position.ToCore()), ZoneRuntime.Beside(target.transform.position).ToCore());
                    Remove(target);
                    break;
                case InteractKind.QuestItem:
                    if (Session.TakeQuestItem(target.Id)) Remove(target);
                    else ui.Say("The inventory is full");
                    break;
                case InteractKind.Exit: Travel(target.Id); break;
                case InteractKind.Artifact: TouchArtifact(target); break;
                case InteractKind.Brazier: _lighting = target; _lightLeft = (float)((IBrazierFight)Session.Boss.Behaviour).BrazierLightSeconds; break;
                case InteractKind.Stairs when WhyClosed(target) != null: ui.Say(WhyClosed(target)); break;
                case InteractKind.Stairs: Jump(Session.OtherEnd(Zone.Zone.Stairs[int.Parse(target.Id)]).ToUnity()); break;
                case InteractKind.Meeting:
                    QuestMeeting meeting = Session.MeetingAt(target.Label);
                    if (meeting == null || !Session.StartMeeting(meeting)) break;
                    _meeting = target;
                    ui.Open(new DialogueScreen(true));
                    break;
                case InteractKind.Npc:
                    _afterTalk = target.Id;
                    if (Session.Dialogue.TryTalkTo(target.Id)) ui.Open(new DialogueScreen(testLevel || Session.World.IsInTown));
                    else AfterTalk(true);
                    break;
            }
        }

        // ------------------------------------------------------------------ the opening

        private Awakening _awakening;
        private Hints _hints;
        private AsyncOperation _nextScene;

        /// <summary>True while the museum changes.</summary>
        public bool IsAwakening => _awakening != null;

        private void PlayScene(string scene)
        {
            if (Session.Dialogue.TryStartScene(scene)) ui.Open(new DialogueScreen(true));
        }

        private void DropFirstWeapon()
        {
            Vector3 at = Zone?.Dying != null ? ZoneRuntime.Beside(Zone.Dying.transform.position) : _playerView.transform.position;
            Session.DropFirstWeapon(at.ToCore());
        }

        // The rules change at once and are saved; the picture follows. The whole museum loads behind the light.
        private void TouchArtifact(Interactable artifact)
        {
            Session.Quests.SetFlag(GameSession.AwakenedFlag);
            ui.CloseAll();
            _awakening = new Awakening(ui, _particles, _audio, artifact.transform.position, ui.Settings.Accessibility.ReduceFlashing, false, transform);
            Session.World.PlaceIn(GameSession.MuseumZone);
            SaveNow();
            Awakening.ArriveAt = _playerView.transform.position;
            Next = new GameLaunch { ClassId = Session.Player.ClassId, SaveId = _saveId, Save = Session.Save() };
            _nextScene = SceneManager.LoadSceneAsync(ZoneRuntime.ScenePath(GameSession.MuseumZone));
            _nextScene.allowSceneActivation = false;
        }

        // Nothing else moves while the light grows.
        private void TickAwakening(float dt)
        {
            _playerView.Move(Vector3.zero, dt);
            CameraRig.Tick(_playerView.transform.position, dt);
            _awakening.Tick(dt);
            _effects.Tick(dt);
            _audio.Tick(dt, false, null);
            ui.Tick();
            if (_awakening.Finished) _nextScene.allowSceneActivation = true;
        }

        private void EndAwakening(float dt)
        {
            _awakening.Tick(dt);
            if (!_awakening.Finished) return;
            _awakening.End();
            _awakening = null;
            PlayScene("intro_awakening");
        }

        // What the last boss says before he fights, and the end of the act at the stair.
        private void TellStory()
        {
            bool fleeing = Session.EndingDue;
            if (fleeing && !_fleeing) ui.Say("The sea is coming back. Follow the lamps to the stair.");
            _fleeing = fleeing;
            _ending = Session.TryEnding();
            if (_ending || Session.TalkBeforeFight()) ui.Open(new DialogueScreen(true));
        }

        // The act is over; the story goes on in town.
        private void AfterEnding()
        {
            _ending = false;
            if (!HasScene(HomeZone)) return;
            Session.World.PlaceIn(HomeZone);
            LoadZone();
        }

        // Takes a moment of standing still; moving, dodging or a Rite breaks it off.
        private void LightBrazier(in PlayerCommand command, float dt)
        {
            if (_lighting == null) return;
            var fight = Session.Boss?.Behaviour as IBrazierFight;
            if (fight == null || _lighting.Idle || Vector3.Distance(_lighting.transform.position, _playerView.transform.position) > _lighting.Range + 0.5f || command.Move.sqrMagnitude > 0.01f || command.Dodge || command.RiteSlot >= 0 || !Session.Player.IsAlive) { _lighting = null; return; }
            if ((_lightLeft -= dt) > 0) return;
            fight.LightBrazier(int.Parse(_lighting.Id));
            _lighting = null;
        }

        private void Remove(Interactable used)
        {
            _interactables.Remove(used);
            Destroy(used.gameObject);
        }

        // The conversation is over: they gave the thing away, or they fight for it.
        private void AfterMeeting()
        {
            Vector3 at = _meeting.transform.position;
            QuestMeeting meeting = null;
            foreach (QuestMeeting m in GameSession.AllMeetings) if (m.MarkerId == _meeting.Label) meeting = m;
            Remove(_meeting);
            _meeting = null;
            Session.EndMeeting(meeting, at.ToCore(), out bool handedOver);
            if (!handedOver) _interactables.Add(Zone.Lay(meeting.ItemId, at));
        }

        private static bool _byWaystone;

        private void OnBroke(Breakage what, Vector3 at)
        {
            _audio.Broke(what, at);
            bool crate = what == Breakage.Crate;
            Color of = crate ? new Color(0.42f, 0.3f, 0.18f) : new Color(0.6f, 0.56f, 0.48f);
            _particles.Burst(Stuff.Dust, at + Vector3.up * 0.3f, what == Breakage.CrackHit ? 5 : 12, radius: 0.4f);
            _particles.Burst(Stuff.Shards, at + Vector3.up * 0.4f, what == Breakage.CrackHit ? 5 : 14, radius: 0.3f, tint: of);
            if (what == Breakage.CrackClosed) ui.Say("The rat nest is closed");
        }

        private void Jump(Vector3 to)
        {
            _playerView.Warp(to);
            CameraRig.Cut();
        }

        public bool TravelTo(string waypoint)
        {
            ZoneDef zone = Session.World.WaypointZone(waypoint);
            if (!HasScene(zone.Id)) return false;
            bool here = zone.Id == Session.World.CurrentZone;
            if (!Session.World.TryTravelToWaypoint(waypoint)) return false;
            if (here) { Jump(Arrival()); _audio.Travelled(); }
            else { _byWaystone = true; LoadZone(); }
            return true;
        }

        private void LoadZone()
        {
            SaveNow();
            ui.CloseAll();
            Load(new GameLaunch { ClassId = Session.Player.ClassId, SaveId = _saveId, Save = Session.Save() }, Session.Db);
        }

        /// <summary>Walks through an exit of this zone into the next one.</summary>
        public bool Travel(string zone)
        {
            string shut = Session.World.WhyClosed(Session.World.CurrentZone, zone);
            if (shut != null) { ui.Say(shut); return false; }
            if (!HasScene(zone)) { ui.Say("The road ends here for now."); return false; }
            Session.World.TryEnterZone(zone);
            LoadZone();
            return true;
        }

        // Where the player appears: beside the checkpoint, because a waystone or lamp stands on the spot itself.
        private Vector3 Arrival()
        {
            Vector3 at = Session.CheckpointPosition().ToUnity();
            string kind = Session.World.Checkpoint?.Kind;
            return kind == "waypoint" || kind == "haven" ? ZoneRuntime.Beside(at) : at;
        }

        // The shopkeeper opens the shop when the talking is done.
        private void AfterTalk(bool nothingSaid = false)
        {
            string npc = _afterTalk;
            _afterTalk = null;
            if (Zone?.Dying != null && Zone.Dying.Id == npc && Session.Quests.HasFlag(GameSession.WatchmanFlag))
            {
                Zone.Dying.Idle = true;
                if (Session.IsFirstWeaponWaiting) DropFirstWeapon();
                return;
            }
            // Who has just closed one matter and has another goes on talking.
            if (!nothingSaid)
                foreach (QuestDef q in Session.Db.Quests)
                    if (q.Type == "main" && q.Giver == npc && Session.Quests.CanStart(q.Id) && Session.Dialogue.TryTalkTo(npc))
                    {
                        ui.Open(new DialogueScreen(Session.World.IsInTown));
                        return;
                    }
            if (npc != Session.Shop.Vendor.Npc && !Session.Shop.Vendor.AlsoAt.Contains(npc))
            {
                if (nothingSaid) ui.Say(Session.Db.Npcs.Get(npc).Name + " has nothing to say yet");
                return;
            }
            ui.Open(new VendorScreen());
            // One of the shopkeeper's lines, without holding up the trade.
            if (!Session.Dialogue.TryPlayTrigger("shop_open", npc)) return;
            ui.Say(Session.Dialogue.Text);
            Session.Dialogue.Cancel();
        }

        public void DropItem(ItemInstance item) => Session.Bus.Publish(new OnItemDropped(item, Session.Player.Position, "player"));

        // ------------------------------------------------------------------ saving and leaving

        /// <summary>Writes the character to disk when it has a file.</summary>
        public void SaveNow()
        {
            _autosaveIn = AutosaveSeconds;
            if (_saveId == null || !Session.Player.IsAlive) return;
            ui.PutBack();
            Saves.Write(_saveId, Session.Save());
        }

        public void SaveAndQuit(bool toDesktop)
        {
            _saveId = _saveId ?? SaveStore.NewId();
            if (!Session.Player.IsAlive) Session.Respawn(true);
            SaveNow();
            ui.CloseAll();
            if (toDesktop) MenuBootstrap.Quit();
            else SceneManager.LoadScene(MenuBootstrap.SceneName);
        }

        public void Play(GameLaunch launch)
        {
            ui.CloseAll();
            Next = launch;
            if (testLevel) SceneManager.LoadScene(SceneManager.GetActiveScene().name);
            else Load(launch, Session.Db);
        }

        public void ApplySettings() => GameFiles.ApplySettings();

        private string ItemClass(ItemInstance item) => item.Kind == ItemKind.Equipment ? Session.Catalog.GetBase(item).ItemClass : null;

        private void ApplyFeel()
        {
            AccessibilitySettings a = ui.Settings.Accessibility;
            CameraRig.ShakeIntensity = (float)a.ScreenShakeIntensity;
            Session.Player.SanitySystem.ReduceFlashing = a.ReduceFlashing;
            Session.Player.SanitySystem.DistortionIntensity = a.DistortionIntensity;
            _particles.Gentle = a.ReduceFlashing;
            Shader.SetGlobalFloat("_HueJitter", a.DistortionIntensity < 0.25 ? 0 : 1);
        }

        /// <summary>Wakes the dead player at the start.</summary>
        public void Respawn()
        {
            if (!Session.Respawn()) return;
            _playerView.Warp(testLevel ? playerStart.position : Arrival());
            CameraRig.Cut();
            ui.Say(testLevel ? "You wake where you began." : "You wake. Something let you go.");
        }
    }
}
