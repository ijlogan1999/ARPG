using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Items;
using DrownedStar.Core.Save;
using DrownedStar.Game.Animation;
using DrownedStar.Game.Audio;
using DrownedStar.Game.Player;
using DrownedStar.Game.UI;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace DrownedStar.Game
{
    /// <summary>The main menu scene: the three callings stand on a pier; the one that is looked at stands in the light.</summary>
    public sealed class MenuBootstrap : MonoBehaviour, IUiHost
    {
        /// <summary>Name of the menu scene.</summary>
        public const string SceneName = "MainMenu";

        [SerializeField] private ViewCatalog views;
        [SerializeField] private GameUi ui;
        [SerializeField] private Camera menuCamera;
        [SerializeField] private Transform[] stands = new Transform[0];
        [SerializeField] private Light[] lamps = new Light[0];
        [SerializeField] private float lampCandela = 9000;

        private readonly List<ActorAnimator> _figures = new List<ActorAnimator>();
        private GameInput _input;
        private SoundPlayer _sounds;
        private MusicDirector _music;

        /// <summary>The menu's UI.</summary>
        public GameUi Menu => ui;
        public GameDatabase Db { get; private set; }
        public SaveStore Saves => GameFiles.Store;
        public Camera WorldCamera => menuCamera;
        public bool IsTestLevel => false;
        public Vector3 PlayerFacing => Vector3.forward;
        public IReadOnlyList<World.Interactable> Ways { get; } = new List<World.Interactable>();
        public string WhyClosed(World.Interactable way) => null;

        private void Start()
        {
            try { Db = GameDatabase.LoadFromDirectory(Application.dataPath + "/Data"); }
            catch (DataLoadException ex) { Debug.LogError(ex.Message); enabled = false; return; }
            SettingsSave settings = GameFiles.Settings(Db);
            _input = new GameInput(Db.KeybindsData, settings);
            for (int i = 0; i < stands.Length && i < Db.ClassesData.Classes.Count; i++)
            {
                string id = Db.ClassesData.Classes[i].Id;
                GameObject go = Instantiate(views.ClassPrefab(id), stands[i].position, stands[i].rotation, stands[i]);
                _figures.Add(new ActorAnimator(go.GetComponent<Animator>(), views.Clips, Player.PlayerView.SetsOf(go, id)));
            }
            _sounds = new SoundPlayer(Db.SoundsData, views.Sounds, settings.Audio, transform);
            _music = new MusicDirector(_sounds, Db.SoundsData.Music);
            Ui.Sound = id => _sounds.Play(id);
            ui.Bind(this, null, settings, _input);
            ui.Open(new MainMenuScreen());
            GameFiles.ApplySettings();
        }

        private void Update()
        {
            if (Db == null) return;
            foreach (ActorAnimator a in _figures) a.Tick(Vector3.zero, default, Time.deltaTime, false);
            string looked = ui.Find<CreationScreen>()?.ClassId;
            for (int i = 0; i < lamps.Length && i < Db.ClassesData.Classes.Count; i++)
            {
                float want = looked == null ? 0.7f : looked == Db.ClassesData.Classes[i].Id ? 1 : 0.08f;
                lamps[i].intensity = Mathf.MoveTowards(lamps[i].intensity, want * lampCandela, lampCandela * 3 * Time.deltaTime);
            }
            _music.Steady(new[] { Db.SoundsData.Music.Menu });
            _music.Tick(Time.unscaledDeltaTime);
            _sounds.Tick(Time.unscaledDeltaTime);
            ui.Tick();
        }

        private void OnDestroy()
        {
            foreach (ActorAnimator a in _figures) a.Dispose();
            _input?.Dispose();
            Ui.Sound = null;
        }

        public void DropItem(ItemInstance item) { }
        public bool TravelTo(string waypointId) => false;
        public void Respawn() { }
        public void ApplySettings() => GameFiles.ApplySettings();

        public void SaveAndQuit(bool toDesktop) => Quit();

        /// <summary>Ends the program (or play mode).</summary>
        public static void Quit()
        {
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }

        public void Play(GameLaunch launch)
        {
            GameBootstrap.Load(launch, Db);
        }
    }
}
