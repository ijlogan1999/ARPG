using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Quests;
using DrownedStar.Game;
using DrownedStar.Game.AI;
using DrownedStar.Game.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using UnityEngine.UIElements;
using MouseButton = UnityEngine.InputSystem.LowLevel.MouseButton;

namespace DrownedStar.Tests
{
    /// <summary>Loads the grey-box scene and drives it with a virtual keyboard and mouse.</summary>
    public abstract class PlaySceneTest
    {
        protected const float Step = 1 / 60f;
        protected Keyboard _keyboard;
        protected Mouse _mouse;
        protected GameBootstrap _game;
        protected Camera _camera;
        protected RenderTexture _screen;
        protected PanelSettings _panel;
        protected InputSettings.BackgroundBehavior _background;
        protected InputSettings.EditorInputBehaviorInPlayMode _editorInput;

        /// <summary>Class and level to start with, or null for the scene's own.</summary>
        protected virtual GameLaunch Start => null;

        /// <summary>Scene to play.</summary>
        protected virtual string SceneName => "Greybox";

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            string saves = Path.GetFullPath("Logs/test_saves"); // never the player's own, and empty for every test
            if (Directory.Exists(saves)) Directory.Delete(saves, true);
            GameFiles.UseFolder(saves);
            GameBootstrap.Next = Start;
            Time.captureDeltaTime = Step;
            InputSettings settings = InputSystem.settings;
            _background = settings.backgroundBehavior;
            _editorInput = settings.editorInputBehaviorInPlayMode;
            settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            settings.editorInputBehaviorInPlayMode = InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
            _keyboard = InputSystem.AddDevice<Keyboard>();
            _mouse = InputSystem.AddDevice<Mouse>();
            _keyboard.MakeCurrent();
            _mouse.MakeCurrent();

            yield return SceneManager.LoadSceneAsync(SceneName);
            yield return null;
            _game = Object.FindFirstObjectByType<GameBootstrap>();
            _screen = new RenderTexture(1920, 1080, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            Use(_game.Screens);
            _panel.clearColor = false;
            yield return Frames(5);
        }

        [TearDown]
        public void TearDown()
        {
            GameBootstrap.Next = null;
            GameFiles.UseFolder(null);
            Time.captureDeltaTime = 0;
            Time.timeScale = 1;
            if (_panel != null) _panel.targetTexture = null;
            if (_camera != null) _camera.targetTexture = null;
            if (_keyboard != null) InputSystem.RemoveDevice(_keyboard);
            if (_mouse != null) InputSystem.RemoveDevice(_mouse);
            InputSystem.settings.backgroundBehavior = _background;
            InputSystem.settings.editorInputBehaviorInPlayMode = _editorInput;
        }

        private GameUi _ui;
        protected VisualElement Root => _ui.GetComponent<UIDocument>().rootVisualElement;

        // Points clicks and pictures at the UI and camera of the scene that is loaded now.
        protected void Use(GameUi ui)
        {
            _ui = ui;
            _camera = Camera.main;
            _panel = ui.GetComponent<UIDocument>().panelSettings;
        }

        // A real mouse click on the button with this text.
        protected IEnumerator Click(string text)
        {
            Button button = Root.Query<Button>().Where(b => b.text == text).First();
            Assert.IsNotNull(button, "no button '" + text + "'");
            return Click(button);
        }

        // A real mouse click on the middle of an element.
        protected IEnumerator Click(VisualElement target, MouseButton with = MouseButton.Left)
        {
            Rect panel = Root.panel.visualTree.worldBound;
            Vector2 at = target.worldBound.center;
            var position = new Vector2(at.x / panel.width * Screen.width, (1 - at.y / panel.height) * Screen.height);
            InputSystem.QueueStateEvent(_mouse, new MouseState { position = position });
            yield return Frames(2);
            InputSystem.QueueStateEvent(_mouse, new MouseState { position = position }.WithButton(with));
            yield return Frames(2);
            InputSystem.QueueStateEvent(_mouse, new MouseState { position = position });
            yield return Frames(3);
        }

