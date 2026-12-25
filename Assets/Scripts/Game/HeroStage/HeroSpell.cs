using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>What a spell does to the light in her arm: it gathers while the arm goes up, is brightest when the spell leaves her and dies away slowly.</summary>
    [DefaultExecutionOrder(215)]
    public sealed class HeroSpell : MonoBehaviour
    {
        [SerializeField] private HeroStage stage;
        [SerializeField, Tooltip("The violet light in front of the holes")] private Light glow;
        [SerializeField, Tooltip("What shines itself")] private Renderer[] shining;
        [SerializeField, Tooltip("Times as bright at the height of a spell: her light, the floor of the holes, its far point")] private Vector3 most = new(4, 2.2f, 1.7f);
        private static readonly int Glow = Shader.PropertyToID("_Glow"), Least = Shader.PropertyToID("_Least");
        private float _full = -1;

        /// <summary>Set by the scene builder.</summary>
        public void Wire(HeroStage hero, Light arm, Renderer[] parts) { stage = hero; glow = arm; shining = parts; }

        private void LateUpdate() => Follow();

        /// <summary>Takes over how strong the spell is now.</summary>
        public void Follow()
        {
            if (stage == null || glow == null) return;
            if (_full < 0) _full = glow.intensity;
            float s = stage.Spell;
            glow.intensity = _full * Mathf.Lerp(1, most.x, s);
            foreach (Renderer r in shining)
                for (int i = 0; i < r.sharedMaterials.Length; i++)
                {
                    Material m = r.sharedMaterials[i];
                    if (m == null || !m.HasProperty(Glow)) continue;
                    var b = new MaterialPropertyBlock();
                    r.GetPropertyBlock(b, i);
                    b.SetFloat(Glow, m.GetFloat(Glow) * Mathf.Lerp(1, most.y, s));
                    if (m.HasProperty(Least)) b.SetFloat(Least, m.GetFloat(Least) * Mathf.Lerp(1, most.z, s));
                    r.SetPropertyBlock(b, i);
                }
        }
    }
}
