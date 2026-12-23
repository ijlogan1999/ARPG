using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.World;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;

namespace DrownedStar.Editor.Levels
{
    /// <summary>Materials of a zone's ground. Four layers blend into each other.</summary>
    public sealed class GroundLook
    {
        /// <summary>Open ground, the patches in it, and what roads and rail beds are made of.</summary>
        public string Ground = "M_mud", Patch = "M_grass_grey", Road = "M_gravel_ballast";
        /// <summary>Map symbols that are paved.</summary>
        public string RoadSymbols = "=R:<>W";
        /// <summary>Steep sides.</summary>
        public string Cliff = "M_rock_wet";
        /// <summary>Water surface.</summary>
        public string Water = "M_water_harbour";
        /// <summary>Greatest height of the impassable ground in metres.</summary>
        public float CliffHeight = 7;
        /// <summary>How far the ground lies below the boards that lead over it, and where the water stands, in metres.</summary>
        public float Sunk, WaterLevel = -0.05f;
        /// <summary>True for a second sheet of water over the whole map, which the tide moves (arena part "tide").</summary>
        public bool Tide;
        /// <summary>Texture repeats per metre.</summary>
        public float Scale = 0.3f;
    }

    /// <summary>
    /// Turns a zone grid into one piece of land: flat where one can walk, sunken under water, rising into cliffs elsewhere.
    /// Cliffs between the camera and walkable ground stay low, so they never hide the player.
    /// </summary>
    public sealed class ZoneTerrain
    {
        private const int Border = 28, Chunk = 32; // metres
        private const float ShallowDepth = 0.25f, DeepDepth = 2.5f;
        // The camera looks 50 degrees down along +x +z: land may rise this much per metre in front of walkable ground.
        private const float SightSlope = 0.95f;

        private readonly ZoneMap _map;
        private readonly GroundLook _look;
        private readonly string _folder;
        private readonly int _nx, _nz;
        private readonly float[,] _height;
        private readonly Material _ground;
        private readonly System.Func<int, int, bool> _isWall;
        private const char Wall = '\u25A0'; // a building: flat ground under it

        /// <summary>Prepares the land of one submap; meshes are saved into <paramref name="folder"/>.</summary>
        public ZoneTerrain(ZoneMap map, GroundLook look, string folder, System.Func<int, int, bool> isWall)
        {
            _isWall = isWall;
            _map = map;
            _look = look;
            _folder = folder;
            _nx = Mathf.RoundToInt(map.Width * map.CellSize) + Border * 2;
            _nz = Mathf.RoundToInt(map.Height * map.CellSize) + Border * 2;
            _height = Heights();
            _ground = Layered(look, folder + "/Ground_" + map.Id + ".mat");
        }

        /// <summary>Height of the land at a scene position.</summary>
        public float HeightAt(float x, float z)
        {
            float u = Mathf.Clamp(x + Border, 0, _nx - 1.001f), v = Mathf.Clamp(z - _map.OffsetZ + Border, 0, _nz - 1.001f);
            int i = (int)u, j = (int)v;
            return Mathf.Lerp(Mathf.Lerp(_height[i, j], _height[i + 1, j], u - i), Mathf.Lerp(_height[i, j + 1], _height[i + 1, j + 1], u - i), v - j);
        }

        private char Symbol(float x, float z)
        {
            int c = Mathf.FloorToInt(x / _map.CellSize), r = _map.Height - 1 - Mathf.FloorToInt(z / _map.CellSize);
            char s = _map[c, r];
            return s == '#' && _isWall(c, r) ? Wall : s;
        }

        private static bool Land(char c) => c == '#' || c == ' ';

