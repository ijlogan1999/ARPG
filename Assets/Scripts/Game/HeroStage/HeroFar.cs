using System;
using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>
    /// Values for two distances. From the game's camera the pale arm and the light paper inside her collar carry the figure, and grey hair parts the head from the dark covers behind it.
    /// In a portrait the same values burn out and outshine the face. So these three are painted for close by and grow lighter the smaller she is in the picture.
    /// </summary>
    [DefaultExecutionOrder(220)]
    public sealed class HeroFar : MonoBehaviour
    {
        /// <summary>One material of one mesh: 0 arm, 1 paper, 2 hair.</summary>
        [Serializable]
        public struct Part
        {
            public Renderer skin;
            public int slot, kind;
        }

        [SerializeField] private Transform hero;
        [SerializeField] private Camera eye;
        [SerializeField] private Part[] parts = Array.Empty<Part>();
        [SerializeField, Tooltip("Times as light as painted: close by, far away")] private Vector2 arm = new(0.72f, 1);
        [SerializeField, Tooltip("Times as light as painted: close by, far away")] private Vector2 paper = new(1.3f, 3);
        [SerializeField, Tooltip("Times as light as painted: close by, far away")] private Vector2 hair = new(1.15f, 1.5f);
        private const float Tall = 1.86f;
        private static readonly int Colour = Shader.PropertyToID("_BaseColor");
        private MaterialPropertyBlock _block;

        /// <summary>Set by the scene builder.</summary>
        public void Wire(Transform body, Camera lens, Part[] all) { hero = body; eye = lens; parts = all; }

        private void LateUpdate() => Follow();

        /// <summary>0 as in a portrait, 1 as from the game's camera: she is small in the picture, or it looks down on her head and collar.</summary>
        public static float Away(Vector3 feet, Camera eye)
        {
            Transform t = eye.transform;
            float far = Mathf.Max(0.1f, Vector3.Dot(feet + Vector3.up * (Tall / 2) - t.position, t.forward)), share = Tall / (2 * far * Mathf.Tan(eye.fieldOfView * Mathf.Deg2Rad / 2));
            float down = Mathf.Asin(Mathf.Clamp(-t.forward.y, -1, 1)) * Mathf.Rad2Deg;
            return Mathf.Max(Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0.5f, 0.25f, share)), Mathf.SmoothStep(0, 1, Mathf.InverseLerp(20, 42, down)));
        }

        /// <summary>Takes the values for the camera as it stands now.</summary>
        public void Follow()
        {
            if (hero == null || eye == null) return;
            _block ??= new MaterialPropertyBlock();
            float k = Away(hero.position, eye);
            foreach (Part p in parts)
            {
                if (p.skin == null || !p.skin.enabled) continue;
                Vector2 v = p.kind == 0 ? arm : p.kind == 1 ? paper : hair;
                Color c = p.skin.sharedMaterials[p.slot].GetColor(Colour).linear * Mathf.Lerp(v.x, v.y, k);
                _block.SetVector(Colour, new Vector4(c.r, c.g, c.b, 1));
                p.skin.SetPropertyBlock(_block, p.slot);
            }
        }
    }
}
