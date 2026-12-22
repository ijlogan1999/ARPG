using System.Collections;
using System.Collections.Generic;
using System.IO;
using DrownedStar.Core.AI;
using DrownedStar.Game;
using DrownedStar.Game.AI;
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
        protected virtual (string, int)? Start => null;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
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

            yield return SceneManager.LoadSceneAsync("Greybox");
            yield return null;
            _game = Object.FindFirstObjectByType<GameBootstrap>();
            _camera = Camera.main;
            _screen = new RenderTexture(1920, 1080, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var document = _game.Hud.GetComponent<UIDocument>();
            _panel = document.panelSettings;
            _panel.clearColor = false;
            yield return Frames(5);
        }

        [TearDown]
        public void TearDown()
        {
            GameBootstrap.Next = null;
            Time.captureDeltaTime = 0;
            Time.timeScale = 1;
            if (_panel != null) _panel.targetTexture = null;
            if (_camera != null) _camera.targetTexture = null;
            if (_keyboard != null) InputSystem.RemoveDevice(_keyboard);
            if (_mouse != null) InputSystem.RemoveDevice(_mouse);
            InputSystem.settings.backgroundBehavior = _background;
            InputSystem.settings.editorInputBehaviorInPlayMode = _editorInput;
        }

        // A real mouse click on the panel button with this text.
        protected IEnumerator Click(string text)
        {
            VisualElement root = _game.Hud.GetComponent<UIDocument>().rootVisualElement;
            Button button = root.Query<Button>().Where(b => b.text == text).First();
            Assert.IsNotNull(button, "no button '" + text + "'");
            Rect panel = root.panel.visualTree.worldBound;
            Vector2 at = button.worldBound.center;
            var position = new Vector2(at.x / panel.width * Screen.width, (1 - at.y / panel.height) * Screen.height);
            InputSystem.QueueStateEvent(_mouse, new MouseState { position = position });
            yield return Frames(2);
            InputSystem.QueueStateEvent(_mouse, new MouseState { position = position }.WithButton(MouseButton.Left));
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

        protected IEnumerator Capture(string name)
        {
            // Not WaitForEndOfFrame: it never fires in batch mode.
            _camera.targetTexture = _screen;
            _panel.targetTexture = _screen;
            yield return Frames(3);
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

        protected static IEnumerator Frames(int n)
        {
            for (int i = 0; i < n; i++) yield return null;
        }

        protected static Vector3 Flat(Vector3 v) => new Vector3(v.x, 0, v.z);
    }
}
