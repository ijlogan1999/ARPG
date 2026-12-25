using UnityEngine;
using UnityEngine.Rendering;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>Thin rain: rings in the puddles and streaks round the hero, both made by shaders.</summary>
    public sealed class HeroWeather : MonoBehaviour
    {
        [SerializeField] private Material rings;
        [SerializeField] private Renderer water, streaks;
        [SerializeField] private Transform middle;
        [SerializeField] private Light lamp;
        [SerializeField] private float cells = 8, strength = 0.22f, swell = 0.006f;
        private static readonly int Detail = Shader.PropertyToID("_DetailMap"), Middle = Shader.PropertyToID("_Middle"), LampAt = Shader.PropertyToID("_LampAt"), LampColour = Shader.PropertyToID("_LampColour"), Slant = Shader.PropertyToID("_Slant"),
            Clock = Shader.PropertyToID("_Clock"), Cells = Shader.PropertyToID("_Cells"), Strength = Shader.PropertyToID("_Strength"), Swell = Shader.PropertyToID("_Swell");
        private RenderTexture _picture;
        private CommandBuffer _work;
        private MaterialPropertyBlock _drops;
        private int _frames;

        /// <summary>Set by the scene builder.</summary>
        public void Wire(Material ringMaker, Renderer puddles, Renderer rain, Transform hero, Light gas)
        {
            rings = ringMaker; water = puddles; streaks = rain; middle = hero; lamp = gas;
        }

        /// <summary>Whom the falling rain follows.</summary>
        public void Follow(Transform hero) => middle = hero;

        private void OnEnable()
        {
            _picture = new RenderTexture(1024, 1024, 0, RenderTextureFormat.ARGBHalf, RenderTextureReadWrite.Linear) { name = "Rings", useMipMap = true, autoGenerateMips = true, wrapMode = TextureWrapMode.Repeat, filterMode = FilterMode.Trilinear, anisoLevel = 4 };
            _work = new CommandBuffer { name = "Rain rings" };
            _drops = new MaterialPropertyBlock();
            if (water != null) water.material.SetTexture(Detail, _picture);
        }

        private void LateUpdate()
        {
            if (water != null) water.enabled = ++_frames > 3; // the mirror needs a moment; without it the puddles flash
            if (rings != null)
            {
                rings.SetFloat(Clock, Time.time);
                rings.SetFloat(Cells, cells);
                rings.SetFloat(Strength, strength);
                rings.SetFloat(Swell, swell);
                _work.Clear();
                _work.SetRenderTarget(_picture);
                _work.DrawProcedural(Matrix4x4.identity, rings, 0, MeshTopology.Triangles, 3);
                Graphics.ExecuteCommandBuffer(_work);
            }
            if (streaks == null || middle == null || lamp == null) return;
            Color c = lamp.color.linear * Mathf.CorrelatedColorTemperatureToRGB(lamp.colorTemperature) * lamp.intensity; // candela
            _drops.SetVector(Middle, middle.position);
            _drops.SetVector(LampAt, lamp.transform.position);
            _drops.SetVector(LampColour, c);
            _drops.SetVector(Slant, new Vector4(0.15f, 0, 0.07f, 0));
            streaks.SetPropertyBlock(_drops);
        }

        private void OnDisable()
        {
            _work?.Release();
            if (_picture != null) _picture.Release();
        }
    }
}
