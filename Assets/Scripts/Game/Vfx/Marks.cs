using System.Collections.Generic;
using UnityEngine;

namespace DrownedStar.Game.Vfx
{
    /// <summary>How a mark on the ground looks (shader DrownedStar/Ground).</summary>
    public enum GroundLook
    {
        /// <summary>A colour with a rim.</summary>
        Plain = 0,
        /// <summary>The Hue with hatching: attacks that also cost Sanity.</summary>
        Eldritch = 1,
        /// <summary>Burning ground.</summary>
        Fire = 2,
        /// <summary>Water, brine.</summary>
        Water = 3,
        /// <summary>Grey dust.</summary>
        Dust = 4,
        /// <summary>Lines of salt.</summary>
        Salt = 5,
        /// <summary>Dead ground with the Hue in its cracks.</summary>
        Blight = 6,
        /// <summary>A pool of light.</summary>
        Light = 7,
    }

    /// <summary>One mark on the ground.</summary>
    public sealed class GroundMark
    {
        private static readonly int ColorId = Shader.PropertyToID("_Color"), RimId = Shader.PropertyToID("_Rim"), FillId = Shader.PropertyToID("_Fill"),
            BaseId = Shader.PropertyToID("_Base"), LookId = Shader.PropertyToID("_Look"), ShapeId = Shader.PropertyToID("_Shape"), AlphaId = Shader.PropertyToID("_Alpha");
        private readonly MaterialPropertyBlock _block = new MaterialPropertyBlock();
        private readonly Renderer _renderer;
        private readonly Mesh _mesh;

        private GroundMark(string name, Mesh mesh, Vector4 shape, Color color, GroundLook look, Material material, Transform parent)
        {
            Object = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            Object.transform.SetParent(parent);
            _mesh = mesh;
            Object.GetComponent<MeshFilter>().sharedMesh = mesh;
            _renderer = Object.GetComponent<Renderer>();
            _renderer.sharedMaterial = material;
            _renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            _block.SetVector(ShapeId, shape);
            _block.SetColor(ColorId, color);
            _block.SetColor(RimId, new Color(color.r, color.g, color.b, 1));
            _block.SetFloat(LookId, (float)look);
            Apply();
        }

        /// <summary>The object in the scene.</summary>
        public GameObject Object { get; }

        /// <summary>A circle, ring or cone around +z; angles in degrees.</summary>
        public static GroundMark Sector(string name, float outer, float inner, float angle, Color color, GroundLook look, Material material, Transform parent) =>
            new GroundMark(name, SectorMesh(outer, inner, angle), new Vector4(outer, inner, angle >= 360 ? 3.15f : angle * 0.5f * Mathf.Deg2Rad, 0), color, look, material, parent);

        /// <summary>A strip along +z that starts at the origin.</summary>
        public static GroundMark Strip(string name, float width, float length, Color color, GroundLook look, Material material, Transform parent)
        {
            float w = width / 2;
            Mesh mesh = Build(new[] { new Vector3(-w, 0, 0), new Vector3(-w, 0, length), new Vector3(w, 0, length), new Vector3(w, 0, 0) }, new[] { 0, 1, 2, 0, 2, 3 });
            return new GroundMark(name, mesh, new Vector4(w, length, -1, 0), color, look, material, parent);
        }

        /// <summary>Changes the size of a strip.</summary>
        public void Resize(float width, float length)
        {
            float w = width / 2;
            _mesh.vertices = new[] { new Vector3(-w, 0, 0), new Vector3(-w, 0, length), new Vector3(w, 0, length), new Vector3(w, 0, 0) };
            _mesh.RecalculateBounds();
            _block.SetVector(ShapeId, new Vector4(w, length, -1, 0));
            Apply();
        }

        /// <summary>How much of it is filled, 0 to 1.</summary>
        public float Fill { set { _block.SetFloat(FillId, value); Apply(); } }
        /// <summary>Strength of the part that is not filled.</summary>
        public float Base { set { _block.SetFloat(BaseId, value); Apply(); } }
        /// <summary>Strength of everything.</summary>
        public float Alpha { set { _block.SetFloat(AlphaId, value); Apply(); } }
        /// <summary>Colour of the rim.</summary>
        public Color Rim { set { _block.SetColor(RimId, value); Apply(); } }

        private void Apply() => _renderer.SetPropertyBlock(_block);

        /// <summary>Removes it.</summary>
        public void Destroy()
        {
            UnityEngine.Object.Destroy(Object);
            UnityEngine.Object.Destroy(_mesh);
        }

