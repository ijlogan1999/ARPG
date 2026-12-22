using DrownedStar.Game.Audio;
using DrownedStar.Game.UI;
using DrownedStar.Game.Vfx;
using UnityEngine;
using UnityEngine.Rendering.HighDefinition;

namespace DrownedStar.Game.World
{
    /// <summary>
    /// The moment the artifact is touched. Its light grows until it fills the picture; behind it the ruined museum is swapped
    /// for the whole one, which has the same floor plan, and the player stands where they stood. With reduced flashing the
    /// picture sinks into the dark instead.
    /// </summary>
    public sealed class Awakening
    {
        /// <summary>Seconds until nothing but light is left, and until the new picture is clear.</summary>
        public const float Rise = 2.8f, Fall = 2.4f;
        private const float VeilFrom = 1.5f, Brightest = 5200;

        /// <summary>Where the player stands in the whole museum; set while the scenes change.</summary>
        public static Vector3? ArriveAt;

        private readonly GameUi _ui;
        private readonly Particles _particles;
        private readonly Vector3 _at;
        private readonly bool _gentle, _done;
        private readonly Light _light;
        private float _time, _next;

        /// <summary>Starts it: <paramref name="done"/> is false in the ruin and true in the whole museum.</summary>
        public Awakening(GameUi ui, Particles particles, GameAudio audio, Vector3 at, bool gentle, bool done, Transform parent)
        {
            _ui = ui;
            _particles = particles;
            _at = at;
            _gentle = gentle;
            _done = done;
            audio.Awakening(done);
            ui.ShowHud(false);
            _light = new GameObject("Awakening light").AddComponent<Light>();
            _light.transform.SetParent(parent);
            _light.transform.position = at + Vector3.up * 1.7f;
            _light.type = LightType.Point;
            _light.gameObject.AddComponent<HDAdditionalLightData>();
            _light.range = 24;
            _light.color = done ? new Color(1, 0.86f, 0.62f) : (Color)new Color32(0x9B, 0x6C, 0xFF, 255);
            _light.intensity = 0;
            if (done) Veil(1);
        }

        /// <summary>True when this half is over.</summary>
        public bool Finished => _time >= (_done ? Fall : Rise);

        private void Veil(float share) => _ui.Veil(_gentle ? new Color(0.05f, 0.06f, 0.08f) : new Color(0.97f, 0.94f, 0.85f), Mathf.SmoothStep(0, 1, share));

        /// <summary>Advances the light, the particles and the veil.</summary>
        public void Tick(float dt)
        {
            _time += dt;
            float share = Mathf.Clamp01(_time / (_done ? Fall : Rise)), power = _done ? 1 - share : share * share;
            _light.intensity = Brightest * power * (_gentle ? 0.25f : 1);
            Veil(_done ? 1 - share : Mathf.InverseLerp(VeilFrom, Rise - 0.15f, _time));
            if ((_next -= dt) > 0) return;
            _next = 0.12f;
            if (_done)
            {
                _particles.Burst(Stuff.Gold, _at + Vector3.up * 0.4f, 10, radius: 7);
                if (_time < 0.2f) _particles.Burst(Stuff.Ring, _at, 1, scale: 14);
                return;
            }
            _particles.Burst(Stuff.HueMotes, _at + Vector3.up * 1.2f, 4 + (int)(share * 14), radius: 0.5f + share * 3, speed: 1 + share * 2);
            _particles.Burst(Stuff.HueLetters, _at + Vector3.up * 1.2f, 2, radius: 1 + share * 2);
            if ((int)(_time / 0.5f) != (int)((_time - 0.12f) / 0.5f)) _particles.Burst(Stuff.HueRing, _at, 1, scale: 3 + share * 9);
        }

        /// <summary>Removes the light and the veil.</summary>
        public void End()
        {
            _ui.Veil(default, 0);
            _ui.ShowHud(true);
            if (_light != null) Object.Destroy(_light.gameObject);
        }
    }
}
