using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>The small light that a lamp and the sky leave on her wet eyes. The true one is thinner than a pixel and gets lost, and eyes without it are dead.</summary>
    [DefaultExecutionOrder(216)]
    public sealed class HeroSpark : MonoBehaviour
    {
        [SerializeField] private HeroStage stage;
        [SerializeField] private Light lamp, night;
        [SerializeField, Tooltip("Metres from the middle of the eyeball to the middle of the clear bulge, and the radius of the bulge")] private Vector2 bulge = new(0.00515f, 0.00766f);
        private static readonly int Eyes = Shader.PropertyToID("_Eyes"), Gaze = Shader.PropertyToID("_Gaze"), LampAt = Shader.PropertyToID("_LampAt"), LampColour = Shader.PropertyToID("_LampColour"), Night = Shader.PropertyToID("_Night");
        private readonly Vector4[] _eyes = new Vector4[2];
        private MeshRenderer _seen;
        private MaterialPropertyBlock _block;

        /// <summary>Set by the scene builder.</summary>
        public void Wire(HeroStage hero, Light gas, Light sky) { stage = hero; lamp = gas; night = sky; }

        private void Start()
        {
            // two squares for each eye, one for the lamp and one for the sky; the shader puts them where the light is mirrored
            var at = new Vector3[16];
            var corner = new Vector2[16];
            var f = new int[24];
            for (int i = 0; i < 16; i++)
            {
                at[i] = new Vector3(i / 4 % 2, i / 8, 0);
                corner[i] = new Vector2(i % 4 is 1 or 2 ? 1 : -1, i % 4 >= 2 ? 1 : -1);
            }
            for (int i = 0; i < 4; i++) { int a = 4 * i, b = 6 * i; f[b] = a; f[b + 1] = a + 1; f[b + 2] = a + 2; f[b + 3] = a; f[b + 4] = a + 2; f[b + 5] = a + 3; }
            var m = new Mesh { name = "Sparks", vertices = at, uv = corner, triangles = f, bounds = new Bounds(Vector3.zero, Vector3.one * 0.3f) };
            GetComponent<MeshFilter>().sharedMesh = m;
            _seen = GetComponent<MeshRenderer>();
            _block = new MaterialPropertyBlock();
        }

        private void LateUpdate()
        {
            if (stage == null || stage.Face == null || lamp == null || night == null) return;
            Vector3 gaze = stage.Face.Gaze;
            for (int i = 0; i < 2; i++) { Vector3 c = stage.Face.Eye(i) + gaze * bulge.x; _eyes[i] = new Vector4(c.x, c.y, c.z, bulge.y); }
            transform.SetPositionAndRotation(stage.Face.Middle, Quaternion.identity);
            _block.SetVectorArray(Eyes, _eyes);
            _block.SetVector(Gaze, gaze);
            _block.SetVector(LampAt, lamp.transform.position);
            _block.SetVector(LampColour, lamp.color.linear * Mathf.CorrelatedColorTemperatureToRGB(lamp.colorTemperature));
            _block.SetVector(Night, -night.transform.forward);
            _seen.SetPropertyBlock(_block);
        }
    }
}
