using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.ClassMechanics;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Session;
using DrownedStar.Core.Skills;
using DrownedStar.Game.Util;
using UnityEngine;

namespace DrownedStar.Game.Skills
{
    /// <summary>
    /// Placeholder visuals of everything a Rite or an enemy attack puts on the ground: a decal that fills up until it
    /// strikes, zones, traps, projectiles, servitors and totems. Shows Core objects; holds no rules.
    /// </summary>
    public sealed class RiteEffects
    {
        /// <summary>Lifts every mark on the ground, where water or a step covers it.</summary>
        public float Surface { get; set; }
        private const float GroundOffset = 0.03f, ImpactFlash = 0.15f, BulletSpeed = 40;
        private static readonly int UnlitColor = Shader.PropertyToID("_UnlitColor");
        /// <summary>Bone white: areas of the player's own Rites.</summary>
        private static readonly Color Bone = new Color32(0xE8, 0xD8, 0xA8, 255);
        /// <summary>Danger orange: enemy telegraphs.</summary>
        private static readonly Color Danger = new Color32(0xFF, 0x5A, 0x1F, 255);

        // One thing on the ground: a faint full shape and a stronger one that grows until the strike.
        private sealed class Decal
        {
            public GameObject Object;
            public Transform Fill;
            public Mesh Mesh;
            public float Delay, Life, Grow, Age;
        }

        private sealed class ObjectView
        {
            public GameObject Object;
            public Mesh Mesh;
        }

        private readonly Transform _root;
        private readonly Material _material;
        private readonly GameSession _session;
        private readonly List<Decal> _decals = new List<Decal>();
        private readonly Dictionary<RiteObject, ObjectView> _objects = new Dictionary<RiteObject, ObjectView>();
        private readonly List<RiteObject> _done = new List<RiteObject>();
        private readonly Dictionary<GroundHazard, ObjectView> _hazards = new Dictionary<GroundHazard, ObjectView>();
        private readonly List<GroundHazard> _gone = new List<GroundHazard>();

        /// <summary>Creates the effects and listens to the session's Rites.</summary>
        public RiteEffects(Transform root, Material material, GameSession session)
        {
            _root = root;
            _material = material;
            _session = session;
            session.Rites.Spawned += OnSpawned;
            session.Rites.AllySpawned += a => AllyView.Create(a, material, root);
            session.Rites.TestifyStarted += OnTestify;
        }

        /// <summary>Number of Rite objects currently shown.</summary>
        public int Shown => _objects.Count + _decals.Count;

        /// <summary>Draws an enemy telegraph: it fills up and strikes when full.</summary>
        public void ShowTelegraph(in TelegraphRequest t)
        {
            Mesh mesh = MeshFor(t.Area);
            if (mesh == null) return;
            Vector3 direction = t.Area.Direction.ToUnity();
            Quaternion rotation = direction.sqrMagnitude > 1e-6f ? Quaternion.LookRotation(direction) : Quaternion.identity;
            bool grows = t.Area.Shape != TelegraphShape.Ring && t.Area.Shape != TelegraphShape.SafeRing;
            AddDecal("Telegraph " + t.AttackId, mesh, t.Area.Origin.ToUnity(), rotation, ColorOf(t.Colour), (float)t.Delay, (float)(t.Duration + t.Travel), grows);
        }

        /// <summary>Moves the visuals and removes finished ones.</summary>
        public void Tick(float dt)
        {
            for (int i = _decals.Count - 1; i >= 0; i--)
            {
                Decal d = _decals[i];
                if (d.Delay > 0) { d.Delay -= dt; continue; }
                d.Object.SetActive(true);
                d.Age += dt;
                if (d.Fill != null) d.Fill.localScale = Vector3.one * Mathf.Clamp(d.Age / Mathf.Max(0.01f, d.Grow), 0.02f, 1);
                if (d.Age < d.Life) continue;
                Object.Destroy(d.Object);
                Object.Destroy(d.Mesh);
                _decals.RemoveAt(i);
            }
            ShowHazards();
            _done.Clear();
            foreach (KeyValuePair<RiteObject, ObjectView> v in _objects)
            {
                v.Value.Object.transform.position = Place(v.Key);
                if (v.Key.Done) _done.Add(v.Key);
            }
            foreach (RiteObject o in _done)
            {
                Object.Destroy(_objects[o].Object);
                if (_objects[o].Mesh != null) Object.Destroy(_objects[o].Mesh);
                _objects.Remove(o);
            }
        }