        private float[,] Heights()
        {
            // Distance in metres to the nearest cell of the other kind, found by growing outwards.
            float[,] fromOpen = Distances((x, z) => !Land(Symbol(x, z)));
            float[,] fromDry = Distances((x, z) => Symbol(x, z) != '~');
            float[,] fromDry1 = Distances((x, z) => ",~".IndexOf(Symbol(x, z)) < 0), fromWater = Distances((x, z) => ",~".IndexOf(Symbol(x, z)) >= 0);
            var h = new float[_nx + 1, _nz + 1];
            for (int i = 0; i <= _nx; i++)
                for (int j = 0; j <= _nz; j++)
                {
                    float x = i - Border, z = j - Border;
                    char s = Symbol(x + 0.01f, z + 0.01f);
                    if (_look.CliffHeight <= 0 && Land(s)) h[i, j] = 0; // a building on level ground
                    else if (fromOpen[i, j] > 0.1f)
                    {
                        float d = fromOpen[i, j], rough = Mathf.PerlinNoise(x * 0.11f + 7, z * 0.11f + 3);
                        float rise = _look.CliffHeight * (0.6f + 0.7f * rough) * Mathf.SmoothStep(0, 1, (d - 0.2f) / 5f) + d * 0.35f * Mathf.PerlinNoise(x * 0.4f, z * 0.4f);
                        h[i, j] = Mathf.Min(rise, SightLimit(x, z));
                    }
                    else
                    {
                        // Shores wander around the cell borders instead of following them.
                        float signed = fromDry1[i, j] - fromWater[i, j] + (Mathf.PerlinNoise(x * 0.3f + 90, z * 0.3f + 90) - 0.5f) * 2.4f;
                        h[i, j] = -ShallowDepth * Mathf.SmoothStep(0, 1, (signed + 0.4f) / 1.8f) - Mathf.Min(DeepDepth, fromDry[i, j] * 0.7f);
                    }
                    h[i, j] -= _look.Sunk;
                }
            return h;
        }

        // How high the land may be here without hiding walkable ground behind it from the camera.
        private float SightLimit(float x, float z)
        {
            for (float s = 0; s < 16; s += 0.7f)
                if (!Land(Symbol(x + s * 0.7071f, z + s * 0.7071f))) return 0.15f + s * SightSlope;
            return float.MaxValue;
        }

        private float[,] Distances(System.Func<float, float, bool> isSource)
        {
            var d = new float[_nx + 1, _nz + 1];
            for (int i = 0; i <= _nx; i++)
                for (int j = 0; j <= _nz; j++)
                {
                    float x = i - Border, z = j - Border;
                    bool source = isSource(x - 0.01f, z - 0.01f) || isSource(x + 0.01f, z - 0.01f) || isSource(x - 0.01f, z + 0.01f) || isSource(x + 0.01f, z + 0.01f);
                    d[i, j] = source ? 0 : 999;
                }
            // Two sweeps of a chamfer transform.
            for (int i = 0; i <= _nx; i++) for (int j = 0; j <= _nz; j++) Relax(d, i, j, -1);
            for (int i = _nx; i >= 0; i--) for (int j = _nz; j >= 0; j--) Relax(d, i, j, 1);
            return d;
        }

        private void Relax(float[,] d, int i, int j, int s)
        {
            void From(int di, int dj, float cost)
            {
                int a = i + di, b = j + dj;
                if (a >= 0 && b >= 0 && a <= _nx && b <= _nz) d[i, j] = Mathf.Min(d[i, j], d[a, b] + cost);
            }
            From(s, 0, 1);
            From(0, s, 1);
            From(s, s, 1.414f);
            From(-s, s, 1.414f);
            From(s, -s, 1.414f);
        }

        private Vector3 Normal(int i, int j)
        {
            float H(int a, int b) => _height[Mathf.Clamp(a, 0, _nx), Mathf.Clamp(b, 0, _nz)];
            return new Vector3(H(i - 1, j) - H(i + 1, j), 2, H(i, j - 1) - H(i, j + 1)).normalized;
        }

        // Weights of the layers patch (r), road (g) and cliff (b) at a corner; the rest is open ground.
        private Color Weights(int i, int j)
        {
            float x = i - Border, z = j - Border;
            float fine = Mathf.PerlinNoise(x * 0.45f + 40, z * 0.45f + 40) - 0.5f;
            float road = 0, land = 0;
            // Nine samples around the corner soften the grid.
            for (int a = -1; a <= 1; a++)
                for (int b = -1; b <= 1; b++)
                {
                    char c = Symbol(x + a * 1.1f + fine * 2.5f, z + b * 1.1f + fine * 2.5f);
                    if (_look.RoadSymbols.IndexOf(c) >= 0) road += 1 / 9f;
                    if (Land(c)) land += 1 / 9f;
                }
            float slope = 1 - Normal(i, j).y;
            float cliff = Mathf.SmoothStep(0, 1, (slope - 0.12f + fine * 0.1f) / 0.18f);
            float patch = Mathf.SmoothStep(0, 1, (Mathf.PerlinNoise(x * 0.09f + 11, z * 0.09f + 5) + fine * 0.35f + land * 0.45f - 0.5f) / 0.22f);
            if (",~".IndexOf(Symbol(x, z)) >= 0) patch = 0;
            return new Color(patch, Mathf.Clamp01(road * 1.2f), cliff, 1);
        }