        protected void Send(Vector3 worldMove, bool cast, Vector3? aim = null, bool second = false)
        {
            Vector3 local = Quaternion.Euler(0, -45, 0) * Flat(worldMove).normalized;
            var keys = new List<Key>();
            if (local.z > 0.38f) keys.Add(Key.W);
            if (local.z < -0.38f) keys.Add(Key.S);
            if (local.x > 0.38f) keys.Add(Key.D);
            if (local.x < -0.38f) keys.Add(Key.A);
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(keys.ToArray()));
            var mouse = new MouseState { position = aim.HasValue ? (Vector2)_camera.WorldToScreenPoint(aim.Value) : _mouse.position.ReadValue() };
            if (cast) mouse = mouse.WithButton(second ? MouseButton.Right : MouseButton.Left);
            InputSystem.QueueStateEvent(_mouse, mouse);
        }

        protected EnemyView Nearest(Transform body)
        {
            EnemyView best = null;
            float bestDistance = float.MaxValue;
            foreach (KeyValuePair<AiAgent, EnemyView> e in _game.Enemies)
            {
                if (!e.Key.Monster.IsAlive) continue;
                float d = Flat(e.Value.transform.position - body.position).magnitude;
                if (d < bestDistance) { best = e.Value; bestDistance = d; }
            }
            return best;
        }

        protected IEnumerator Capture(string name, string hover = null)
        {
            // Not WaitForEndOfFrame: it never fires in batch mode.
            _camera.targetTexture = _screen;
            _panel.targetTexture = _screen;
            yield return Frames(3);
            if (hover != null)
            {
                // The panel has the picture's size now, so the mouse must move to where the element is.
                Vector2 at = Root.Q(hover).worldBound.center;
                Rect panel = Root.panel.visualTree.worldBound;
                InputSystem.QueueStateEvent(_mouse, new MouseState { position = new Vector2(at.x / panel.width * _screen.width, Screen.height - at.y / panel.height * _screen.height) });
                yield return Frames(6);
            }
            Directory.CreateDirectory("Logs/previews");
            RenderTexture.active = _screen;
            var tex = new Texture2D(_screen.width, _screen.height, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, _screen.width, _screen.height), 0, 0);
            RenderTexture.active = null;
            File.WriteAllBytes("Logs/previews/greybox_" + name + ".png", tex.EncodeToPNG());
            Object.Destroy(tex);
            _camera.targetTexture = null;
            _panel.targetTexture = null;
            yield return Frames(3); // lets the panel lay out for the screen again
        }

        // Clicks through a running conversation, always taking the first answer.
        protected IEnumerator SkipTalk()
        {
            for (int i = 0; i < 60 && _ui.Find<DialogueScreen>() != null; i++)
            {
                if (_game.Session.Dialogue.IsActive && _game.Session.Dialogue.Choices.Count > 0) _game.Session.Dialogue.Choose(0);
                else if (_game.Session.Dialogue.IsActive) _game.Session.Dialogue.Advance();
                yield return Frames(2);
            }
        }

        // Starts a quest, after finishing what it requires.
        protected void Begin(string quest)
        {
            QuestSystem q = _game.Session.Quests;
            var def = _game.Session.Db.Quests.Get(quest);
            foreach (string before in def.RequiresComplete.Concat(def.RequiresActive))
            {
                if (q.GetState(before) == QuestState.Complete) continue;
                Begin(before);
                foreach (var o in _game.Session.Db.Quests.Get(before).Objectives) q.CompleteObjective(o.Id);
                q.TryTurnIn(before);
            }
            q.TryStart(quest);
            Assert.AreEqual(QuestState.Active, q.GetState(quest));
            while (_game.Session.PendingRewards.Count > 0) _game.Session.ChooseReward(_game.Session.PendingRewards[0].Options[0].InstanceId);
        }

        // Loads the zone again with the character as it is now.
        protected IEnumerator Reload()
        {
            GameBootstrap.Load(new GameLaunch { ClassId = _game.Session.Player.ClassId, Save = _game.Session.Save(), FixedSeed = true }, _game.Session.Db);
            yield return Frames(10);
            _game = Object.FindFirstObjectByType<GameBootstrap>();
            Use(_game.Screens);
            _panel.clearColor = false;
            yield return Frames(3);
        }

        protected static IEnumerator Frames(int n)
        {
            for (int i = 0; i < n; i++) yield return null;
        }

        protected static Vector3 Flat(Vector3 v) => new Vector3(v.x, 0, v.z);
    }
}
