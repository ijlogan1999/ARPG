using UnityEngine;
using UnityEngine.InputSystem;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>What the player wants this frame. Filled from the devices, or by a script while testing.</summary>
    public struct HeroIntent
    {
        public Vector2 Move, Look;
        public bool Run, Roll, Cast, Strike, CloseUp, Keys, Free, Grab;
        /// <summary>Slot number 1..5, 0 for nothing, -1 for everything off, 9 for the whole set.</summary>
        public int Gear;
        public float Zoom;
        /// <summary>Cursor in the picture, 0..1 from the lower left.</summary>
        public Vector2 Pointer;
    }

    /// <summary>Reads keyboard and mouse of the new Input System. No link to the actions of the game.</summary>
    public static class HeroInput
    {
        private static readonly Key[] SlotKeys = { Key.Digit1, Key.Digit2, Key.Digit3, Key.Digit4, Key.Digit5 };

        /// <summary>The wishes of this frame.</summary>
        public static HeroIntent Read()
        {
            HeroIntent w = default;
            w.Pointer = new Vector2(0.5f, 0.5f);
            Keyboard k = Keyboard.current;
            if (k != null)
            {
                w.Move = new Vector2(Axis(k, Key.D, Key.A), Axis(k, Key.W, Key.S));
                w.Run = k.leftShiftKey.isPressed || k.rightShiftKey.isPressed;
                w.Roll = k.spaceKey.wasPressedThisFrame;
                w.CloseUp = k.cKey.wasPressedThisFrame;
                w.Keys = k.hKey.wasPressedThisFrame;
                w.Free = k.escapeKey.wasPressedThisFrame;
                for (int i = 0; i < SlotKeys.Length; i++)
                    if (k[SlotKeys[i]].wasPressedThisFrame) w.Gear = i + 1;
                if (k.digit0Key.wasPressedThisFrame) w.Gear = -1;
                if (k.digit9Key.wasPressedThisFrame) w.Gear = 9;
            }
            Mouse m = Mouse.current;
            if (m == null) return w;
            w.Cast = m.leftButton.wasPressedThisFrame;
            w.Strike = m.rightButton.wasPressedThisFrame;
            w.Grab = w.Cast;
            w.Look = m.delta.ReadValue();
            w.Zoom = Mathf.Clamp(m.scroll.ReadValue().y, -1, 1);
            Vector2 at = m.position.ReadValue();
            w.Pointer = new Vector2(at.x / Mathf.Max(1, Screen.width), at.y / Mathf.Max(1, Screen.height));
            return w;
        }

        private static float Axis(Keyboard k, Key plus, Key minus) => (k[plus].isPressed ? 1 : 0) - (k[minus].isPressed ? 1 : 0);
    }
}
