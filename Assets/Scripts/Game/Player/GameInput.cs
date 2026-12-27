using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Save;
using UnityEngine;
using UnityEngine.InputSystem;

namespace DrownedStar.Game.Player
{
    /// <summary>Input System actions built from keybinds.json (ids such as <c>dodge</c>, <c>rite_slot_1</c>) and the player's own keys.</summary>
    public sealed class GameInput : IDisposable
    {
        private readonly Dictionary<string, InputAction> _actions = new Dictionary<string, InputAction>();
        private readonly Dictionary<string, InputAction> _chords = new Dictionary<string, InputAction>();
        private readonly Dictionary<string, string> _names = new Dictionary<string, string>();
        private readonly InputActionMap _map = new InputActionMap("gameplay");
        private readonly string[] _riteActions = new string[Core.Skills.RitePanel.SlotCount];
        private InputActionRebindingExtensions.RebindingOperation _rebind;

        /// <summary>Creates and enables one button action per binding. Two keys held together (Ctrl+H) work, but cannot be changed.</summary>
        public GameInput(KeybindsFile keybinds, SettingsSave settings)
        {
            foreach (KeybindActionDef def in keybinds.Actions)
            {
                int plus = def.Primary.IndexOf("+<", StringComparison.Ordinal);
                if (plus > 0)
                {
                    InputAction both = _map.AddAction(def.Id, InputActionType.Button);
                    both.AddCompositeBinding("ButtonWithOneModifier").With("Modifier", def.Primary.Substring(0, plus)).With("Button", def.Primary.Substring(plus + 1));
                    _chords[def.Id] = both;
                    continue;
                }
                InputAction action = _map.AddAction(def.Id, InputActionType.Button, def.Primary);
                action.AddBinding(def.Secondary ?? "");
                _actions[def.Id] = action;
                _names[def.Id] = def.Name;
                if (def.RiteSlot.HasValue) _riteActions[def.RiteSlot.Value - 1] = def.Id;
            }
            Apply(settings);
            _map.Enable();
        }

        /// <summary>Uses the keys of the settings.</summary>
        public void Apply(SettingsSave settings)
        {
            foreach (KeyValuePair<string, InputAction> a in _actions)
            {
                if (!settings.Keybinds.TryGetValue(a.Key, out KeybindSetting k)) continue;
                a.Value.ApplyBindingOverride(0, k.Primary ?? "");
                a.Value.ApplyBindingOverride(1, k.Secondary ?? "");
            }
        }

        /// <summary>True when the action exists as a single key.</summary>
        public bool Has(string id) => _actions.ContainsKey(id);

        /// <summary>True on the frame the action is pressed.</summary>
        public bool Pressed(string id) => (_chords.TryGetValue(id, out InputAction both) ? both : _actions[id]).WasPressedThisFrame();

        /// <summary>True while the action is held.</summary>
        public bool Held(string id) => _actions[id].IsPressed();

        /// <summary>Short name of the key of an action.</summary>
        public string KeyName(string id)
        {
            if (_chords.TryGetValue(id, out InputAction both)) return Readable(both.bindings[1].effectivePath) + " + " + Readable(both.bindings[2].effectivePath);
            string path = _actions[id].bindings[0].effectivePath;
            switch (path)
            {
                case "": return "–";
                case "<Mouse>/leftButton": return "LMB";
                case "<Mouse>/rightButton": return "RMB";
                case "<Mouse>/middleButton": return "MMB";
                case "<Keyboard>/escape": return "Esc";
                default: return Readable(path);
            }
        }

        // The package builds its description of the whole keyboard for every name, so each path is asked for only once.
        private static readonly Dictionary<string, string> ReadablePaths = new Dictionary<string, string>();

        private static string Readable(string path)
        {
            if (!ReadablePaths.TryGetValue(path, out string name))
                ReadablePaths[path] = name = InputControlPath.ToHumanReadableString(path, InputControlPath.HumanReadableStringOptions.OmitDevice);
            return name;
        }

        // ------------------------------------------------------------------ rebinding

        /// <summary>True while a new key is awaited.</summary>
        public bool IsRebinding => _rebind != null;