        /// <summary>Adds the land, its collider and the water surface under <paramref name="parent"/>.</summary>
        public void Build(Transform parent)
        {
            var root = new GameObject("Terrain " + _map.Id).transform;
            root.SetParent(parent);
            for (int ci = 0; ci < _nx; ci += Chunk)
                for (int cj = 0; cj < _nz; cj += Chunk) BuildChunk(root, ci, cj);
            BuildWater(root);
            if (_look.Tide) BuildTide(root);
        }

        // One sheet from border to border; where land is higher it is under the ground.
        private void BuildTide(Transform root)
        {
            float x0 = -Border, x1 = _nx - Border, z0 = _map.OffsetZ - Border, z1 = _map.OffsetZ + _nz - Border;
            var vertices = new List<Vector3> { new Vector3(x0, 0, z0), new Vector3(x0, 0, z1), new Vector3(x1, 0, z0), new Vector3(x1, 0, z1) };
            var normals = new List<Vector3> { Vector3.up, Vector3.up, Vector3.up, Vector3.up };
            GameObject go = Show(root, Finish(vertices, normals, null, new List<int> { 0, 1, 2, 2, 1, 3 }, "Tide_" + _map.Id), WaterMaterial(_look.Water));
            go.isStatic = false;
            go.GetComponent<Renderer>().shadowCastingMode = ShadowCastingMode.Off;
            go.AddComponent<DrownedStar.Game.World.ArenaPoint>().Kind = "tide";
            go.transform.position = new Vector3(0, _look.WaterLevel - 0.05f, 0);
        }

        private void BuildChunk(Transform root, int ci, int cj)
        {
            int w = Mathf.Min(Chunk, _nx - ci), l = Mathf.Min(Chunk, _nz - cj);
            var vertices = new List<Vector3>();
            var normals = new List<Vector3>();
            var colors = new List<Color>();
            for (int i = 0; i <= w; i++)
                for (int j = 0; j <= l; j++)
                {
                    vertices.Add(new Vector3(ci + i - Border, _height[ci + i, cj + j], _map.OffsetZ + cj + j - Border));
                    normals.Add(Normal(ci + i, cj + j));
                    colors.Add(Weights(ci + i, cj + j));
                }
            var t = new List<int>();
            for (int i = 0; i < w; i++)
                for (int j = 0; j < l; j++)
                {
                    int a = i * (l + 1) + j, b = a + 1, c = a + l + 1, d = c + 1;
                    t.AddRange(new[] { a, b, c, c, b, d });
                }
            Mesh mesh = Finish(vertices, normals, colors, t, "Terrain_" + _map.Id + "_" + ci / Chunk + "_" + cj / Chunk);
            GameObject go = Show(root, mesh, _ground);
            go.AddComponent<MeshCollider>().sharedMesh = mesh;
        }

        private bool NearWater(int c, int r)
        {
            for (int a = -1; a <= 1; a++)
                for (int b = -1; b <= 1; b++) if (",~".IndexOf(_map[c + a, r + b]) >= 0) return true;
            return false;
        }

        private void BuildWater(Transform root)
        {
            var vertices = new List<Vector3>();
            var normals = new List<Vector3>();
            var t = new List<int>();
            float s = _map.CellSize;
            for (int r = 0; r < _map.Height; r++)
                for (int c = 0; c < _map.Width; c++)
                {
                    if (!NearWater(c, r)) continue; // reaches under the shore
                    var at = _map.Center(c, r);
                    int n = vertices.Count;
                    foreach ((float x, float z) in new[] { (-s / 2, -s / 2), (-s / 2, s / 2), (s / 2, -s / 2), (s / 2, s / 2) })
                    {
                        vertices.Add(new Vector3(at.X + x, _look.WaterLevel, at.Z + z));
                        normals.Add(Vector3.up);
                    }
                    t.AddRange(new[] { n, n + 1, n + 2, n + 2, n + 1, n + 3 });
                }
            if (t.Count == 0) return;
            GameObject go = Show(root, Finish(vertices, normals, null, t, "Water_" + _map.Id), WaterMaterial(_look.Water));
            go.GetComponent<Renderer>().shadowCastingMode = ShadowCastingMode.Off;
        }

