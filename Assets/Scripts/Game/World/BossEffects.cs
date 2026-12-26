using DrownedStar.Core.AI;
using DrownedStar.Core.Session;
using DrownedStar.Game.Util;
using DrownedStar.Game.Vfx;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;

namespace DrownedStar.Game.World
{
    /// <summary>Shows what a boss does to its arena. The Wreck-Captain's lamp beam, the Orchard-Father's drums, braziers, and the dark of the Lantern-Deacon.</summary>
    public sealed class BossEffects
    {
        private readonly GameSession _session;
        private const float DarkFade = 2.5f, DarkSun = 0.15f, OwnRange = 15; // share per second, share of the moon left, metres
        private readonly GroundMark _beam;
        private readonly Light _lamp;
        private readonly Particles _particles;
        private float _motes;
        private readonly Volume _dark;
        private readonly Light _own;
        private readonly SubmapLight _sun;
        private CisternEffects _cistern;
        private MuseumGates _gates;

        /// <summary>Creates the hidden effects.</summary>
        public BossEffects(Transform parent, EffectSet set, GameSession session, Particles particles)
        {
            _session = session;
            _particles = particles;
            _beam = GroundMark.Strip("Lamp beam", 1, 1, Color.white, GroundLook.Eldritch, set.Ground, parent);
            _beam.Fill = 1;
            _beam.Object.SetActive(false);
            _lamp = new GameObject("Lamp beam light").AddComponent<Light>();
            _lamp.transform.SetParent(parent);
            _lamp.type = LightType.Spot;
            _lamp.gameObject.AddComponent<HDAdditionalLightData>();
            _lamp.color = new Color32(0x7B, 0x3C, 0xFF, 255);
            _lamp.intensity = 9000;
            _lamp.enabled = false;

            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            Vignette vignette = profile.Add<Vignette>(false);
            vignette.intensity.Override(0.5f);
            ColorAdjustments colors = profile.Add<ColorAdjustments>(false);
            colors.postExposure.Override(-1);
            _dark = new GameObject("Lights out").AddComponent<Volume>();
            _dark.transform.SetParent(parent);
            _dark.isGlobal = true;
            _dark.priority = 5;
            _dark.weight = 0;
            _dark.profile = profile;
            _own = new GameObject("Own light").AddComponent<Light>();
            _own.transform.SetParent(parent);
            _own.type = LightType.Point;
            _own.gameObject.AddComponent<HDAdditionalLightData>();
            _own.useColorTemperature = true;
            _own.colorTemperature = 2300;
            _own.intensity = 15000 / (4 * Mathf.PI);
            _own.enabled = false;
            _sun = Object.FindFirstObjectByType<SubmapLight>();
        }

        /// <summary>Height above the ground at which marks on it are seen.</summary>
        public float Surface => _cistern?.Surface ?? 0;

        // Braziers burn unless the fight put them out. Lights Out leaves the player a small circle of sight.
        private void Lights(ZoneRuntime zone, AiAgent boss)
        {
            var fight = boss?.Behaviour as IBrazierFight;
            for (int i = 0; i < zone.Braziers.Count; i++) Light(zone.Braziers[i], fight == null || fight.Braziers[i].Lit);
            var deacon = boss?.Behaviour as LanternDeaconBehaviour;
            bool dark = deacon != null && deacon.LightsOut;
            foreach (ArenaPoint p in zone.ArenaLamps) Light(p, !dark);
            _dark.weight = Mathf.MoveTowards(_dark.weight, dark ? 1 : 0, Time.deltaTime * DarkFade);
            if (_sun != null) _sun.Dim = Mathf.Lerp(1, DarkSun, _dark.weight);
            _own.enabled = dark || (_sun != null && _sun.Gloomy);
            if (!_own.enabled) return;
            _own.range = dark ? (float)deacon.PlayerLightRadius * 1.6f + 1 : OwnRange + 1; // the edge of a lamp's range is dark
            _own.transform.position = _session.Player.Position.ToUnity() + new Vector3(-0.8f, 4.2f, -0.8f); // on the camera's side, high enough not to burn out a hat
        }

        private static void Light(ArenaPoint at, bool on)
        {
            foreach (Light l in at.GetComponentsInChildren<Light>(true)) if (l.enabled != on) l.enabled = on;
        }

        /// <summary>Follows the fight.</summary>
        public void Tick(ZoneRuntime zone)
        {
            AiAgent boss = _session.Boss;
            if (zone != null)
            {
                Lights(zone, boss);
                (_cistern ??= new CisternEffects(_session, zone)).Tick();
                (_gates ??= new MuseumGates(_session, zone)).Tick();
                var jonas = boss?.Behaviour as OrchardFatherBehaviour;
                for (int i = 0; i < zone.Drums.Count; i++)
                {
                    bool stands = jonas == null || jonas.DrumReady(i);
                    if (zone.Drums[i].gameObject.activeSelf != stands) zone.Drums[i].gameObject.SetActive(stands);
                }
            }
            var captain = boss?.Behaviour as WreckCaptainBehaviour;
            bool on = captain != null && captain.BeamActive;
            if (_beam.Object.activeSelf != on) _beam.Object.SetActive(on);
            _lamp.enabled = on;
            if (!on) return;
            AttackShape area = captain.BeamArea(boss);
            Vector3 along = area.Direction.ToUnity();
            float width = (float)area.Width, length = (float)area.Length;
            Vector3 from = area.Origin.ToUnity();
            _beam.Resize(width, length);
            _beam.Object.transform.SetPositionAndRotation(from + Vector3.up * 0.05f, Quaternion.LookRotation(along));
            _lamp.transform.SetPositionAndRotation(from + Vector3.up * 2.6f, Quaternion.LookRotation(along + Vector3.down * 0.13f));
            _lamp.range = length * 1.3f;
            _lamp.spotAngle = Mathf.Clamp(Mathf.Atan2(width, length * 0.5f) * Mathf.Rad2Deg * 2, 10, 60);
            if ((_motes -= Time.deltaTime) > 0) return;
            _motes = 0.05f;
            _particles.Burst(Stuff.HueMotes, from + along * Random.Range(0, length), 1, radius: width * 0.4f, speed: 0.5f);
        }
    }
}
