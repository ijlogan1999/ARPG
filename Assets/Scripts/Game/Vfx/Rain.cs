using UnityEngine;

namespace DrownedStar.Game.Vfx
{
    /// <summary>Rain around the player, and its rings where it lands.</summary>
    public sealed class Rain : MonoBehaviour
    {
        private const float Height = 11, Fall = 17, Half = 15;
        [SerializeField] private Material material;
        [SerializeField] private float drops = 500;
        private Transform _camera, _falling, _rings;

        /// <summary>Sets what it is drawn with and the drops per second.</summary>
        public void Configure(Material with, float perSecond)
        {
            material = with;
            drops = perSecond;
        }

        private void Start()
        {
            ParticleSystem fall = Make("Drops", drops, 0.62f, 0.045f, new Color(0.62f, 0.72f, 0.78f, 0.34f), 0);
            ParticleSystem.VelocityOverLifetimeModule v = fall.velocityOverLifetime;
            v.enabled = true;
            v.space = ParticleSystemSimulationSpace.World;
            v.x = 2.2f;
            v.y = -Fall;
            v.z = -1.2f;
            var r = fall.GetComponent<ParticleSystemRenderer>();
            r.renderMode = ParticleSystemRenderMode.Stretch;
            r.velocityScale = 0.035f;
            r.lengthScale = 1;
            _falling = fall.transform;
            ParticleSystem ring = Make("Rings", drops * 0.5f, 0.4f, 0.3f, new Color(0.6f, 0.7f, 0.75f, 0.3f), 8);
            ParticleSystem.SizeOverLifetimeModule s = ring.sizeOverLifetime;
            s.enabled = true;
            s.size = new ParticleSystem.MinMaxCurve(1, AnimationCurve.Linear(0, 0.15f, 1, 1));
            ring.GetComponent<ParticleSystemRenderer>().renderMode = ParticleSystemRenderMode.HorizontalBillboard;
            _rings = ring.transform;
        }

        private ParticleSystem Make(string name, float rate, float life, float size, Color color, int tile)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop();
            ParticleSystem.MainModule main = ps.main;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.maxParticles = 2000;
            main.startSpeed = 0;
            main.startLifetime = life;
            main.startSize = new ParticleSystem.MinMaxCurve(size * 0.7f, size * 1.2f);
            main.startColor = color;
            ParticleSystem.EmissionModule e = ps.emission;
            e.rateOverTime = rate;
            ParticleSystem.ShapeModule shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Box;
            shape.scale = new Vector3(Half * 2, 0.1f, Half * 2);
            ParticleSystem.ColorOverLifetimeModule fade = ps.colorOverLifetime;
            fade.enabled = true;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0) }, new[] { new GradientAlphaKey(1, 0), new GradientAlphaKey(1, 0.6f), new GradientAlphaKey(0, 1) });
            fade.color = g;
            ParticleSystem.TextureSheetAnimationModule sheet = ps.textureSheetAnimation;
            sheet.enabled = true;
            sheet.numTilesX = sheet.numTilesY = 4;
            sheet.startFrame = (tile + 0.5f) / 16;
            sheet.frameOverTime = 0;
            var r = go.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = material;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            ps.Play();
            return ps;
        }

        private void LateUpdate()
        {
            if (_camera == null)
            {
                if (Camera.main == null) return;
                _camera = Camera.main.transform;
            }
            // Where the camera looks at the ground.
            Vector3 at = _camera.position - _camera.forward * (_camera.position.y / Mathf.Min(-0.2f, _camera.forward.y));
            _falling.position = new Vector3(at.x, Height, at.z);
            _rings.position = new Vector3(at.x, 0.06f, at.z);
        }
    }
}
