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
        private const float Level = 0.4f; // how far cloth keeps hanging straight down when the hips tip, instead of going with them like a board; not any more when she is upside down
        private const float Fast = 5, Sudden = 260; // nothing that hangs moves faster beside her body than this (m/s), and no faster does it change its way (m/s2): a push that wants more takes some frames, instead of a jump
        private const float Slip = 0.3f; // cloth beside a leg that comes forward is taken along by it, or slips off sideways if that is so much shorter than the way ahead
        private const float Soft = 0.05f; // over this distance the push changes from the thigh to the shin
        private const float Wide = 1.6f; // so many times wider than it is counts a leg for cloth with a side, so that it does not slip between two chains
        private const float Trail = 1; // cloth may be left behind in a turn of the hips by so much of its speed beyond Fast and Sudden
        private const float KneelFrom = 0.95f, LimpFrom = 1.02f, Weight = 1; // with the belt lower than this the cloth stays on the ground under a leg that kneels on it; it falls by its own weight, and a leg that pushes it gives it no speed
        private const float PressFaster = 1.3f, PressCalmer = 0.4f; // what a hand lies on swings so much faster and calmer
        private const float LoopGives = 0.5f, TurnWeight = 0.0065f, SwingWeight = 0.04f, Lifted = 35; // how easily a push moves the loop a box hangs from, turns the box, swings it; so far beyond its swing the loop is lifted
        private static readonly float[] Places = { 0.25f, 0.5f, 0.75f }; // between two chains beside each other: the cloth there keeps off the legs too

        private sealed class Joint
        {
            public Transform Bone;
            public Quaternion Rest;       // local rotation in the bind pose
            public Vector3 Head;          // local position in the bind pose
            public Quaternion Own;        // from the chain's parent, if nothing above this joint swings
            public float Length, Omega, Damp, Gravity, Radius;
            public float Lead, Calm;      // weights sewn into the hem: so many g it hangs by itself, and so much calmer it swings
            public Vector3 Slack;         // what of that pulls sideways in the bind pose already, seen from the chain's parent
            public float Lift;            // and so many more when a leg lifts it
            public float Face, Turned;    // how far it is turned about its own length: at the end of the last step, and by the legs
            public Vector3 Outside;       // the outer side of the cloth in its bone's space
            public Vector3 Shift;
            public float Most;            // what is heavy swings so many degrees at most; 0 for cloth
            public Vector3 At, Speed, Target, Start;
            public Vector3 Go;            // its speed beside the body in the last step
            public Quaternion Now;        // world rotation after the last step
            public float[] Clear;         // how close it may come to each capsule
            public Vector3[] Corners; // of what it carries, in its bone's space: none of them dips into the ground
            public float[] Keep, KeepMid; // cloth with a side: share of the capsule's width it has to stay in front of, 0 for the simple rule
            public Joint Before, After;   // the same joint of the chains beside it in one cloth, itself where the cloth ends
            public Vector3 Across;        // from the middle of Before to the middle of After in the bind pose, in its bone's space
            public Vector3 Mid, Way;
            public bool Hit;              // something has pushed it in this step
            public float Free;            // its speed before anything did
        }

        private sealed class Chain
        {
            public string Zone;
            public Transform Parent;
            public Joint[] Joints;
            public Quaternion Upright;    // from the parent in the bind pose to the world
            public Vector3 FromAt, ToAt;
            public Quaternion FromTurn, ToTurn;
            public Vector3 StepAt;        // where the parent was in the last step
            public Quaternion StepTurn;
            public float Hold;            // how much a joint wants to its own place at the body; the rest follows the joint above
            public bool Hinged;           // turns about one axis only, between Low and High
            public float Low, High;
            public bool Cloth;
            public string ShortZone;      // while this is worn the cloth is a short one, a jacket: it swings Quick times faster
            public float Quick;
            public float Drag;            // of the air: cloth is held back by it, a book hardly
            public Vector3 Side;          // the way out of the body in the bind pose, for cloth that never lets a leg through
            public Vector3 Out;           // the same, seen from the first joint
            public Vector3 Away;          // the same, seen from the chain's parent
            public float Press, Under, Limp; // 0..1: a hand lies on it; she kneels on it; she is so low that it falls by its own weight
        }

        private struct Capsule { public Transform Bone; public Vector3 A, B, FromA, FromB, ToA, ToB; public float R; public bool Round; public Quaternion Bind, Turn; }
        private struct Link { public Joint A, B; public float Rest, Strength; }

        /// <summary>The cloth between two chains at one height: three places between the ends of the joints, three between their middles.</summary>
        private sealed class Span
        {
            public Chain A, B;
            public int Row, Group;
            public Vector3[] Side, Away;  // of every place, in the world of the bind pose and seen from the parent of A
            public float[,] Clear, Keep;  // of every place, for every capsule
        }

        /// <summary>What hangs at her hip as a box lies outside the cloth: leg, cloth, box, in this order.</summary>
        private sealed class Box
        {
            public string Zone;
            public Chain Chain;
            public Joint Loop, Body;      // the loop it hangs from may be missing
            public Vector3 At, Side, Back, Up; // a point of its inner side, the way out, its two edges, in its bone's space
            public Vector2 AlongBack, AlongUp;
            public Vector3[] Points;      // of its inner side
            public float[,] Clear;        // of every point, for every capsule
            public float Turn, Gap, Was;
            public Dictionary<Joint, Vector2> Most = new(); // how near the end and the middle of a joint of the cloth may come to the inner side
            public float[][] Between;     // the same for the places of every span
        }

        private readonly List<Chain> _chains = new();
        private readonly List<Box> _boxes = new();
        private readonly List<Link> _links = new();
        private readonly List<Span> _spans = new();
        private readonly Capsule[] _capsules;
        private readonly int[] _mates; // the other half of the same leg, -1 for the hips
        private float _time;
        private bool _started;

        /// <summary>Height of the ground under her, in the world.</summary>
        public float Floor;

        /// <summary>Speed of the air in metres per second.</summary>
        public Vector3 Wind;

        /// <summary>Whether she wears what belongs to a zone. Only then it pushes the cloth.</summary>
        public System.Func<string, bool> Worn = _ => true;

        /// <summary>0..1: how firmly a hand lies on what belongs to a zone.</summary>
        public System.Func<string, float> Pressed = _ => 0;

        /// <summary>Reads chains and capsules from the bind pose. Call before any animation has moved the bones.</summary>
        public HeroSprings(HeroFile file, System.Func<string, Transform> find, Transform root)
        {
            var capsules = new List<Capsule>();
            foreach (HeroCapsule c in file.colliders)
            {
                Transform b = find(c.bone);
                if (b == null) { Debug.LogWarning("[HeroStage] no bone " + c.bone + " for a capsule"); continue; }
                capsules.Add(new Capsule { Bone = b, A = FromBlender(c.a), B = FromBlender(c.b), R = c.r, Round = c.round, Bind = Quaternion.Inverse(b.rotation) });
            }
            _capsules = capsules.ToArray();
            for (int i = 0; i < _capsules.Length; i++) Place(ref _capsules[i], true);
            _mates = new int[_capsules.Length];
            for (int i = 0; i < _mates.Length; i++)
            {
                string own = _capsules[i].Bone.name, other = own.Contains("UpperLeg") ? own.Replace("UpperLeg", "LowerLeg") : own.Replace("LowerLeg", "UpperLeg");
                _mates[i] = other == own ? -1 : System.Array.FindIndex(_capsules, c => c.Bone.name == other);
            }
            var byName = new Dictionary<string, Chain>();
            foreach (HeroSpring s in file.springs)
            {
                var joints = new List<Joint>();
                foreach (string n in s.chain)
                {
                    Transform b = find(n);
                    if (b == null) { Debug.LogWarning("[HeroStage] no bone " + n + " in the model"); break; }
                    joints.Add(new Joint { Bone = b, Own = joints.Count == 0 ? b.localRotation : joints[^1].Own * b.localRotation, Rest = b.localRotation, Head = b.localPosition, Omega = Mathf.PI * 2 * Mathf.Max(0.1f, s.stiffness), Damp = s.damping, Gravity = s.gravity, Radius = s.radius, Most = s.most is { Length: > 0 } ? s.most[Mathf.Min(joints.Count, s.most.Length - 1)] : 0 });
                }
                if (joints.Count == 0) continue;
                for (int i = 0; i < joints.Count; i++)
                {
                    Joint j = joints[i];
                    j.Length = i + 1 < joints.Count ? joints[i + 1].Head.magnitude : s.tip > 0 ? s.tip : i > 0 ? joints[i - 1].Length : 0.15f;
                    j.Now = j.Bone.rotation;
                    j.At = j.Bone.position + j.Now * Vector3.up * j.Length;
                    if (s.lead is { Length: 3 } && i >= s.lead[2]) { j.Lead = s.lead[0]; j.Calm = s.lead[1]; j.Slack = Quaternion.Inverse(joints[0].Bone.parent.rotation) * Vector3.ProjectOnPlane(Physics.gravity, j.Now * Vector3.up); }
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
                    j.Outside = Quaternion.Inverse(j.Now) * side;
                    j.Keep = new float[_capsules.Length];
                    j.KeepMid = new float[_capsules.Length];
                    if (!s.over) continue;
                    for (int c = 0; c < _capsules.Length; c++)
                    {
                        j.Keep[c] = Share(j.At, _capsules[c], j.Clear[c], side);
                        j.KeepMid[c] = Share((j.At + j.Bone.position) * 0.5f, _capsules[c], j.Clear[c], side);
                    }
                }
                var chain = new Chain { Zone = s.zone, Parent = parent, Joints = joints.ToArray(), Upright = Quaternion.Inverse(parent.rotation) * root.rotation, Hold = Mathf.Clamp01(s.hold), Side = side, Away = Quaternion.Inverse(parent.rotation) * side, Out = Quaternion.Inverse(joints[0].Bone.rotation) * side, Cloth = s.over, ShortZone = s.shortZone, Quick = s.shortRate, Drag = s.drag > 0 ? s.drag : Air };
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
            foreach (HeroLink l in file.links) AddSpans(l, byName);
            foreach (HeroLink l in file.near ?? System.Array.Empty<HeroLink>()) AddSpans(l, byName);
            _spans.Sort((x, y) => x.Group.CompareTo(y.Group));
            foreach (Chain c in _chains)
                foreach (Joint j in c.Joints)
                {
                    if (j.Before == null && j.After == null) continue;
                    j.Before ??= j;
                    j.After ??= j;
                    j.Across = Quaternion.Inverse(j.Now) * (j.After.At + j.After.Bone.position - j.Before.At - j.Before.Bone.position);
                }
            foreach (HeroBox x in file.boxes ?? System.Array.Empty<HeroBox>()) AddBox(x);
        }

        private void AddBox(HeroBox x)
        {
            Chain c = _chains.Find(k => k.Joints[^1].Bone.name == x.bone);
            if (c == null) { Debug.LogWarning("[HeroStage] nothing hangs on " + x.bone); return; }
            Joint body = c.Joints[^1];
            var b = new Box { Zone = x.zone, Chain = c, Body = body, At = FromBlender(x.at), Side = FromBlender(x.side), Back = FromBlender(x.back), Up = FromBlender(x.up), AlongBack = new(x.rangeBack[0], x.rangeBack[1]), AlongUp = new(x.rangeUp[0], x.rangeUp[1]), Turn = x.turn, Gap = x.gap, Points = new Vector3[x.points.Length / 3], Between = new float[_spans.Count][] };
            if (c.Joints.Length > 1) { b.Loop = c.Joints[^2]; b.Loop.Lift = Lifted; }
            b.Clear = new float[b.Points.Length, _capsules.Length];
            for (int k = 0; k < b.Points.Length; k++)
            {
                b.Points[k] = FromBlender(new[] { x.points[k * 3], x.points[k * 3 + 1], x.points[k * 3 + 2] });
                for (int i = 0; i < _capsules.Length; i++) b.Clear[k, i] = Mathf.Min(_capsules[i].R + x.cloth, Distance(body.Bone.position + body.Now * b.Points[k], _capsules[i]) - 0.001f);
            }
            float Near(Vector3 p) => Mathf.Max(Vector3.Dot(Quaternion.Inverse(body.Now) * (p - body.Bone.position) - b.At, b.Side), -b.Gap);
            foreach (Chain k in _chains)
                if (k.Cloth)
                    foreach (Joint j in k.Joints) b.Most[j] = new Vector2(Near(j.At), Near((j.At + j.Bone.position) * 0.5f));
            for (int s = 0; s < _spans.Count; s++)
            {
                Joint ja = _spans[s].A.Joints[_spans[s].Row], jb = _spans[s].B.Joints[_spans[s].Row];
                b.Between[s] = new float[Places.Length * 2];
                for (int q = 0; q < b.Between[s].Length; q++) b.Between[s][q] = Near(Place(ja, jb, ja.Bone.position, jb.Bone.position, q));
            }
            _boxes.Add(b);
        }

        // The q-th place between two joints beside each other: three between their ends, three between their middles.
        private static Vector3 Place(Joint a, Joint b, Vector3 headA, Vector3 headB, int q)
        {
            float x = Places[q % Places.Length];
            return q < Places.Length ? Vector3.Lerp(a.At, b.At, x) : Vector3.Lerp(a.At + headA, b.At + headB, x) * 0.5f;
        }

        private void AddSpans(HeroLink l, Dictionary<string, Chain> byName)
        {
            if (!byName.TryGetValue(l.a, out Chain a) || !byName.TryGetValue(l.b, out Chain b) || !a.Cloth || !b.Cloth) return;
            int n = Places.Length * 2;
            for (int row = 0; row < Mathf.Min(a.Joints.Length, b.Joints.Length); row++)
            {
                var s = new Span { A = a, B = b, Row = row, Group = l.group, Side = new Vector3[n], Away = new Vector3[n], Clear = new float[n, _capsules.Length], Keep = new float[n, _capsules.Length] };
                Joint ja = a.Joints[row], jb = b.Joints[row];
                for (int q = 0; q < n; q++)
                {
                    float x = Places[q % Places.Length];
                    s.Side[q] = Vector3.Lerp(a.Side, b.Side, x).normalized;
                    s.Away[q] = Quaternion.Inverse(a.Parent.rotation) * s.Side[q];
                    Vector3 p = Place(ja, jb, ja.Bone.position, jb.Bone.position, q);
                    for (int c = 0; c < _capsules.Length; c++)
                    {
                        s.Clear[q, c] = Mathf.Min(_capsules[c].R + ja.Radius, Distance(p, _capsules[c]) - 0.001f);
                        s.Keep[q, c] = Share(p, _capsules[c], s.Clear[q, c], s.Side[q]);
                    }
                }
                _spans.Add(s);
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
            Face(1);
            foreach (Chain c in _chains)
                foreach (Joint j in c.Joints) { j.Bone.localPosition = j.Head; j.Bone.rotation = Quaternion.AngleAxis(j.Face, j.Way) * j.Now; }
        }

        // Turns every joint of the cloth about its own length until it faces as the cloth between its neighbours does. Without it a skirt that is spread wide
        // or pushed into a deep fold keeps the light and the thickness of its resting shape. At the edge of the cloth a joint faces as the one above it.
        private void Face(float f)
        {
            foreach (Chain c in _chains)
            {
                Vector3 head = Root(c, f);
                foreach (Joint j in c.Joints)
                {
                    j.Mid = (head + j.At) * 0.5f;
                    j.Way = (j.At - head).normalized;
                    head = j.At;
                }
            }
            foreach (Chain c in _chains)
            {
                float face = 0;
                Vector3 away = Quaternion.Slerp(c.FromTurn, c.ToTurn, f) * c.Away;
                foreach (Joint j in c.Joints)
                {
                    if (!c.Cloth) { j.Face = j.Turned; continue; }
                    if (j.Before != j.After)
                    {
                        Vector3 across = j.After.Mid - j.Before.Mid, now = Vector3.ProjectOnPlane(across, j.Way), was = Vector3.ProjectOnPlane(j.Now * j.Across, j.Way);
                        float sure = Mathf.Clamp01(now.magnitude / Mathf.Max(across.magnitude, 1e-6f) * 2.5f - 0.5f);
                        face = sure * Vector3.SignedAngle(was, now, j.Way);
                    }
                    j.Face = face = Flat(j, face, away);
                }
            }
        }

        // Cloth that lies on the ground lies flat: its outside is up when it trails away from her, down when it is tucked under her.
        private float Flat(Joint j, float face, Vector3 away)
        {
            float low = Mathf.SmoothStep(0, 1, Mathf.Clamp01((Floor + 0.2f - j.Mid.y) / 0.1f) * Mathf.Clamp01((0.8f - Mathf.Abs(j.Way.y)) / 0.4f));
            if (low <= 0) return face;
            Vector3 up = Vector3.ProjectOnPlane(Vector3.up, j.Way);
            away.y = 0;
            if (Vector3.Dot(j.Way, away) <= -0.2f) up = -up;
            return face + low * Mathf.DeltaAngle(face, Vector3.SignedAngle(Vector3.ProjectOnPlane(j.Now * j.Outside, j.Way), up, j.Way));
        }

        private void Settle(Chain c)
        {
            c.FromAt = c.ToAt = c.Parent.position;
            c.FromTurn = c.ToTurn = c.StepTurn = c.Parent.rotation;
            c.StepAt = c.ToAt;
            Vector3 head = c.ToAt; Quaternion turn = c.ToTurn; Vector3 scale = c.Parent.lossyScale;
            foreach (Joint j in c.Joints)
            {
                head += turn * Vector3.Scale(j.Head, scale);
                turn *= j.Rest;
                j.Now = turn;
                j.At = j.Target = head + turn * Vector3.up * j.Length;
                j.Speed = j.Go = Vector3.zero;
                j.Face = j.Turned = 0;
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
                if (c.Cloth)
                {
                    Vector3 up = body * c.Upright * Vector3.up;
                    float level = Level * (1 - Mathf.SmoothStep(0, 1, (Vector3.Angle(up, Vector3.up) - 60) / 60));
                    body = Quaternion.Slerp(Quaternion.identity, Quaternion.FromToRotation(up, Vector3.up), level) * body;
                }
                bool jacket = c.Quick > 0 && Worn(c.ShortZone); // has no weights in its hem
                float quick = jacket ? c.Quick : 1;
                c.Press = Mathf.Clamp01(Pressed(c.Zone));
                for (int i = 0; i < c.Joints.Length; i++)
                {
                    Joint j = c.Joints[i];
                    if (i == 0)
                    {
                        head += turn * j.Head; // every other joint begins where the one above it ends
                        c.Under = c.Cloth ? Mathf.Clamp01((KneelFrom - head.y + Floor) / 0.2f) : 0;
                        c.Limp = c.Cloth ? Mathf.Clamp01((LimpFrom - head.y + Floor) / 0.1f) : 0;
                    }
                    turn *= j.Rest;
                    Vector3 way = Vector3.Lerp(turn * Vector3.up, body * j.Own * Vector3.up, c.Hold);
                    Vector3 target = head + way.normalized * j.Length, carried = (target - j.Target) / h;
                    j.Target = target;
                    j.Start = j.At;
                    float w = j.Omega * quick * (1 + PressFaster * c.Press), k = w * w, d = 2 * (j.Damp + PressCalmer * c.Press + (jacket ? 0 : j.Calm)) * w;
                    if (j.Most > 0)
                    {
                        float hard = 1 + 8 * Mathf.SmoothStep(0, 1, Vector3.Angle(target - head, j.At - head) / j.Most * 2 - 1); // the further out, the harder it gets
                        k *= hard;
                        d *= Mathf.Sqrt(hard);
                    }
                    float gust = 0.6f + 0.8f * Mathf.PerlinNoise(_time * 0.7f + head.x * 0.8f, head.z * 0.8f + i * 0.35f);
                    j.Speed = (j.Speed + h * (k * (target - j.At) + d * carried + c.Drag * gust * Wind + j.Gravity * pull + Weight * c.Limp * Physics.gravity + (jacket ? 0 : j.Lead) * (Physics.gravity - body * j.Slack))) / (1 + h * (d + c.Drag) + h * h * k);
                    j.At += j.Speed * h;
                    j.At = Bend(c, turn, head, j);
                    turn = Quaternion.FromToRotation(turn * Vector3.up, j.At - head) * turn;
                    head = j.At;
                    j.Free = (j.At - j.Start).magnitude / h;
                    j.Hit = false;
                }
            }
            foreach (Box b in _boxes) { b.Was = b.Body.Turned; b.Body.Turned *= Worn(b.Zone) ? Mathf.Exp(-8 * h) : 0; }
            for (int n = 0; n < 2; n++)
            {
                foreach (Box b in _boxes)
                    if (Worn(b.Zone)) Order(b, f);
                foreach (Link l in _links)
                {
                    Vector3 way = l.B.At - l.A.At;
                    float now = way.magnitude, good = Mathf.Clamp(now, l.Rest * 0.8f, l.Rest * 1.15f);
                    if (now < 1e-5f || Mathf.Approximately(now, good)) continue;
                    way *= 0.5f * l.Strength * (now - good) / now;
                    l.A.At += way;
                    l.B.At -= way;
                }
                foreach (Span s in _spans) Between(s, f);
                foreach (Chain c in _chains)
                {
                    Vector3 head = Vector3.Lerp(c.FromAt, c.ToAt, f);
                    Quaternion turn = Quaternion.Slerp(c.FromTurn, c.ToTurn, f);
                    Vector3 away = turn * c.Away;
                    foreach (Joint j in c.Joints)
                    {
                        if (j == c.Joints[0]) head += turn * j.Head;
                        turn *= j.Rest;
                        Vector3 was = j.At;
                        for (int i = 0; i < _capsules.Length; i++)
                        {
                            Vector3 side = Outward(_capsules[i].Turn * c.Side, away);
                            j.At = Push(j.At, i, j.Clear[i], f, side, j.Keep[i], c.Under);
                            Vector3 mid = (head + j.At) * 0.5f, moved = Push(mid, i, j.Clear[i], f, side, j.KeepMid[i], c.Under);
                            j.At += (moved - mid) * 1.6f;
                        }
                        j.Hit |= (j.At - was).sqrMagnitude > 1e-8f;
                        Grounded(c, j, turn, head);
                        j.At = Bend(c, turn, head, j);
                        turn = Quaternion.FromToRotation(turn * Vector3.up, j.At - head) * turn;
                        j.Now = turn;
                        head = j.At;
                    }
                }
            }
            foreach (Box b in _boxes) b.Body.Turned = b.Was + Mathf.Clamp(b.Body.Turned - b.Was, -400 * h, 400 * h);
            foreach (Chain c in _chains)
            {
                Calm(c, f, h);
                foreach (Joint j in c.Joints)
                {
                    Vector3 v = (j.At - j.Start) / h;
                    float n = Mathf.Max(v.magnitude, 1e-9f), gained = j.Hit ? c.Limp * (1 - Mathf.Min(1, j.Free / n)) : 0;
                    j.Speed = v * Mathf.Min(Mathf.Min(1, 14 / n), 1 - gained);
                }
            }
            Face(f);
        }

        // Nothing goes into the ground, and no tip of the hem between two chains dips into it.
        private void Grounded(Chain c, Joint j, Quaternion turn, Vector3 head)
        {
            j.At.y = Mathf.Max(j.At.y, Floor + Mathf.Min(j.Radius, 0.012f));
            if (c.Hinged || j.Corners.Length == 0 || Mathf.Min(j.At.y, head.y) >= Floor + 0.35f) return;
            float low = Lowest(j, Quaternion.AngleAxis(j.Face, j.At - head) * Quaternion.FromToRotation(turn * Vector3.up, j.At - head) * turn, head);
            j.At.y += Mathf.Max(Floor + 0.003f - low, 0);
        }

        // Lengths and cones of a chain again after something has moved its joints.
        private void Settled(Chain c, float f)
        {
            Vector3 head = Vector3.Lerp(c.FromAt, c.ToAt, f);
            Quaternion turn = Quaternion.Slerp(c.FromTurn, c.ToTurn, f);
            foreach (Joint j in c.Joints)
            {
                if (j == c.Joints[0]) head += turn * j.Head;
                turn *= j.Rest;
                j.At = Bend(c, turn, head, j);
                turn = Quaternion.FromToRotation(turn * Vector3.up, j.At - head) * turn;
                j.Now = turn;
                head = j.At;
            }
        }

        // Leg, cloth, box. The legs push the inner side of the box out and turn it about its length, then it holds the cloth between itself and the leg.
        private void Order(Box b, float f)
        {
            Chain c = b.Chain;
            Joint j = b.Body;
            Settled(c, f);
            Quaternion body = Quaternion.Slerp(c.FromTurn, c.ToTurn, f), turn;
            Vector3 root = Root(c, f), away = body * c.Away, head, axis;
            for (int n = 0; ; n++)
            {
                head = b.Loop != null ? b.Loop.At : root;
                axis = (j.At - head).normalized;
                turn = Quaternion.AngleAxis(j.Turned, axis) * j.Now;
                if (n == 6) break;
                float far = 1e-4f;
                Vector3 lever = default, way = default;
                for (int i = 0; i < _capsules.Length; i++)
                {
                    if (_mates[i] < 0) continue; // only thighs and shins
                    Vector3 from = Vector3.Lerp(_capsules[i].FromA, _capsules[i].ToA, f), to = Vector3.Lerp(_capsules[i].FromB, _capsules[i].ToB, f), side = Outward(_capsules[i].Turn * c.Side, away);
                    for (int k = 0; k < b.Points.Length; k++)
                    {
                        Vector3 r = turn * b.Points[k], w = head + r - Nearest(head + r, from, to);
                        float ahead = Vector3.Dot(w, side), beside = (w - ahead * side).sqrMagnitude, clear = b.Clear[k, i];
                        if (beside >= clear * clear) continue;
                        float go = Mathf.Sqrt(clear * clear - beside) - ahead;
                        if (go > far) { far = go; lever = r; way = side; }
                    }
                }
                if (far <= 1e-4f) break;
                Vector3 spin = Vector3.Cross(lever, way);
                float own = Vector3.Dot(spin, axis);
                spin -= axis * own;
                float push = far / ((b.Loop != null ? LoopGives : 0) + own * own / TurnWeight + spin.sqrMagnitude / SwingWeight);
                j.Turned = Mathf.Clamp(j.Turned + own * push / TurnWeight * Mathf.Rad2Deg, -b.Turn, b.Turn);
                Vector3 end = j.At + Vector3.Cross(spin * (push / SwingWeight), j.At - head);
                if (b.Loop != null)
                {
                    b.Loop.At = head + way * (push * LoopGives);
                    b.Loop.At = Bend(c, body * b.Loop.Rest, root, b.Loop);
                    end += b.Loop.At - head;
                }
                j.At = end;
                Settled(c, f);
            }
            foreach (Chain k in _chains)
            {
                if (!k.Cloth) continue;
                Vector3 top = Root(k, f);
                foreach (Joint q in k.Joints)
                {
                    Vector2 most = b.Most[q];
                    Vector3 end = Held(b, q.At, most.x, head, turn), middle = 1.6f * Held(b, (top + q.At) * 0.5f, most.y, head, turn);
                    q.Shift = middle.sqrMagnitude > end.sqrMagnitude ? middle : end;
                    top = q.At;
                }
                foreach (Joint q in k.Joints) q.At += q.Shift;
            }
            for (int s = 0; s < _spans.Count; s++)
            {
                Span p = _spans[s];
                Joint ja = p.A.Joints[p.Row], jb = p.B.Joints[p.Row];
                Vector3 headA = p.Row > 0 ? p.A.Joints[p.Row - 1].At : Root(p.A, f), headB = p.Row > 0 ? p.B.Joints[p.Row - 1].At : Root(p.B, f), way = default;
                float most = 0, at = 0, half = 1;
                for (int q = 0; q < Places.Length * 2; q++)
                {
                    Vector3 moved = Held(b, Place(ja, jb, headA, headB, q), b.Between[s][q], head, turn);
                    if (moved.sqrMagnitude <= most) continue;
                    most = moved.sqrMagnitude; way = moved; at = Places[q % Places.Length]; half = q >= Places.Length ? 1.6f : 1;
                }
                if (most <= 0) continue;
                way *= half / ((1 - at) * (1 - at) + at * at);
                ja.At += way * (1 - at);
                jb.At += way * at;
            }
            foreach (Chain k in _chains)
                if (k.Cloth) Settled(k, f);
        }

        // Cloth goes back behind the inner side of a box, or round its front or hind edge if that is nearer.
        private static Vector3 Held(Box b, Vector3 p, float most, Vector3 head, Quaternion turn)
        {
            Vector3 q = Quaternion.Inverse(turn) * (p - head);
            float out_ = Vector3.Dot(q - b.At, b.Side), deep = out_ - most, y = Vector3.Dot(q, b.Back), z = Vector3.Dot(q, b.Up);
            if (deep <= 0 || out_ >= 0.22f) return Vector3.zero;
            float beyond = Mathf.Max(Mathf.Max(b.AlongBack.x - y, y - b.AlongBack.y), Mathf.Max(b.AlongUp.x - z, z - b.AlongUp.y)), share = Mathf.Clamp01(1 - beyond / 0.04f);
            if (share <= 0) return Vector3.zero;
            float front = Mathf.Max(y - b.AlongBack.x + 0.04f, 0), hind = Mathf.Max(b.AlongBack.y + 0.04f - y, 0);
            return turn * (deep <= Mathf.Min(front, hind) ? -deep * b.Side : front < hind ? -front * b.Back : hind * b.Back) * share;
        }

        // Keeps the way of every joint beside the body within Fast and Sudden.
        private void Calm(Chain c, float f, float h)
        {
            Vector3 at = Vector3.Lerp(c.FromAt, c.ToAt, f), head = at;
            Quaternion body = Quaternion.Slerp(c.FromTurn, c.ToTurn, f), turn = body, was = Quaternion.Inverse(c.StepTurn), now = Quaternion.Inverse(body);
            foreach (Joint j in c.Joints)
            {
                if (j == c.Joints[0]) head += turn * j.Head;
                turn *= j.Rest;
                Vector3 from = was * (j.Start - c.StepAt), go = (now * (j.At - at) - from) / h;
                float spin = c.Cloth ? Trail * (body * from - c.StepTurn * from).magnitude / h : 0;
                go = Vector3.ClampMagnitude(j.Go + Vector3.ClampMagnitude(go - j.Go, Sudden * (1 + spin / Fast) * h), Fast + spin);
                j.At = at + body * (from + go * h);
                Grounded(c, j, turn, head);
                j.At = Bend(c, turn, head, j);
                j.Go = (now * (j.At - at) - from) / h;
                turn = Quaternion.FromToRotation(turn * Vector3.up, j.At - head) * turn;
                j.Now = turn;
                head = j.At;
            }
            c.StepAt = at;
            c.StepTurn = body;
        }

        // The cloth between two chains keeps off the legs too: of the places between them the one that lies deepest moves both chains.
        // Without it a lifted thigh comes up between them.
        private void Between(Span s, float f)
        {
            Joint a = s.A.Joints[s.Row], b = s.B.Joints[s.Row];
            Vector3 headA = s.Row > 0 ? s.A.Joints[s.Row - 1].At : Root(s.A, f), headB = s.Row > 0 ? s.B.Joints[s.Row - 1].At : Root(s.B, f);
            Quaternion body = Quaternion.Slerp(s.A.FromTurn, s.A.ToTurn, f);
            for (int i = 0; i < _capsules.Length; i++)
            {
                float most = 0, at = 0, half = 1;
                Vector3 way = Vector3.zero;
                for (int q = 0; q < s.Side.Length; q++)
                {
                    bool middle = q >= Places.Length;
                    float x = Places[q % Places.Length];
                    Vector3 p = middle ? Vector3.Lerp(a.At + headA, b.At + headB, x) * 0.5f : Vector3.Lerp(a.At, b.At, x);
                    Vector3 moved = Push(p, i, s.Clear[q, i], f, Outward(_capsules[i].Turn * s.Side[q], body * s.Away[q]), s.Keep[q, i], s.A.Under) - p;
                    if (moved.sqrMagnitude <= most) continue;
                    most = moved.sqrMagnitude; way = moved; at = x; half = middle ? 1.6f : 1;
                }
                if (most <= 0) continue;
                way *= half / ((1 - at) * (1 - at) + at * at);
                a.At += way * (1 - at);
                b.At += way * at;
                if (way.sqrMagnitude > 1e-8f) a.Hit = b.Hit = true;
            }
        }

        // Where a chain begins.
        private static Vector3 Root(Chain c, float f) => Vector3.Lerp(c.FromAt, c.ToAt, f) + Quaternion.Slerp(c.FromTurn, c.ToTurn, f) * c.Joints[0].Head;

        // A thigh lifted past the horizontal faces the belly. The cloth on it is pushed up along the body then, never into it.
        private static Vector3 Outward(Vector3 side, Vector3 away) => (side - away * Mathf.Min(Vector3.Dot(side, away), 0)).normalized;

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
            float most = (j.Most > 0 ? j.Most : MaxBend) + j.Lift; // a skirt may rise over a lifted thigh, but not fold through the body
            if (c.Cloth) most = j != c.Joints[0] ? Curl(way, head, j.Length) : MaxBend + 40 * Mathf.Clamp01(1.5f * Vector3.Dot(Vector3.ProjectOnPlane(way, rest).normalized, turn * c.Out));
            return head + Vector3.RotateTowards(rest, way.normalized, most * Mathf.Deg2Rad, 0).normalized * j.Length;
        }

        // How far heavy wool bends from one joint to the next: it may always hang straight down, also from a lifted knee, and lie flat on the
        // ground, but it does not roll up like a ribbon in the air.
        private float Curl(Vector3 way, Vector3 head, float length)
        {
            float near = (1.7f * length - head.y + Floor) / (0.6f * length), hang = (45 - Vector3.Angle(way, Vector3.down)) / 20;
            return Mathf.Lerp(50, 105, Mathf.SmoothStep(0, 1, Mathf.Max(near, hang)));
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

        // How far beside a leg: past its ends the full way counts, a leg is wider than it is only sideways. Otherwise the bent shin pulls the cloth down that lies on the thigh.
        private static float Aside(Vector3 way, Vector3 a, Vector3 b)
        {
            float x = Vector3.Dot(way, (b - a).normalized);
            return Mathf.Sqrt(Mathf.Max(way.sqrMagnitude - x * x, 0) + Wide * Wide * x * x);
        }

        // The share of that which it already keeps in the bind pose, so that nothing moves there.
        private static float Share(Vector3 p, in Capsule c, float clear, Vector3 side)
        {
            Vector3 way = p - Nearest(p, c.ToA, c.ToB);
            float s = Vector3.Dot(way, side);
            return s <= 0.005f || c.Round ? 0 : Mathf.Clamp01((s - 0.001f) / Mathf.Max(Wall(Aside(way - s * side, c.ToA, c.ToB), clear), 1e-6f));
        }

        // As Pushed, only that cloth she kneels on (under: 0..1) stays between the leg and the ground.
        private Vector3 Push(Vector3 p, int i, float clear, float f, Vector3 side, float keep, float under)
        {
            Vector3 moved = Pushed(p, i, clear, f, side, keep);
            if (under <= 0 || moved == p) return moved;
            ref Capsule c = ref _capsules[i];
            Vector3 a = Vector3.Lerp(c.FromA, c.ToA, f), b = Vector3.Lerp(c.FromB, c.ToB, f), q = Nearest(p, a, b);
            float flat = Mathf.Clamp01((0.75f - Mathf.Abs((b - a).normalized.y)) / 0.25f), below = Mathf.Clamp01((q.y - p.y) / 0.02f), low = Mathf.Clamp01((0.35f - q.y + Floor) / 0.1f);
            return Vector3.Lerp(moved, p, under * flat * below * low);
        }

        // Out of a leg: the shortest way, or for cloth with a side (keep > 0) towards that side of the leg. The leg pushes it ahead and never comes through.
        // Of thigh and shin only the nearer one does that: the cloth on the thigh of a bent leg lies behind the shin, and belongs there.
        // What hangs beside the leg and is only brushed by it slips off sideways.
        private Vector3 Pushed(Vector3 p, int i, float clear, float f, Vector3 side, float keep)
        {
            ref Capsule c = ref _capsules[i];
            Vector3 a = Vector3.Lerp(c.FromA, c.ToA, f), b = Vector3.Lerp(c.FromB, c.ToB, f), q = Nearest(p, a, b), way = p - q;
            if (keep > 0)
            {
                float s = Vector3.Dot(way, side), near = 1;
                Vector3 beside = way - s * side, line = (b - a).normalized;
                float wall = keep * Wall(Aside(beside, a, b), clear), ahead = wall - s;
                if (wall <= 0 || ahead <= 0) return p;
                if (_mates[i] >= 0)
                {
                    ref Capsule m = ref _capsules[_mates[i]];
                    near = Mathf.Clamp01((Vector3.Distance(p, Nearest(p, Vector3.Lerp(m.FromA, m.ToA, f), Vector3.Lerp(m.FromB, m.ToB, f))) - way.magnitude) / Soft + 0.5f);
                    if (near <= 0) return p;
                }
                float along = Vector3.Dot(beside, line);
                beside -= along * line;
                float far = beside.magnitude, off = far > 1e-4f ? Wide * Mathf.Sqrt(Mathf.Max(clear * clear - along * along, 0)) - far : 9;
                float front = Mathf.Clamp01((off - Slip * ahead) / 0.02f + 0.5f);
                return p + (side * (front * ahead) + beside * ((1 - front) * Mathf.Min(off, 1) / Mathf.Max(far, 1e-9f))) * near;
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
