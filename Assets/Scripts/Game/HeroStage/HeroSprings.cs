using System.Collections.Generic;
using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>
    /// Everything that hangs: coat skirts, folio, chains, satchel. Each joint is a weight on a spring that wants back to its place at the body.
    /// Runs after the animation in small implicit steps, so it neither explodes nor changes its character with the frame rate.
    /// </summary>
    public sealed class HeroSprings
    {
        private const float Step = 1f / 120;
        private const int MaxSteps = 12;
        private const float Air = 1.5f, Jump = 1.2f, MaxBend = 80;
        private const float Level = 0.9f; // how far cloth keeps hanging straight down when the hips tip, instead of going with them like a board
        private const float Wide = 1.6f; // so many times wider than it is counts a leg for cloth with a side, so that it does not slip between two chains

        private sealed class Joint
        {
            public Transform Bone;
            public Quaternion Rest;       // local rotation in the bind pose
            public Vector3 Head;          // local position in the bind pose
            public Quaternion Own;        // from the chain's parent, if nothing above this joint swings
            public float Length, Omega, Damp, Gravity, Radius;
            public Vector3 At, Speed, Target, Start;
            public Quaternion Now;        // world rotation after the last step
            public float[] Clear;         // how close it may come to each capsule
            public Vector3[] Corners; // of what it carries, in its bone's space: none of them dips into the ground
            public float[] Keep, KeepMid; // cloth with a side: share of the capsule's width it has to stay in front of, 0 for the simple rule
            public Joint Before, After;   // the same joint of the chains beside it in one cloth, itself where the cloth ends
            public Vector3 Across;        // from the middle of Before to the middle of After in the bind pose, in its bone's space
            public Vector3 Mid, Way;
        }

        private sealed class Chain
        {
            public string Zone;
            public Transform Parent;
            public Joint[] Joints;
            public Quaternion Upright;    // from the parent in the bind pose to the world
            public Vector3 FromAt, ToAt;
            public Quaternion FromTurn, ToTurn;
            public float Hold;            // how much a joint wants to its own place at the body; the rest follows the joint above
            public bool Hinged;           // turns about one axis only, between Low and High
            public float Low, High;
            public bool Cloth;
            public Vector3 Side;          // the way out of the body in the bind pose, for cloth that never lets a leg through
            public Vector3 Out;           // the same, seen from the first joint
        }

        private struct Capsule { public Transform Bone; public Vector3 A, B, FromA, FromB, ToA, ToB; public float R; public Quaternion Bind, Turn; }
        private struct Link { public Joint A, B; public float Rest, Strength; }

        private readonly List<Chain> _chains = new();
        private readonly List<Link> _links = new();
        private readonly Capsule[] _capsules;
        private float _time;
        private bool _started;

        /// <summary>Height of the ground under her, in the world.</summary>
        public float Floor;

        /// <summary>Speed of the air in metres per second.</summary>
        public Vector3 Wind;

        /// <summary>Reads chains and capsules from the bind pose. Call before any animation has moved the bones.</summary>
        public HeroSprings(HeroFile file, System.Func<string, Transform> find, Transform root)
        {
            var capsules = new List<Capsule>();
            foreach (HeroCapsule c in file.colliders)
            {
                Transform b = find(c.bone);
                if (b == null) { Debug.LogWarning("[HeroStage] no bone " + c.bone + " for a capsule"); continue; }
                capsules.Add(new Capsule { Bone = b, A = FromBlender(c.a), B = FromBlender(c.b), R = c.r, Bind = Quaternion.Inverse(b.rotation) });
            }
            _capsules = capsules.ToArray();
            for (int i = 0; i < _capsules.Length; i++) Place(ref _capsules[i], true);
            var byName = new Dictionary<string, Chain>();
            foreach (HeroSpring s in file.springs)
            {
                var joints = new List<Joint>();
                foreach (string n in s.chain)
                {
                    Transform b = find(n);
                    if (b == null) { Debug.LogWarning("[HeroStage] no bone " + n + " in the model"); break; }
                    joints.Add(new Joint { Bone = b, Own = joints.Count == 0 ? b.localRotation : joints[^1].Own * b.localRotation, Rest = b.localRotation, Head = b.localPosition, Omega = Mathf.PI * 2 * Mathf.Max(0.1f, s.stiffness), Damp = s.damping, Gravity = s.gravity, Radius = s.radius });
                }
                if (joints.Count == 0) continue;
                for (int i = 0; i < joints.Count; i++)
                {
                    Joint j = joints[i];
                    j.Length = i + 1 < joints.Count ? joints[i + 1].Head.magnitude : s.tip > 0 ? s.tip : i > 0 ? joints[i - 1].Length : 0.15f;
                    j.Now = j.Bone.rotation;
                    j.At = j.Bone.position + j.Now * Vector3.up * j.Length;
                    j.Clear = new float[_capsules.Length];
                    for (int c = 0; c < _capsules.Length; c++)
                        j.Clear[c] = Mathf.Min(_capsules[c].R + j.Radius, Mathf.Min(Distance(j.At, _capsules[c]), Distance((j.At + j.Bone.position) * 0.5f, _capsules[c])) - 0.001f);
                }
                Transform parent = joints[0].Bone.parent;
                Vector3 side = joints[0].Bone.position - parent.position;
                side.y = 0;
                side = side.normalized;
                foreach (Joint j in joints)
                {
                    j.Keep = new float[_capsules.Length];
                    j.KeepMid = new float[_capsules.Length];
                    if (!s.over) continue;
                    for (int c = 0; c < _capsules.Length; c++)
                    {
                        j.Keep[c] = Share(j.At, _capsules[c], j.Clear[c], side);
                        j.KeepMid[c] = Share((j.At + j.Bone.position) * 0.5f, _capsules[c], j.Clear[c], side);
                    }
                }
                var chain = new Chain { Zone = s.zone, Parent = parent, Joints = joints.ToArray(), Upright = Quaternion.Inverse(parent.rotation) * root.rotation, Hold = Mathf.Clamp01(s.hold), Side = side, Out = Quaternion.Inverse(joints[0].Bone.rotation) * side, Cloth = s.over };
                if (s.hinge is { Length: 2 }) { chain.Hinged = true; chain.Low = s.hinge[0]; chain.High = s.hinge[1]; }
                for (int k = 0; k < joints.Count; k++)
                {
                    var corners = new List<Vector3>();
                    for (int i = 0; s.cornerOf != null && i < s.cornerOf.Length; i++)
                        if (s.cornerOf[i] == k) corners.Add(FromBlender(new[] { s.corners[i * 3], s.corners[i * 3 + 1], s.corners[i * 3 + 2] }));
                    joints[k].Corners = corners.ToArray();
                }
                _chains.Add(chain);
                byName[s.chain[0]] = chain;
            }
            foreach (HeroLink l in file.links)
            {
                if (!byName.TryGetValue(l.a, out Chain a) || !byName.TryGetValue(l.b, out Chain b)) continue;
                for (int i = 0; i < Mathf.Min(a.Joints.Length, b.Joints.Length); i++)
                {
                    _links.Add(new Link { A = a.Joints[i], B = b.Joints[i], Rest = Vector3.Distance(a.Joints[i].At, b.Joints[i].At), Strength = l.strength });
                    a.Joints[i].After = b.Joints[i];
                    b.Joints[i].Before = a.Joints[i];
                }
            }
            foreach (Chain c in _chains)
                foreach (Joint j in c.Joints)
                {
                    if (j.Before == null && j.After == null) continue;
                    j.Before ??= j;
                    j.After ??= j;
                    j.Across = Quaternion.Inverse(j.Now) * (j.After.At + j.After.Bone.position - j.Before.At - j.Before.Bone.position);
                }
        }

        /// <summary>Blender's bone space to Unity's: the file format mirrors x.</summary>
        public static Vector3 FromBlender(float[] v) => new(-v[0], v[1], v[2]);

        /// <summary>Lets everything hang still at its place again.</summary>
        public void Reset() => _started = false;

        /// <summary>Moves the joints on by dt and writes the bones.</summary>
        public void Tick(float dt)
        {
            foreach (Chain c in _chains)
            {
                Vector3 at = c.Parent.position;
                if (!_started || (at - c.ToAt).sqrMagnitude > Jump * Jump) { Settle(c); continue; }
                c.FromAt = c.ToAt; c.FromTurn = c.ToTurn;
                c.ToAt = at; c.ToTurn = c.Parent.rotation;
            }
            for (int i = 0; i < _capsules.Length; i++) Place(ref _capsules[i], !_started);
            _started = true;
            int steps = Mathf.Clamp(Mathf.CeilToInt(dt / Step), dt > 0 ? 1 : 0, MaxSteps);
            float h = steps > 0 ? Mathf.Min(dt / steps, 1f / 60) : 0;
            for (int s = 1; s <= steps; s++) Advance((float)s / steps, h);
            foreach (Chain c in _chains)
            {
                Vector3 head = c.ToAt + c.ToTurn * c.Joints[0].Head;
                foreach (Joint j in c.Joints)
                {
                    j.Mid = (head + j.At) * 0.5f;
                    j.Way = (j.At - head).normalized;
                    head = j.At;
                }
            }
            foreach (Chain c in _chains)
                foreach (Joint j in c.Joints) { j.Bone.localPosition = j.Head; j.Bone.rotation = Facing(j) * j.Now; }
        }

        // Turns a joint about its own length until it faces as the cloth between its neighbours does. Without it a skirt that is spread wide
        // or pushed into a deep fold keeps the light and the thickness of its resting shape.
        private static Quaternion Facing(Joint j)
        {
            if (j.Before == j.After) return Quaternion.identity;
            Vector3 across = j.After.Mid - j.Before.Mid, now = Vector3.ProjectOnPlane(across, j.Way), was = Vector3.ProjectOnPlane(j.Now * j.Across, j.Way);
            float sure = Mathf.Clamp01(now.magnitude / Mathf.Max(across.magnitude, 1e-6f) * 2.5f - 0.5f);
            return Quaternion.AngleAxis(sure * Vector3.SignedAngle(was, now, j.Way), j.Way);
        }

        private void Settle(Chain c)
        {
            c.FromAt = c.ToAt = c.Parent.position;
            c.FromTurn = c.ToTurn = c.Parent.rotation;
            Vector3 head = c.ToAt; Quaternion turn = c.ToTurn; Vector3 scale = c.Parent.lossyScale;
            foreach (Joint j in c.Joints)
            {
                head += turn * Vector3.Scale(j.Head, scale);
                turn *= j.Rest;
                j.Now = turn;
                j.At = j.Target = head + turn * Vector3.up * j.Length;
                j.Speed = Vector3.zero;
            }
        }

        private void Advance(float f, float h)
        {
            _time += h;
            foreach (Chain c in _chains)
            {
                Vector3 head = Vector3.Lerp(c.FromAt, c.ToAt, f);
                Quaternion body = Quaternion.Slerp(c.FromTurn, c.ToTurn, f), turn = body;
                // What hangs still in the bind pose stays as it was made; gravity only counts as far as the body leans.
                Vector3 pull = Physics.gravity - turn * c.Upright * Physics.gravity;
                if (c.Cloth) body = Quaternion.Slerp(Quaternion.identity, Quaternion.FromToRotation(body * c.Upright * Vector3.up, Vector3.up), Level) * body;
                for (int i = 0; i < c.Joints.Length; i++)
                {
                    Joint j = c.Joints[i];
                    if (i == 0) head += turn * j.Head; // every other joint begins where the one above it ends
                    turn *= j.Rest;
                    Vector3 way = Vector3.Lerp(turn * Vector3.up, body * j.Own * Vector3.up, c.Hold);
                    Vector3 target = head + way.normalized * j.Length, carried = (target - j.Target) / h;
                    j.Target = target;
                    j.Start = j.At;
                    float k = j.Omega * j.Omega, d = 2 * j.Damp * j.Omega;
                    float gust = 0.6f + 0.8f * Mathf.PerlinNoise(_time * 0.7f + head.x * 0.8f, head.z * 0.8f + i * 0.35f);
                    j.Speed = (j.Speed + h * (k * (target - j.At) + d * carried + Air * gust * Wind + j.Gravity * pull)) / (1 + h * (d + Air) + h * h * k);
                    j.At += j.Speed * h;
                    j.At = Bend(c, turn, head, j);
                    turn = Quaternion.FromToRotation(turn * Vector3.up, j.At - head) * turn;
                    head = j.At;
                }
            }
            for (int n = 0; n < 2; n++)
            {
                foreach (Link l in _links)
                {
                    Vector3 way = l.B.At - l.A.At;
                    float now = way.magnitude, good = Mathf.Clamp(now, l.Rest * 0.8f, l.Rest * 1.15f);
                    if (now < 1e-5f || Mathf.Approximately(now, good)) continue;
                    way *= 0.5f * l.Strength * (now - good) / now;
                    l.A.At += way;
                    l.B.At -= way;
                }
                foreach (Chain c in _chains)
                {
                    Vector3 head = Vector3.Lerp(c.FromAt, c.ToAt, f);
                    Quaternion turn = Quaternion.Slerp(c.FromTurn, c.ToTurn, f);
                    foreach (Joint j in c.Joints)
                    {
                        if (j == c.Joints[0]) head += turn * j.Head;
                        turn *= j.Rest;
                        for (int i = 0; i < _capsules.Length; i++)
                        {
                            Vector3 side = _capsules[i].Turn * c.Side;
                            j.At = Push(j.At, _capsules[i], j.Clear[i], f, side, j.Keep[i]);
                            Vector3 mid = (head + j.At) * 0.5f, moved = Push(mid, _capsules[i], j.Clear[i], f, side, j.KeepMid[i]);
                            j.At += (moved - mid) * 1.6f;
                        }
                        j.At.y = Mathf.Max(j.At.y, Floor + Mathf.Min(j.Radius, 0.012f));
                        if (!c.Hinged && j.Corners.Length > 0 && Mathf.Min(j.At.y, head.y) < Floor + 0.35f)
                        {
                            float low = Lowest(j, Quaternion.FromToRotation(turn * Vector3.up, j.At - head) * turn, head);
                            j.At.y += Mathf.Max(Floor + 0.003f - low, 0); // no tip of the hem dips into the ground between two chains
                        }
                        j.At = Bend(c, turn, head, j);
                        turn = Quaternion.FromToRotation(turn * Vector3.up, j.At - head) * turn;
                        j.Now = turn;
                        head = j.At;
                    }
                }
            }
            foreach (Chain c in _chains)
                foreach (Joint j in c.Joints)
                    j.Speed = Vector3.ClampMagnitude((j.At - j.Start) / h, 14);
        }

        // Keeps the length of a joint and holds it within a cone round its rest direction, so nothing folds through the body in a roll. A hinge turns about the x axis of its bone only.
        private Vector3 Bend(Chain c, Quaternion turn, Vector3 head, Joint j)
        {
            Vector3 way = j.At - head, rest = turn * Vector3.up;
            if (c.Hinged)
            {
                Vector3 axis = turn * Vector3.right;
                way -= axis * Vector3.Dot(way, axis);
                float angle = way.sqrMagnitude < 1e-9f ? 0 : Mathf.Atan2(Vector3.Dot(Vector3.Cross(rest, way), axis), Vector3.Dot(rest, way)) * Mathf.Rad2Deg;
                return head + Quaternion.AngleAxis(Folded(c, turn, head, axis, Mathf.Clamp(angle, c.Low, c.High)), axis) * rest * j.Length;
            }
            if (way.sqrMagnitude < 1e-9f) return head + rest * j.Length;
            float most = MaxBend; // a skirt may rise over a lifted thigh, but not fold through the body
            if (c.Cloth) most = j != c.Joints[0] ? 105 : MaxBend + 40 * Mathf.Clamp01(Vector3.Dot(Vector3.ProjectOnPlane(way, rest).normalized, turn * c.Out));
            return head + Vector3.RotateTowards(rest, way.normalized, most * Mathf.Deg2Rad, 0).normalized * j.Length;
        }

        // The ground folds a board over: the nearest angle at which none of its corners lies in the floor, or the one at which it lies least deep.
        private float Folded(Chain c, Quaternion turn, Vector3 head, Vector3 axis, float angle)
        {
            const int steps = 60;
            float ground = Floor + 0.002f;
            Joint board = c.Joints[0];
            if (board.Corners.Length == 0 || Lowest(board, Quaternion.AngleAxis(angle, axis) * turn, head) >= ground) return angle;
            float best = angle, near = float.MaxValue, deep = float.MinValue;
            for (int i = 0; i <= steps; i++)
            {
                float a = Mathf.Lerp(c.Low, c.High, i / (float)steps), low = Lowest(board, Quaternion.AngleAxis(a, axis) * turn, head);
                if (low >= ground)
                {
                    if (Mathf.Abs(a - angle) < near) { near = Mathf.Abs(a - angle); best = a; }
                }
                else if (near == float.MaxValue && low > deep) { deep = low; best = a; }
            }
            return best;
        }

        private static float Lowest(Joint j, Quaternion turn, Vector3 head)
        {
            float low = float.MaxValue;
            foreach (Vector3 p in j.Corners) low = Mathf.Min(low, (turn * p).y);
            return head.y + low;
        }

        private static void Place(ref Capsule c, bool first)
        {
            Matrix4x4 m = c.Bone.localToWorldMatrix;
            Vector3 a = m.MultiplyPoint3x4(c.A), b = m.MultiplyPoint3x4(c.B);
            c.FromA = first ? a : c.ToA;
            c.FromB = first ? b : c.ToB;
            c.ToA = a;
            c.ToB = b;
            c.Turn = c.Bone.rotation * c.Bind;
        }

        private static Vector3 Nearest(Vector3 p, Vector3 a, Vector3 b)
        {
            Vector3 d = b - a;
            float s = d.sqrMagnitude;
            return s < 1e-9f ? a : a + d * Mathf.Clamp01(Vector3.Dot(p - a, d) / s);
        }

        private static float Distance(Vector3 p, in Capsule c) => Vector3.Distance(p, Nearest(p, c.ToA, c.ToB));

        // How far cloth has to stay out on its side of a capsule, l metres beside its middle line.
        private static float Wall(float l, float clear) => clear * Mathf.Sqrt(Mathf.Max(1 - l * l / Mathf.Max(Wide * Wide * clear * clear, 1e-9f), 0));

        // The share of that which it already keeps in the bind pose, so that nothing moves there.
        private static float Share(Vector3 p, in Capsule c, float clear, Vector3 side)
        {
            Vector3 way = p - Nearest(p, c.ToA, c.ToB);
            float s = Vector3.Dot(way, side);
            return s <= 0.005f ? 0 : Mathf.Clamp01((s - 0.001f) / Mathf.Max(Wall((way - s * side).magnitude, clear), 1e-6f));
        }

        // Out of a leg: the shortest way, or for cloth with a side (keep > 0) towards that side of the leg. The leg pushes it ahead and never comes through.
        private static Vector3 Push(Vector3 p, in Capsule c, float clear, float f, Vector3 side, float keep)
        {
            Vector3 q = Nearest(p, Vector3.Lerp(c.FromA, c.ToA, f), Vector3.Lerp(c.FromB, c.ToB, f)), way = p - q;
            if (keep > 0)
            {
                float s = Vector3.Dot(way, side), wall = keep * Wall((way - s * side).magnitude, clear);
                return wall > 0 && s < wall ? p + side * (wall - s) : p;
            }
            float d = way.magnitude;
            return d >= clear || d < 1e-5f ? p : q + way * (clear / d);
        }

        /// <summary>Where every joint is, where it was in the bind pose and where it wants to be, seen from her, for tests.</summary>
        public string Report(Transform hero)
        {
            var s = new System.Text.StringBuilder();
            foreach (Chain c in _chains)
            {
                s.Append(c.Zone).Append(' ').Append(c.Joints[0].Bone.name).Append(" hips lean ").Append((Quaternion.Inverse(hero.rotation) * c.Parent.rotation * c.Upright).eulerAngles.ToString("0")).Append('\n');
                foreach (Joint j in c.Joints)
                    s.Append("   ").Append(j.Bone.name).Append(" end ").Append(hero.InverseTransformPoint(j.At).ToString("0.000")).Append(" wants ").Append(hero.InverseTransformPoint(j.Target).ToString("0.000")).Append(" head ").Append(hero.InverseTransformPoint(j.Bone.position).ToString("0.000")).Append(" length ").Append(j.Length.ToString("0.000")).Append(" rest ").Append(j.Rest.eulerAngles.ToString("0")).Append('\n');
            }
            return s.ToString();
        }

        /// <summary>Draws joints and capsules in the editor.</summary>
        public void Draw()
        {
            Gizmos.color = new Color(1, 0.7f, 0.2f);
            foreach (Capsule c in _capsules) { Gizmos.DrawWireSphere(c.ToA, c.R); Gizmos.DrawWireSphere(c.ToB, c.R); Gizmos.DrawLine(c.ToA, c.ToB); }
            Gizmos.color = Color.cyan;
            foreach (Chain c in _chains) foreach (Joint j in c.Joints) { Gizmos.DrawLine(j.Bone.position, j.At); Gizmos.DrawWireSphere(j.At, Mathf.Max(0.005f, j.Radius)); }
        }
    }
}