        /// <summary>
        /// Waits for a key and gives it to the action. When another action had it, the two swap keys and
        /// <paramref name="done"/> gets that action's name; otherwise null.
        /// </summary>
        public void Rebind(string id, SettingsSave settings, Action<string> done)
        {
            CancelRebind();
            _map.Disable();
            string old = _actions[id].bindings[0].effectivePath;
            void Finish(string swapped)
            {
                _rebind.Dispose();
                _rebind = null;
                _map.Enable();
                done(swapped);
            }
            _rebind = _actions[id].PerformInteractiveRebinding(0)
                .WithControlsExcluding("<Mouse>/position").WithControlsExcluding("<Mouse>/delta").WithControlsExcluding("<Mouse>/scroll")
                .WithControlsExcluding("<Keyboard>/anyKey").WithControlsExcluding("<Pointer>/press").WithCancelingThrough("<Keyboard>/escape")
                .OnCancel(_ => Finish(null))
                .OnComplete(_ =>
                {
                    string now = _actions[id].bindings[0].effectivePath, swapped = null;
                    foreach (KeyValuePair<string, InputAction> a in _actions)
                    {
                        if (a.Key == id || a.Value.bindings[0].effectivePath != now) continue;
                        Set(settings, a.Key, old);
                        swapped = _names[a.Key];
                    }
                    Set(settings, id, now);
                    Finish(swapped);
                }).Start();
        }

        private void Set(SettingsSave settings, string id, string path)
        {
            if (!settings.Keybinds.TryGetValue(id, out KeybindSetting k)) settings.Keybinds[id] = k = new KeybindSetting { Secondary = _actions[id].bindings[1].effectivePath };
            k.Primary = path;
            _actions[id].ApplyBindingOverride(0, path);
        }

        /// <summary>Stops waiting for a key.</summary>
        public void CancelRebind() => _rebind?.Cancel();

        // ------------------------------------------------------------------ play

        /// <summary>Reads the frame's command. Movement is relative to the camera's yaw.</summary>
        public PlayerCommand Read(Camera camera, Vector3 playerPosition, bool pointerOverUi)
        {
            float x = (Held("move_right") ? 1 : 0) - (Held("move_left") ? 1 : 0);
            float y = (Held("move_up") ? 1 : 0) - (Held("move_down") ? 1 : 0);
            Vector3 move = Quaternion.Euler(0, camera.transform.eulerAngles.y, 0) * new Vector3(x, 0, y);
            return new PlayerCommand
            {
                Move = Vector3.ClampMagnitude(move, 1),
                Aim = CursorOnGround(camera, playerPosition),
                Dodge = Pressed("dodge"),
                RiteSlot = HeldRite(pointerOverUi),
                ClassAction = Pressed("class_action"),
                Tonic = Pressed("tonic_1") ? 0 : Pressed("tonic_2") ? 1 : -1,
            };
        }

        /// <summary>Mouse wheel steps this frame (positive = up).</summary>
        public static float Wheel()
        {
            float y = Mouse.current != null ? Mouse.current.scroll.ReadValue().y : 0;
            return Mathf.Approximately(y, 0) ? 0 : Mathf.Sign(y);
        }

        // Over a window the mouse buttons belong to the window; keys still cast.
        private int HeldRite(bool pointerOverUi)
        {
            for (int i = 0; i < _riteActions.Length; i++)
            {
                string id = _riteActions[i];
                if (id == null || !Held(id)) continue;
                if (pointerOverUi && _actions[id].activeControl?.device is Mouse) continue;
                return i;
            }
            return -1;
        }

        private static Vector3 CursorOnGround(Camera camera, Vector3 playerPosition)
        {
            if (Mouse.current == null) return playerPosition;
            Ray ray = camera.ScreenPointToRay(Mouse.current.position.ReadValue());
            var plane = new Plane(Vector3.up, playerPosition);
            return plane.Raycast(ray, out float distance) ? ray.GetPoint(distance) : playerPosition;
        }

        /// <summary>Disables the actions.</summary>
        public void Dispose()
        {
            _rebind?.Dispose();
            _rebind = null;
            _map.Disable();
            _map.Dispose();
        }
    }
}
