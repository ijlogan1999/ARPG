using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Game.Util;
using UnityEngine;

namespace DrownedStar.Game.Skills
{
    /// <summary>Placeholder visuals: ground decals for telegraphs and Rite areas, spheres for projectiles. No rules.</summary>
    public sealed class GreyboxEffects
    {
        private const float GroundOffset = 0.03f, ImpactFlash = 0.15f;
        private static readonly int UnlitColor = Shader.PropertyToID("_UnlitColor");
        private static readonly Color RiteColor = new Color(0.37f, 0.69f, 0.63f, 0.45f);

        private sealed class Decal
        {
            public GameObject Object;
            public Mesh Mesh;
            public float Delay, Life;
        }

        private readonly Transform _root;
        private readonly Material _material;
        private readonly SkillExecutor _executor;
        private readonly List<Decal> _decals = new List<Decal>();
        private readonly Dictionary<SkillProjectile, GameObject> _projectiles = new Dictionary<SkillProjectile, GameObject>();

        /// <summary>Creates the effects and listens to the executor.</summary>
        public GreyboxEffects(Transform root, Material material, SkillExecutor executor)
        {
            _root = root;
            _material = material;
            _executor = executor;
            executor.ProjectileSpawned += OnProjectile;
            executor.AreaPlaced += a => AddDecal("Rite area", Sector(a.Radius, 0, 360), a.Center, Quaternion.identity, RiteColor, 0, a.Delay + ImpactFlash);
        }

        /// <summary>Advances the Rites' projectiles and areas (contacts are resolved by the executor).</summary>
        public void TickSkills(float dt) => _executor.Tick(dt);

        /// <summary>Draws an enemy telegraph.</summary>
        public void ShowTelegraph(in TelegraphRequest t)
        {
            Mesh mesh = MeshFor(t.Area);
            if (mesh == null) return;
            Vector3 direction = t.Area.Direction.ToUnity();
            Quaternion rotation = direction.sqrMagnitude > 1e-6f ? Quaternion.LookRotation(direction) : Quaternion.identity;
            AddDecal("Telegraph " + t.AttackId, mesh, t.Area.Origin.ToUnity(), rotation, ColorOf(t.Colour), (float)t.Delay, (float)(t.Duration + t.Travel));
        }

        /// <summary>Moves projectile visuals and removes finished decals.</summary>
        public void TickVisuals(float dt)
        {
            for (int i = _decals.Count - 1; i >= 0; i--)
            {
                Decal d = _decals[i];
                if (d.Delay > 0) { d.Delay -= dt; continue; }
                d.Object.SetActive(true);
                if ((d.Life -= dt) > 0) continue;
                Object.Destroy(d.Object);
                Object.Destroy(d.Mesh);
                _decals.RemoveAt(i);
            }
            var done = new List<SkillProjectile>();
            foreach (KeyValuePair<SkillProjectile, GameObject> p in _projectiles)
            {
                p.Value.transform.position = p.Key.Position;
                if (p.Key.Done) done.Add(p.Key);
            }
            foreach (SkillProjectile p in done)
            {
                Object.Destroy(_projectiles[p]);
                _projectiles.Remove(p);
            }
        }

        private void OnProjectile(SkillProjectile p)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            Object.Destroy(go.GetComponent<Collider>());
            go.name = "Projectile " + p.Activation.RiteId;
            go.transform.SetParent(_root);
            go.transform.position = p.Position;
            go.transform.localScale = Vector3.one * Mathf.Max(0.25f, (float)p.Spawn.Behaviour.HitRadiusM * 2);
            Tint(go.GetComponent<Renderer>(), new Color(RiteColor.r, RiteColor.g, RiteColor.b, 1));
            _projectiles[p] = go;
        }

        private void AddDecal(string name, Mesh mesh, Vector3 position, Quaternion rotation, Color color, float delay, float life)
        {
            var go = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(_root);
            go.transform.SetPositionAndRotation(new Vector3(position.x, position.y + GroundOffset, position.z), rotation);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            Tint(go.GetComponent<Renderer>(), color);
            go.SetActive(delay <= 0);
            _decals.Add(new Decal { Object = go, Mesh = mesh, Delay = delay, Life = life });
        }

        private void Tint(Renderer r, Color color)
        {
            r.sharedMaterial = _material;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            var block = new MaterialPropertyBlock();
            block.SetColor(UnlitColor, color);
            r.SetPropertyBlock(block);
        }

        private static Mesh MeshFor(in AttackShape a)
        {
            switch (a.Shape)
            {
                case TelegraphShape.Cone: return Sector((float)a.Radius, 0, (float)a.AngleDeg);
                case TelegraphShape.Circle: return Sector((float)a.Radius, 0, 360);
                case TelegraphShape.Ring: return Sector((float)a.Radius, Mathf.Max(0, (float)(a.Radius - a.Thickness)), 360);
                case TelegraphShape.SafeRing: return Sector((float)a.InnerRadius, 0, 360);
                case TelegraphShape.Line: return Quad((float)a.Width, (float)a.Length);
                default: return null;
            }
        }

        // A flat sector around +Z, facing up.
        private static Mesh Sector(float outer, float inner, float angleDeg)
        {
            int n = Mathf.Max(6, Mathf.CeilToInt(angleDeg / 7.5f));
            var vertices = new Vector3[(n + 1) * 2];
            var triangles = new int[n * 6];
            for (int i = 0; i <= n; i++)
            {
                float a = (i / (float)n - 0.5f) * angleDeg * Mathf.Deg2Rad;
                var d = new Vector3(Mathf.Sin(a), 0, Mathf.Cos(a));
                vertices[i * 2] = d * inner;
                vertices[i * 2 + 1] = d * outer;
                if (i == n) break;
                int v = i * 2, t = i * 6;
                triangles[t] = v; triangles[t + 1] = v + 1; triangles[t + 2] = v + 3;
                triangles[t + 3] = v; triangles[t + 4] = v + 3; triangles[t + 5] = v + 2;
            }
            return Build(vertices, triangles);
        }

        private static Mesh Quad(float width, float length)
        {
            float w = width / 2;
            return Build(new[] { new Vector3(-w, 0, 0), new Vector3(-w, 0, length), new Vector3(w, 0, length), new Vector3(w, 0, 0) },
                new[] { 0, 1, 2, 0, 2, 3 });
        }

        private static Mesh Build(Vector3[] vertices, int[] triangles)
        {
            var mesh = new Mesh { vertices = vertices, triangles = triangles };
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            return mesh;
        }

        private static Color ColorOf(TelegraphColour c)
        {
            switch (c)
            {
                case TelegraphColour.Fire: return new Color(1f, 0.4f, 0.1f, 0.45f);
                case TelegraphColour.Cold: return new Color(0.3f, 0.8f, 0.9f, 0.45f);
                case TelegraphColour.Lightning: return new Color(0.85f, 0.75f, 1f, 0.45f);
                case TelegraphColour.Eldritch: return new Color(0.78f, 1f, 0.23f, 0.45f);
                default: return new Color(0.91f, 0.63f, 0.29f, 0.45f);
            }
        }
    }
}
