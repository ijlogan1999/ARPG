using DrownedStar.Core.AI;
using DrownedStar.Core.Session;
using DrownedStar.Game.Util;
using UnityEngine;

namespace DrownedStar.Game.World
{
    /// <summary>Shows what a boss does to its arena. The Wreck-Captain's lamp beam and the Orchard-Father's drums.</summary>
    public sealed class BossEffects
    {
        private readonly GameSession _session;
        private readonly GameObject _beam;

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
        }

        /// <summary>Follows the fight.</summary>
        public void Tick(ZoneRuntime zone)
        {
            AiAgent boss = _session.Boss;
            if (zone != null)
            {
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
