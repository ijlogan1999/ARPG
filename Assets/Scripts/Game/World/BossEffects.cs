using DrownedStar.Core.AI;
using DrownedStar.Core.Session;
using DrownedStar.Game.Util;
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
        private readonly GameObject _beam;
        private readonly Volume _dark;
        private readonly Light _own;
        private readonly SubmapLight _sun;
        private CisternEffects _cistern;

        /// <summary>Creates the hidden effects.</summary>
        public BossEffects(Transform parent, Material material, GameSession session)
        {
            _session = session;
            _beam = GameObject.CreatePrimitive(PrimitiveType.Cube);
            Object.Destroy(_beam.GetComponent<Collider>());
            _beam.name = "Lamp beam";
            _beam.transform.SetParent(parent);
            var r = _beam.GetComponent<Renderer>();
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.material = material;
            var color = new Color(0.62f, 0.35f, 1, 0.45f);
            r.material.SetColor("_UnlitColor", color);
            r.material.SetColor("_BaseColor", color);
            _beam.SetActive(false);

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
            _own.intensity = 9000 / (4 * Mathf.PI);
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
            _own.range = dark ? (float)deacon.PlayerLightRadius * 1.6f : OwnRange; // the edge of a lamp's range is dark
            _own.transform.position = _session.Player.Position.ToUnity() + Vector3.up * 2.2f;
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
                var jonas = boss?.Behaviour as OrchardFatherBehaviour;
                for (int i = 0; i < zone.Drums.Count; i++)
                {
                    bool stands = jonas == null || jonas.DrumReady(i);
                    if (zone.Drums[i].gameObject.activeSelf != stands) zone.Drums[i].gameObject.SetActive(stands);
                }
            }
            var captain = boss?.Behaviour as WreckCaptainBehaviour;
            bool on = captain != null && captain.BeamActive;
            if (_beam.activeSelf != on) _beam.SetActive(on);
            if (!on) return;
            AttackShape area = captain.BeamArea(boss);
            Vector3 along = area.Direction.ToUnity();
            _beam.transform.SetPositionAndRotation(area.Origin.ToUnity() + along * (float)area.Length / 2 + Vector3.up * 0.12f, Quaternion.LookRotation(along));
            _beam.transform.localScale = new Vector3((float)area.Width, 0.05f, (float)area.Length);
        }
    }
}