        // What enemies left on the ground, for as long as it works.
        private void ShowHazards()
        {
            foreach (GroundHazard h in _session.Hazards)
            {
                if (_hazards.ContainsKey(h)) continue;
                bool strip = h.HalfLength > 0;
                Mesh mesh = strip ? Quad((float)h.Radius * 2, (float)h.HalfLength * 2) : Sector((float)h.Radius, 0, 360);
                GameObject go = Flat("Hazard " + h.Id, mesh, HazardColor(h.Id));
                Vector3 along = h.Direction.ToUnity(), at = h.Position.ToUnity();
                if (strip) go.transform.rotation = Quaternion.LookRotation(along);
                go.transform.position = (strip ? at - along * (float)h.HalfLength : at) + Vector3.up * (Surface + GroundOffset * 0.7f);
                _hazards[h] = new ObjectView { Object = go, Mesh = mesh };
            }
            _gone.Clear();
            foreach (GroundHazard h in _hazards.Keys) if (h.Done) _gone.Add(h);
            foreach (GroundHazard h in _gone)
            {
                Object.Destroy(_hazards[h].Object);
                Object.Destroy(_hazards[h].Mesh);
                _hazards.Remove(h);
            }
        }

        private static Color HazardColor(string id)
        {
            switch (id)
            {
                case "burning_ground":
                case "burning_trail": return new Color(1, 0.32f, 0.05f, 0.5f);
                case "drum_explosion": return new Color(1, 0.55f, 0.15f, 0.8f);
                case "grey_patch": return new Color(0.62f, 0.62f, 0.64f, 0.6f);
                case "salt_line": return new Color(0.95f, 0.95f, 0.9f, 0.8f);
                default: return new Color(0.16f, 0.5f, 0.5f, 0.45f); // brine and flood water
            }
        }

        private static Vector3 Place(RiteObject o) =>
            o.Position.ToUnity() + Vector3.up * (o is RiteProjectile p ? (float)p.Height : o is RiteTrap ? 0.1f : GroundOffset);

        private void OnSpawned(RiteObject o)
        {
            Color element = ElementOf(o.Spawn?.Hit);
            switch (o)
            {
                case RiteProjectile p:
                    bool page = p.Spawn.Hit != null && p.Spawn.Hit.Kind == PayloadKind.Spell && p.Spawn.Behaviour.SpeedMps < BulletSpeed;
                    GameObject ball = Primitive(page ? PrimitiveType.Cube : PrimitiveType.Sphere, "Projectile " + p.RiteId, element);
                    float size = Mathf.Max(0.22f, (float)p.Spawn.Behaviour.HitRadiusM * 2);
                    ball.transform.localScale = p.Spawn.Behaviour.SpeedMps >= BulletSpeed ? new Vector3(0.07f, 0.07f, 3) // a bullet is only seen as a streak
                        : page ? new Vector3(size * 0.7f, 0.03f, size) : new Vector3(size, size, size * 1.8f);
                    ball.transform.rotation = Quaternion.LookRotation(p.Direction.ToUnity());
                    Track(p, ball, null);
                    break;
                case RiteArea a:
                    Mesh mesh = a.Shape == RiteShape.Line ? Quad((float)a.WidthM, (float)a.Reach)
                        : Sector((float)a.Reach, 0, a.Shape == RiteShape.Cone ? (float)a.AngleDeg : 360);
                    AddDecal("Rite area " + a.RiteId, mesh, a.Position.ToUnity(), Quaternion.LookRotation(a.Forward.ToUnity()), Bone, 0, (float)a.DelayS, true);
                    break;
                case RiteZone z: Disc(z, (float)z.Radius, Fade(element, 0.35f)); break;
                case RiteBarrage b: Ring(b, (float)b.Radius, Fade(Bone, 0.5f)); break;
                case RiteLight l: Disc(l, (float)l.Radius, new Color(1, 0.85f, 0.5f, 0.2f)); break;
                case RiteTrap t:
                    GameObject trap = Primitive(PrimitiveType.Cylinder, "Trap " + t.RiteId, element);
                    trap.transform.localScale = new Vector3(0.35f, 0.1f, 0.35f);
                    Track(t, trap, null);
                    GameObject reach = Flat("Trigger", Sector((float)t.TriggerRadius, (float)t.TriggerRadius - 0.06f, 360), Fade(Bone, 0.6f));
                    reach.transform.position = t.Position.ToUnity() + Vector3.up * GroundOffset;
                    reach.transform.SetParent(trap.transform, true);
                    break;
            }
        }

