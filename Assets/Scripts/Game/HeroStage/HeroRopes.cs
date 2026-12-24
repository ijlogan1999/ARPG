using System;
using System.Collections.Generic;
using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>
    /// Chains between two things that both move: the one from the belt to the book. It hangs as a chain hangs, keeps its length, runs out of the ring when
    /// the book flies away, and goes through her fist while she holds it. The part behind the ring is shrunk to nothing.
    /// </summary>
    public sealed class HeroRopes
    {
        private const float Slack = 1.05f, Tight = 1.004f;

        private sealed class Rope
        {
            public Transform[] Bones;
            public Transform From, To, Hand;
            public Quaternion[] Rest;       // of each bone, seen from the body in the bind pose
            public Vector3 Ring, Tail, Palm; // ends in the space of From and To, middle of the fist in the space of Hand
            public Vector3[] Off, At;       // what the bind pose adds to a hanging line; places of the joints
            public float[] Way;             // length from each joint to the end at the book
            public float Shown, Span;
        }

        private readonly List<Rope> _ropes = new();
        private readonly Transform _root;

        /// <summary>0..1: how firmly her fist holds the chain.</summary>
        public float Grip;

        /// <summary>Reads the ropes from the bind pose.</summary>
        public HeroRopes(HeroFile file, Func<string, Transform> find, Transform root)
        {
            _root = root;
            foreach (HeroRope r in file.ropes)
            {
                Transform[] b = Array.ConvertAll(r.chain, n => find(n));
                Transform from = find(r.from), to = find(r.to);
                if (from == null || to == null || Array.Exists(b, q => q == null)) { Debug.LogWarning("[HeroStage] the rope of " + r.zone + " lacks a bone"); continue; }
                int n = b.Length;
                var o = new Rope { Bones = b, From = from, To = to, Hand = find(r.hand), Tail = HeroSprings.FromBlender(r.tail), Rest = new Quaternion[n], Way = new float[n + 1], Off = new Vector3[n + 1], At = new Vector3[n + 1], Shown = r.shown };
                if (r.palm is { Length: 3 }) o.Palm = HeroSprings.FromBlender(r.palm);
                Vector3 end = to.TransformPoint(o.Tail);
                for (int i = n - 1; i >= 0; i--)
                {
                    o.Rest[i] = Quaternion.Inverse(from.rotation) * b[i].rotation;
                    o.Way[i] = o.Way[i + 1] + Vector3.Distance(b[i].position, i + 1 < n ? b[i + 1].position : end);
                }
                int first = 0;
                while (first < n - 1 && o.Way[first] > r.shown + 0.002f) first++;
                o.Ring = from.InverseTransformPoint(b[first].position);
                o.Span = Vector3.Distance(b[first].position, end);
                for (int i = 0; i <= n; i++)
                {
                    if (o.Way[i] > r.shown + 0.002f) continue;
                    Vector3 at = i < n ? b[i].position : end;
                    o.Off[i] = Quaternion.Inverse(from.rotation) * (at - Hang(end, b[first].position, r.shown, o.Way[i]));
                }
                _ropes.Add(o);
            }
        }

        /// <summary>After everything else has moved.</summary>
        public void Tick()
        {
            foreach (Rope o in _ropes)
            {
                int n = o.Bones.Length;
                Vector3 ring = o.From.TransformPoint(o.Ring), end = o.To.TransformPoint(o.Tail), fist = o.Hand == null ? end : o.Hand.TransformPoint(o.Palm);
                float all = o.Way[0], far = Vector3.Distance(ring, end), toFist = Vector3.Distance(end, fist), rest = Vector3.Distance(fist, ring);
                float free = Mathf.Clamp(far * Tight, o.Shown, Mathf.Max(all, far * Tight)), held = Mathf.Max(o.Shown, toFist + rest * Slack);
                float grip = Mathf.SmoothStep(0, 1, Grip), length = Mathf.Lerp(free, Mathf.Max(held, toFist + rest * Tight), grip), stretch = Mathf.Max(1, length / all);
                float calm = (1 - grip) * Mathf.Clamp01(1 - Mathf.Abs(far - o.Span) / 0.12f);
                Vector3 inward = (_root.position + Vector3.up * (ring.y - _root.position.y) - ring).normalized;
                for (int i = 0; i <= n; i++)
                {
                    float s = o.Way[i] * stretch;
                    if (s > length) { o.At[i] = ring + inward * (s - length); continue; }
                    Vector3 a = Hang(end, ring, Mathf.Max(free, far * Tight), Mathf.Min(s, free));
                    if (grip > 0)
                    {
                        Vector3 b = s < toFist ? Vector3.Lerp(end, fist, s / Mathf.Max(toFist, 1e-4f)) : Hang(fist, ring, Mathf.Max(length - toFist, rest * Tight), s - toFist);
                        a = Vector3.Lerp(a, b, grip);
                    }
                    o.At[i] = a + o.From.rotation * o.Off[i] * calm;
                }
                for (int i = 0; i < n; i++)
                {
                    Vector3 way = o.At[i + 1] - o.At[i];
                    Quaternion turn = o.From.rotation * o.Rest[i];
                    if (way.sqrMagnitude > 1e-10f) turn = Quaternion.FromToRotation(turn * Vector3.up, way) * turn;
                    o.Bones[i].SetPositionAndRotation(o.At[i], turn);
                }
                // all that lies further behind the ring than a hand's breadth is gone; a child undoes the size of its parent
                float before = 1;
                for (int i = 0; i < n; i++)
                {
                    float size = o.Way[i + 1] * stretch > length + 0.03f ? 0.001f : 1;
                    o.Bones[i].localScale = Vector3.one * (o.Bones[i].parent == (i > 0 ? o.Bones[i - 1] : null) ? size / before : size);
                    before = size;
                }
                for (int i = 0; i < n; i++) o.Bones[i].position = o.At[i];
            }
        }

        /// <summary>Point of a chain of a given length between two places, at a distance along it from the first one.</summary>
        public static Vector3 Hang(Vector3 a, Vector3 b, float length, float at)
        {
            Vector3 d = b - a, flat = new(d.x, 0, d.z);
            float h = Mathf.Max(flat.magnitude, 1e-3f), v = d.y;
            length = Mathf.Max(length, d.magnitude * 1.0005f);
            Vector3 e = flat.sqrMagnitude > 1e-6f ? flat / h : Vector3.right;
            float k = Mathf.Sqrt(Mathf.Max(length * length - v * v, 1e-8f)) / h, lo = 1e-3f, hi = 30;
            for (int i = 0; i < 32; i++)
            {
                float m = (lo + hi) / 2;
                if ((float)Math.Sinh(m) / m < k) lo = m; else hi = m;
            }
            float z = (lo + hi) / 2, c = h / (2 * z), x0 = h / 2 - c * Atanh(Mathf.Clamp(v / length, -0.99999f, 0.99999f));
            float s0 = c * (float)Math.Sinh(-x0 / c), x = x0 + c * Asinh((at + s0) / c), y = c * ((float)Math.Cosh((x - x0) / c) - (float)Math.Cosh(x0 / c));
            return a + e * x + Vector3.up * y;
        }

        private static float Atanh(float x) => 0.5f * Mathf.Log((1 + x) / (1 - x));
        private static float Asinh(float x) => (float)(Math.Sign(x) * Math.Log(Math.Abs(x) + Math.Sqrt((double)x * x + 1)));
    }
}
