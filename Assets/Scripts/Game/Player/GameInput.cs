using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using UnityEngine;
using UnityEngine.InputSystem;

namespace DrownedStar.Game.Player
{
    /// <summary>Input System actions built from keybinds.json (ids such as <c>dodge</c>, <c>rite_slot_1</c>).</summary>
    public sealed class GameInput : IDisposable
    {
        private readonly Dictionary<string, InputAction> _actions = new Dictionary<string, InputAction>();
        private readonly InputActionMap _map = new InputActionMap("gameplay");
        private readonly string[] _riteActions = new string[Core.Skills.RitePanel.SlotCount];

        /// <summary>Creates and enables one button action per plain binding (modifier chords are skipped for now).</summary>
        public GameInput(KeybindsFile keybinds)
        {
            foreach (KeybindActionDef def in keybinds.Actions)
            {
                if (def.Primary.Contains("+<")) continue;
                InputAction action = _map.AddAction(def.Id, InputActionType.Button, def.Primary);
                if (!string.IsNullOrEmpty(def.Secondary)) action.AddBinding(def.Secondary);
                _actions[def.Id] = action;
                if (def.RiteSlot.HasValue) _riteActions[def.RiteSlot.Value - 1] = def.Id;
            }
            _map.Enable();
        }

        /// <summary>True on the frame the action is pressed.</summary>
        public bool Pressed(string id) => _actions[id].WasPressedThisFrame();

        /// <summary>True while the action is held.</summary>
        public bool Held(string id) => _actions[id].IsPressed();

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
                RiteSlot = pointerOverUi ? -1 : HeldRite(),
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

        private int HeldRite()
        {
            for (int i = 0; i < _riteActions.Length; i++) if (_riteActions[i] != null && Held(_riteActions[i])) return i;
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
            _map.Disable();
            _map.Dispose();
        }
    }
}