        private void OnTestify(TestifyResult t) =>
            AddDecal("Testify", Sector((float)t.RadiusM, 0, 360), _session.Player.Position.ToUnity(), Quaternion.identity, Bone, 0, (float)t.CastTimeS, true);

        private void Disc(RiteObject o, float radius, Color color) => Ground(o, Sector(radius, 0, 360), color);
        private void Ring(RiteObject o, float radius, Color color) => Ground(o, Sector(radius, radius - 0.12f, 360), color);
        private void Ground(RiteObject o, Mesh mesh, Color color) => Track(o, Flat("Ground " + o.RiteId, mesh, color), mesh);

        private void Track(RiteObject o, GameObject go, Mesh mesh)
        {
            go.transform.position = Place(o);
            _objects[o] = new ObjectView { Object = go, Mesh = mesh };
        }

        private GameObject Primitive(PrimitiveType type, string name, Color color) => Shape(type, name, color, _material, _root);

        /// <summary>A coloured primitive without a collider.</summary>
        public static GameObject Shape(PrimitiveType type, string name, Color color, Material material, Transform parent)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            Object.DestroyImmediate(go.GetComponent<Collider>());
            go.name = name;
            go.transform.SetParent(parent);
            Tint(go.GetComponent<Renderer>(), color, material);
            return go;
        }

        private GameObject Flat(string name, Mesh mesh, Color color)
        {
            var go = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            go.transform.SetParent(_root);
            go.GetComponent<MeshFilter>().sharedMesh = mesh;
            Tint(go.GetComponent<Renderer>(), color, _material);
            return go;
        }

        private void AddDecal(string name, Mesh mesh, Vector3 position, Quaternion rotation, Color color, float delay, float strikesAfter, bool grows)
        {
            GameObject go = Flat(name, mesh, Fade(color, grows ? 0.25f : 0.45f));
            go.transform.SetPositionAndRotation(new Vector3(position.x, Surface > 0 ? Surface + GroundOffset : position.y + GroundOffset, position.z), rotation);
            var decal = new Decal { Object = go, Mesh = mesh, Delay = delay, Grow = strikesAfter, Life = strikesAfter + ImpactFlash };
            if (grows)
            {
                GameObject fill = Flat("Fill", mesh, Fade(color, 0.5f));
                fill.transform.SetParent(go.transform, false);
                fill.transform.localPosition = Vector3.up * 0.01f;
                decal.Fill = fill.transform;
                fill.transform.localScale = Vector3.one * 0.02f;
            }
            go.SetActive(delay <= 0);
            _decals.Add(decal);
        }

        private static void Tint(Renderer r, Color color, Material material)
        {
            r.sharedMaterial = material;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            var block = new MaterialPropertyBlock();
            block.SetColor(UnlitColor, color);
            r.SetPropertyBlock(block);
        }

        private static Color Fade(Color c, float alpha) => new Color(c.r, c.g, c.b, alpha);

        // Tint by the strongest damage type of the hit.
        private static Color ElementOf(HitTemplate hit)
        {
            if (hit == null) return new Color(0.37f, 0.69f, 0.63f, 1);
            DamageType best = DamageType.Physical;
            double most = 0;
            foreach (DamageType t in GameIds.DamageTypes)
            {
                double amount = hit.DamageMax[t] + hit.DotPerSecond[t];
                if (amount > most) { most = amount; best = t; }
            }
            switch (best)
            {
                case DamageType.Fire: return new Color(1f, 0.45f, 0.12f, 1);
                case DamageType.Cold: return new Color(0.4f, 0.8f, 0.95f, 1);
                case DamageType.Lightning: return new Color(0.85f, 0.75f, 1f, 1);
                case DamageType.Eldritch: return new Color(0.78f, 1f, 0.23f, 1);
                default: return new Color(1f, 0.9f, 0.65f, 1);
            }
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
                case TelegraphColour.Cold: return new Color(0.3f, 0.8f, 0.9f, 1);
                case TelegraphColour.Lightning: return new Color(0.85f, 0.75f, 1f, 1);
                case TelegraphColour.Eldritch: return new Color(0.78f, 1f, 0.23f, 1);
                default: return Danger;
            }
        }
    }
}