        private Mesh Finish(List<Vector3> vertices, List<Vector3> normals, List<Color> colors, List<int> triangles, string name)
        {
            var mesh = new Mesh { name = name, indexFormat = IndexFormat.UInt32 };
            mesh.SetVertices(vertices);
            mesh.SetNormals(normals);
            mesh.SetUVs(0, vertices.Select(v => new Vector2(v.x, v.z) * 0.5f).ToList());
            if (colors != null) mesh.SetColors(colors);
            mesh.SetTriangles(triangles, 0);
            mesh.RecalculateTangents();
            mesh.RecalculateBounds();
            AssetDatabase.CreateAsset(mesh, _folder + "/" + name + ".asset");
            return mesh;
        }

        private static GameObject Show(Transform root, Mesh mesh, Material material)
        {
            var go = new GameObject(mesh.name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(root);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            go.GetComponent<MeshRenderer>().sharedMaterial = material;
            go.isStatic = true;
            return go;
        }

        // One material of four kit materials, mixed by vertex colour and projected from the world.
        private static Material Layered(GroundLook look, string path)
        {
            var made = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (made != null) return made;
            made = new Material(Shader.Find("HDRP/LayeredLit"));
            made.SetFloat("_LayerCount", 4);
            made.SetFloat("_VertexColorMode", 1); // multiplies the (white) layer mask
            string[] names = { look.Ground, look.Patch, look.Road, look.Cliff };
            for (int i = 0; i < names.Length; i++)
            {
                Material from = Source(names[i]);
                foreach (string map in new[] { "_BaseColorMap", "_MaskMap", "_NormalMap" })
                    if (from.HasProperty(map)) made.SetTexture(map + i, from.GetTexture(map));
                made.SetColor("_BaseColor" + i, from.GetColor("_BaseColor"));
                foreach (string f in new[] { "_Metallic", "_Smoothness", "_NormalScale", "_SmoothnessRemapMin", "_SmoothnessRemapMax", "_AORemapMin", "_AORemapMax", "_MetallicRemapMin", "_MetallicRemapMax" })
                    if (from.HasProperty(f) && made.HasProperty(f + i)) made.SetFloat(f + i, from.GetFloat(f));
                made.SetFloat("_UVBase" + i, 5); // triplanar
                made.SetFloat("_TexWorldScale" + i, look.Scale);
            }
            HDMaterial.ValidateMaterial(made);
            AssetDatabase.CreateAsset(made, path);
            return made;
        }

        private static Material Source(string name)
        {
            var source = AssetDatabase.LoadAssetAtPath<Material>("Assets/Art/Materials/Environment/" + name + ".mat");
            if (source == null) throw new System.IO.FileNotFoundException("no material " + name + "; run ArtPipeline.BuildAll first");
            return source;
        }

        private static Material WaterMaterial(string name)
        {
            Material m = Triplanar(name);
            HDMaterial.SetSurfaceType(m, true);
            Color c = m.GetColor("_BaseColor");
            c.a = 0.72f;
            m.SetColor("_BaseColor", c);
            foreach (string f in new[] { "_Smoothness", "_SmoothnessRemapMin", "_SmoothnessRemapMax" }) m.SetFloat(f, 0.93f);
            HDMaterial.ValidateMaterial(m);
            EditorUtility.SetDirty(m);
            return m;
        }

        /// <summary>A copy of a kit material that is projected from the world, so slopes do not stretch it.</summary>
        internal static Material Triplanar(string name)
        {
            const string folder = "Assets/Settings/Zones/Materials";
            string path = folder + "/" + name.Replace("M_", "MT_") + ".mat";
            var made = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (made != null) return made;
            System.IO.Directory.CreateDirectory(folder);
            made = new Material(Source(name));
            made.SetFloat("_UVBase", 5); // triplanar
            made.SetFloat("_TexWorldScale", 0.5f);
            HDMaterial.ValidateMaterial(made);
            AssetDatabase.CreateAsset(made, path);
            return made;
        }
    }
}