        private static Mesh SectorMesh(float outer, float inner, float angleDeg)
        {
            int n = Mathf.Max(6, Mathf.CeilToInt(angleDeg / 7.5f));
            var vertices = new Vector3[(n + 1) * 2];
            var triangles = new int[n * 6];
            for (int i = 0; i <= n; i++)
            {
                float a = (i / (float)n - 0.5f) * angleDeg * Mathf.Deg2Rad;
                var d = new Vector3(Mathf.Sin(a), 0, Mathf.Cos(a));
                vertices[i * 2] = d * inner;
                vertices[i * 2 + 1] = d * (outer * 1.003f); // the corners of the polygon lie on the circle
                if (i == n) break;
                int v = i * 2, t = i * 6;
                triangles[t] = v; triangles[t + 1] = v + 1; triangles[t + 2] = v + 3;
                triangles[t + 3] = v; triangles[t + 4] = v + 3; triangles[t + 5] = v + 2;
            }
            return Build(vertices, triangles);
        }

        private static Mesh Build(Vector3[] vertices, int[] triangles)
        {
            var mesh = new Mesh { vertices = vertices, triangles = triangles };
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            return mesh;
        }
    }

    /// <summary>Lines of light that are gone in a moment: tracers, lances, lightning, pillars.</summary>
    public sealed class Beams
    {
        private sealed class Beam
        {
            public LineRenderer Line;
            public float Left, Seconds, Width;
        }

        private readonly List<Beam> _beams = new List<Beam>();
        private readonly Material _add, _hue;
        private readonly Transform _root;

        /// <summary>Creates the pool.</summary>
        public Beams(EffectSet set, Transform parent)
        {
            _root = new GameObject("Beams").transform;
            _root.SetParent(parent, false);
            _add = Streak(set.Add);
            _hue = Streak(set.Hue);
        }

        // The glow of the atlas, drawn out along the line by using only its middle.
        private static Material Streak(Material from)
        {
            var m = new Material(from);
            m.SetTextureScale("_MainTex", new Vector2(0, 0.25f));
            m.SetTextureOffset("_MainTex", new Vector2(0.125f, 0.75f));
            m.SetFloat("_Glow", 2.2f);
            m.SetFloat("_Soft", 0);
            return m;
        }

        /// <summary>Material for lasting lines of light.</summary>
        public Material Light => _add;
        /// <summary>Beams alive.</summary>
        public int Alive { get { int n = 0; foreach (Beam b in _beams) if (b.Left > 0) n++; return n; } }

        /// <summary>Draws a line. <paramref name="crooked"/> (m) makes lightning of it.</summary>
        public void Draw(Vector3 from, Vector3 to, Color color, float width, float seconds, bool hue = false, float crooked = 0)
        {
            Beam b = _beams.Find(x => x.Left <= 0);
            if (b == null)
            {
                if (_beams.Count >= 48) return;
                var line = new GameObject("Beam").AddComponent<LineRenderer>();
                line.transform.SetParent(_root, false);
                line.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                line.textureMode = LineTextureMode.Stretch;
                line.numCapVertices = 2;
                _beams.Add(b = new Beam { Line = line });
            }
            int points = crooked > 0 ? Mathf.Clamp(Mathf.CeilToInt(Vector3.Distance(from, to) / 0.35f), 3, 24) : 2;
            b.Line.sharedMaterial = hue ? _hue : _add;
            b.Line.positionCount = points;
            for (int i = 0; i < points; i++)
            {
                Vector3 p = Vector3.Lerp(from, to, i / (points - 1f));
                b.Line.SetPosition(i, i == 0 || i == points - 1 ? p : p + Random.insideUnitSphere * crooked);
            }
            b.Line.startColor = b.Line.endColor = color;
            b.Width = width;
            b.Left = b.Seconds = seconds;
            b.Line.widthMultiplier = width;
            b.Line.enabled = true;
        }

        /// <summary>Lets them fade.</summary>
        public void Tick(float dt)
        {
            foreach (Beam b in _beams)
            {
                if (b.Left <= 0) continue;
                b.Left -= dt;
                b.Line.enabled = b.Left > 0;
                b.Line.widthMultiplier = b.Width * Mathf.Clamp01(b.Left / b.Seconds);
            }
        }

        /// <summary>Removes the materials.</summary>
        public void Dispose()
        {
            Object.Destroy(_add);
            Object.Destroy(_hue);
        }
    }
}
