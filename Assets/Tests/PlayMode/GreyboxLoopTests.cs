using System.Collections;
using System.Collections.Generic;
using System.IO;
using DrownedStar.Core.AI;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;
using DrownedStar.Game;
using DrownedStar.Game.AI;
using DrownedStar.Game.Items;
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
    /// <summary>
    /// Milestone A, played with a virtual keyboard and mouse only: move, dodge, get hit, use two Rites, kill AI-driven enemies,
    /// pick up a generated item and equip one. Nothing is granted or killed by the test itself.
    /// </summary>
    public sealed class GreyboxLoopTests
    {
        private const float Step = 1 / 60f;
        private Keyboard _keyboard;
        private Mouse _mouse;
        private GameBootstrap _game;
        private Camera _camera;
        private RenderTexture _screen;
        private PanelSettings _panel;
        private InputSettings.BackgroundBehavior _background;
        private InputSettings.EditorInputBehaviorInPlayMode _editorInput;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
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
            Time.captureDeltaTime = 0;
            if (_panel != null) _panel.targetTexture = null;
            if (_camera != null) _camera.targetTexture = null;
            if (_keyboard != null) InputSystem.RemoveDevice(_keyboard);
            if (_mouse != null) InputSystem.RemoveDevice(_mouse);
            InputSystem.settings.backgroundBehavior = _background;
            InputSystem.settings.editorInputBehaviorInPlayMode = _editorInput;
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator MoveDodgeCastKillLootEquip()
        {
            Assert.IsNotNull(_game.Session, "the session did not start");
            Transform body = _game.PlayerBody.transform;
            var used = new HashSet<string>();
            _game.Actions.Committed += a => used.Add(a.RiteId);
            Assert.Greater(_game.Enemies.Count, 8, "enemies spawned");

            // Move: W is up-screen, which is +X+Z with the camera at yaw 45.
            Vector3 before = body.position;
            for (int i = 0; i < 30; i++) { Send(Vector3.forward + Vector3.right, false); yield return null; }
            Vector3 moved = body.position - before;
            Assert.Greater(moved.x, 0.5f);
            Assert.Greater(moved.z, 0.5f);

            // Face the mouse.
            Send(Vector3.zero, false, body.position + Vector3.right * 5);
            yield return Frames(30);
            Assert.Less(Vector3.Angle(body.forward, Vector3.right), 10, "faces the cursor");

            // Dodge.
            before = body.position;
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(Key.Space));
            yield return null;
            Assert.IsTrue(_game.Session.Player.Dodge.IsRolling, "Space starts a dodge");
            Send(Vector3.zero, false);
            yield return Frames(40);
            Assert.Greater(Vector3.Distance(before, body.position), 1.5f, "the dodge covers ground");

            // Dockhands lie dormant until the player is within 6 m, then chase and hurt a player who stands still.
            double unhurt = Health();
            float start = Time.time;
            while (Time.time - start < 60 && Health() >= unhurt)
            {
                EnemyView near = Nearest(body);
                Vector3 to = Flat(near.transform.position - body.position);
                Send(!near.Agent.Engaged && to.magnitude > 5 ? to : Vector3.zero, false, near.transform.position);
                yield return null;
            }
            Assert.Less(Health(), unhurt, "an enemy attack lands");
            yield return Capture("combat");

            // Fight everything until an item lies on the ground and both Rites were used.
            int deaths = 0;
            bool wasAlive = true;
            start = Time.time;
            while (Time.time - start < 240 && !(_game.GroundLoot.Count > 0 && _game.Session.Kills >= 3 && used.Count >= 2))
            {
                bool alive = _game.Session.Player.IsAlive;
                if (wasAlive && !alive) deaths++;
                wasAlive = alive;
                Fight(body);
                yield return null;
            }
            Debug.Log("[Greybox] t=" + (Time.time - start).ToString("0") + "s kills=" + _game.Session.Kills + " deaths=" + deaths + " rites=" + string.Join(",", used)
                + " drops=" + _game.GroundLoot.Count + " life=" + _game.Session.Player.Life.Current);
            Assert.GreaterOrEqual(used.Count, 2, "two different Rites were used");
            Assert.GreaterOrEqual(_game.Session.Kills, 3, "enemies were killed");
            Assert.Greater(_game.GroundLoot.Count, 0, "an item dropped");

            // Walk to the loot and pick it up with G.
            LootView loot = _game.GroundLoot[0];
            ItemInstance item = loot.Item;
            start = Time.time;
            while (Time.time - start < 60 && Flat(loot.transform.position - body.position).magnitude > 1.5f)
            {
                Send(Flat(loot.transform.position - body.position), false, loot.transform.position);
                yield return null;
            }
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(Key.G));
            yield return Frames(2);
            Send(Vector3.zero, false);
            yield return null;
            Assert.IsNotNull(_game.Session.Items.Inventory.Find(item.InstanceId), "the item is in the inventory");

            // Inventory: click the weapon off and back on in the panel.
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(Key.I));
            yield return null;
            Send(Vector3.zero, false);
            yield return Frames(3);
            Assert.IsTrue(_game.Hud.InventoryOpen, "I opens the inventory");
            Equipment equipment = _game.Session.Items.Equipment;
            ItemInstance weapon = equipment.Get(EquipmentSlot.MainHand);
            Assert.IsNotNull(weapon, "the class starts with a weapon");
            string weaponName = _game.Session.Catalog.DisplayName(weapon);
            yield return Capture("inventory");
            yield return Click("MainHand: " + weaponName);
            Assert.IsNull(equipment.Get(EquipmentSlot.MainHand), "clicking the equipped weapon takes it off");
            yield return Click(weaponName);
            Assert.AreSame(weapon, equipment.Get(EquipmentSlot.MainHand), "clicking it in the grid equips it");
        }

        /// <summary>Real W + D keys and left button held together: steps between shots (D187).</summary>
        [UnityTest, Timeout(600000)]
        public IEnumerator HoldMoveAndFire_StepsBetweenShots()
        {
            Transform body = _game.PlayerBody.transform;
            var shots = new List<Vector3>();
            _game.Actions.Committed += a => shots.Add(body.position);
            for (int i = 0; i < 180; i++) { Send(Vector3.right, true, body.position + Vector3.right * 5); yield return null; }
            Send(Vector3.zero, false);
            Assert.GreaterOrEqual(shots.Count, 4, "keeps firing while move is held");
            for (int i = 1; i < shots.Count; i++) Assert.Greater(Flat(shots[i] - shots[i - 1]).magnitude, 0.5f, "step " + i);
        }

        // A real mouse click on the panel button with this text.
        private IEnumerator Click(string text)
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

        // Keeps about 7 m from the nearest enemy, aims at it and alternates the two Rites.
        private void Fight(Transform body)
        {
            EnemyView target = Nearest(body);
            if (target == null) { Send(Vector3.zero, false); return; }
            Vector3 to = Flat(target.transform.position - body.position);
            Vector3 move = to.magnitude > 8 ? to : to.magnitude < 5 ? Flat(Vector3.zero - body.position).normalized * 0.5f - to.normalized : Vector3.zero;
            bool second = _game.Session.Skills.CooldownRemaining(1) <= 0 && Time.frameCount % 120 < 40;
            Send(move, to.magnitude < 10, target.transform.position, second);
        }

        private void Send(Vector3 worldMove, bool cast, Vector3? aim = null, bool second = false)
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

        private EnemyView Nearest(Transform body)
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

        // Ward absorbs damage before Life.
        private double Health() => _game.Session.Player.Ward.Current + _game.Session.Player.Life.Current;

        private IEnumerator Capture(string name)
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

        private static IEnumerator Frames(int n)
        {
            for (int i = 0; i < n; i++) yield return null;
        }

        private static Vector3 Flat(Vector3 v) => new Vector3(v.x, 0, v.z);
    }
}
