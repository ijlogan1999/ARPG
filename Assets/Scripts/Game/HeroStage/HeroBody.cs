using System;
using System.Collections.Generic;
using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>Spreads the roll of hand and upper arm over the twist bones, so that sleeves and skin do not wring at the wrist and the shoulder, and turns the bone between trunk and upper arm half as far as the arm, so that nothing collapses round the armhole.</summary>
    public sealed class HeroTwist
    {
        private const float Share = 0.6f;

        private struct Limb { public Transform Source, Twist; public Quaternion Rest, TwistRest; public Vector3 Axis; public float Sign; }

        private struct Joint { public Transform Arm, Twist, Half; public Quaternion ArmRest, TwistRest, HalfRest; public Vector3 Ahead; }

        private struct Yoke { public Transform Bone, Chest, Collar, Arm; public Quaternion Rest; public Vector3 Up; public float Height, Share; }

        private readonly Limb[] _limbs = new Limb[4];
        private readonly Joint[] _shoulders = new Joint[2];
        private readonly Yoke[] _yokes = new Yoke[2];

        /// <summary>Takes the bind pose as the state without any roll.</summary>
        public HeroTwist(Func<string, Transform> find, Transform root)
        {
            int n = 0;
            foreach (string side in new[] { "Left", "Right" })
            {
                // the skin at the wrist goes along with the hand, the skin at the shoulder stays behind the upper arm
                _limbs[n++] = New(find(side + "Hand"), find(side + "LowerArm_Twist"), 1);
                Transform arm = find(side + "UpperArm"), twist = find(side + "UpperArm_Twist"), half = find(side + "UpperArm_Half");
                _limbs[n++] = New(arm, twist, -1);
                if (arm != null && twist != null && half != null) _shoulders[n / 2 - 1] = new Joint { Arm = arm, Twist = twist, Half = half, ArmRest = arm.localRotation, TwistRest = twist.localRotation, HalfRest = half.localRotation, Ahead = arm.parent.InverseTransformDirection(root.forward) };
                Transform yoke = find(side == "Left" ? "Yoke_L" : "Yoke_R"), chest = find("UpperChest"), collar = find(side + "Shoulder");
                if (yoke == null || chest == null || collar == null || arm == null) continue;
                Vector3 up = chest.InverseTransformDirection(root.up);
                _yokes[n / 2 - 1] = new Yoke { Bone = yoke, Chest = chest, Collar = collar, Arm = arm, Rest = yoke.localRotation, Up = up, Height = Rise(chest, collar, arm, up), Share = side == "Left" ? -1 : 1.1f };
            }
        }

        // How many degrees a collarbone points upward, seen from the chest.
        private static float Rise(Transform chest, Transform collar, Transform arm, Vector3 up) => Mathf.Rad2Deg * Mathf.Asin(Mathf.Clamp(Vector3.Dot(chest.InverseTransformDirection((arm.position - collar.position).normalized), up), -1, 1));

        private static Limb New(Transform source, Transform twist, float sign)
        {
            if (source == null || twist == null) return default;
            return new Limb { Source = source, Twist = twist, Rest = source.localRotation, TwistRest = twist.localRotation, Sign = sign, Axis = sign > 0 ? source.localPosition.normalized : source.localRotation * Vector3.up };
        }

        /// <summary>After the animation, before anything hangs on it.</summary>
        public void Tick()
        {
            foreach (Limb l in _limbs)
            {
                if (l.Twist == null) continue;
                Quaternion turn = l.Source.localRotation * Quaternion.Inverse(l.Rest);
                if (l.Sign < 0) turn = Quaternion.Inverse(l.Rest) * l.Source.localRotation;
                Vector3 axis = l.Sign < 0 ? Vector3.up : l.Axis;
                float angle = 2 * Mathf.Rad2Deg * Mathf.Atan2(turn.x * axis.x + turn.y * axis.y + turn.z * axis.z, turn.w);
                angle = Mathf.DeltaAngle(0, angle);
                l.Twist.localRotation = Quaternion.AngleAxis(angle * Share * l.Sign, axis) * l.TwistRest;
            }
            foreach (Joint s in _shoulders)
            {
                if (s.Half == null) continue;
                Quaternion swing = s.Arm.localRotation * s.Twist.localRotation * Quaternion.Inverse(s.ArmRest * s.TwistRest);   // the arm's way out of the rest pose without most of its roll
                s.Half.localRotation = Quaternion.Slerp(Quaternion.identity, swing, 0.5f) * s.HalfRest;
                swing.ToAngleAxis(out float angle, out Vector3 axis);
                if (angle > 180) angle = 360 - angle;
                float side = angle > 0.01f ? Vector3.Dot(axis, s.Ahead) : 1;   // raised sideways it keeps its size; held out to the front it draws in, or the armpit opens to a hole
                s.Half.localScale = Vector3.one * (1 - (1 - side * side) * (1 - Mathf.Cos(angle * 0.5f * Mathf.Deg2Rad)));
            }
            foreach (Yoke y in _yokes)
            {
                if (y.Bone == null) continue;
                float e = Mathf.Max(Rise(y.Chest, y.Collar, y.Arm, y.Up) - y.Height, 0);   // a collarbone that comes up pushes the book cover on its side shut behind the head
                y.Bone.localRotation = y.Rest * Quaternion.AngleAxis(y.Share * (e + e * e / 120), Vector3.forward);
            }
        }
    }

    /// <summary>What cloth and skin do at a joint and bones cannot: shapes that the angle of the joint switches on. The same rule as drive() in tools/blender/hero/posed.py, the shapes come from shapes.py.</summary>
    public sealed class HeroShapes
    {
        private sealed class Drive { public Transform Parent, Bone; public Quaternion ParentRest, BoneRest; public Vector3[] Ways; public float[] Matrix, Angles; public List<(SkinnedMeshRenderer mesh, int shape)>[] On; public float[] Now; }

        private readonly List<Drive> _drives = new();
        private readonly Transform _root;

        public HeroShapes(HeroFile file, Func<string, Transform> find, Transform root, SkinnedMeshRenderer[] meshes)
        {
            _root = root;
            foreach (HeroDrive d in file.drives ?? Array.Empty<HeroDrive>())
            {
                if (find(d.parent) == null || find(d.bone) == null) continue;
                int n = d.ways.Length / 3;
                var x = new Drive { Parent = find(d.parent), Bone = find(d.bone), Matrix = d.matrix, Ways = new Vector3[n], Angles = new float[n + 1], On = new List<(SkinnedMeshRenderer, int)>[n - 1], Now = new float[n - 1] };
                x.ParentRest = Quaternion.Inverse(root.rotation) * x.Parent.rotation;
                x.BoneRest = Quaternion.Inverse(root.rotation) * x.Bone.rotation;
                for (int i = 0; i < n; i++) x.Ways[i] = new Vector3(-d.ways[i * 3], d.ways[i * 3 + 2], -d.ways[i * 3 + 1]);
                for (int i = 0; i < n - 1; i++)
                {
                    x.On[i] = new List<(SkinnedMeshRenderer, int)>();
                    x.Now[i] = -1;
                    foreach (SkinnedMeshRenderer m in meshes)
                    {
                        int k = m.sharedMesh.GetBlendShapeIndex(d.shapes[i]);
                        if (k >= 0) x.On[i].Add((m, k));
                    }
                }
                _drives.Add(x);
            }
        }

        /// <summary>Runs last, when every bone of the body is in its place.</summary>
        public void Tick()
        {
            Quaternion root = Quaternion.Inverse(_root.rotation);
            foreach (Drive d in _drives)
            {
                Vector3 way = root * d.Bone.rotation * Quaternion.Inverse(d.BoneRest) * d.Ways[0];
                way = Quaternion.Inverse(root * d.Parent.rotation * Quaternion.Inverse(d.ParentRest)) * way;
                int n = d.Ways.Length;
                for (int i = 0; i < n; i++) d.Angles[i] = Mathf.Acos(Mathf.Clamp(Vector3.Dot(d.Ways[i], way), -1, 1));
                d.Angles[n] = 1;
                for (int k = 1; k < n; k++)
                {
                    float w = 0;
                    for (int i = 0; i <= n; i++) w += d.Angles[i] * d.Matrix[i * (n + 1) + k];
                    w = Mathf.Clamp01(w) * 100;
                    if (Mathf.Abs(w - d.Now[k - 1]) < 0.05f) continue;
                    d.Now[k - 1] = w;
                    foreach ((SkinnedMeshRenderer mesh, int shape) in d.On[k - 1]) mesh.SetBlendShapeWeight(shape, w);
                }
            }
        }
    }

    /// <summary>
    /// Her arms and what hangs at her hips; the same rules as _apart and _loose in tools/blender/hero/posed.py. The hand keeps to the book as the clip lays it there: the whole arm goes out
    /// with the book when that swings against it, and follows it back. Without a book the left arm hangs from the shoulder and swings with her steps.
    /// </summary>
    public sealed class HeroArms
    {
        private const float MostOut = 30, MostIn = 3.4f; // degrees

        private sealed class Arm
        {
            public string Zone;
            public Transform Box, Upper, Hips;
            public Vector3 Side, Away, Back, Up;
            public Vector2 AlongBack, AlongUp;
            public float Far;
            public Transform[] Bones; // of the balls along forearm and hand
            public Vector3[] At;
            public float[] R;
            public bool[] Hand;       // false for the balls of the forearm
            public Vector3 RestAt;    // the box as it hangs when she stands still, seen from the hips
            public Quaternion RestTurn;
            public float On;          // 0..1: how much the clip lays the hand on it
        }

        // How the left arm hangs. Turns are those away from the bind pose, seen from the bone before; the upper arm's from the upright chest.
        private sealed class Loose
        {
            public Arm Of;
            public Transform Root, Chest, Hips, Upper, Lower, Hand;
            public Transform[] Legs, Fingers; // left leg, right leg
            public Vector3[] Down;            // from hip to knee in the bind pose
            public Quaternion[] LegRest, FingerTurn;
            public Quaternion ChestRest, HipsRest, UpperRest, LowerRest, HandRest, UpperTurn, LowerTurn, HandTurn;
            public Vector3 Bend;
            public float Swing, On, Way;
        }

        private readonly List<Arm> _arms = new();
        private readonly Loose _loose;

        /// <summary>Whether she wears what belongs to a zone.</summary>
        public Func<string, bool> Worn = _ => true;

        /// <summary>Takes the places of the boxes from the bind pose.</summary>
        public HeroArms(HeroFile file, Func<string, Transform> find, Transform root)
        {
            Transform hips = find("Hips");
            foreach (HeroArm a in file.arms ?? Array.Empty<HeroArm>())
            {
                HeroBall[] balls = Array.FindAll(a.balls, b => find(b.bone) != null);
                Transform box = find(a.bone);
                if (box == null || find(a.arm) == null || hips == null) continue;
                Quaternion back = Quaternion.Inverse(hips.rotation);
                _arms.Add(new Arm
                {
                    Zone = a.zone, Box = box, Upper = find(a.arm), Hips = hips, Far = a.far, RestAt = back * (box.position - hips.position), RestTurn = back * box.rotation,
                    Side = HeroSprings.FromBlender(a.side), Away = HeroSprings.FromBlender(a.away), Back = HeroSprings.FromBlender(a.back), Up = HeroSprings.FromBlender(a.up),
                    AlongBack = new(a.rangeBack[0], a.rangeBack[1]), AlongUp = new(a.rangeUp[0], a.rangeUp[1]), R = Array.ConvertAll(balls, b => b.r), Hand = Array.ConvertAll(balls, b => !b.bone.Contains("Arm")),
                    Bones = Array.ConvertAll(balls, b => find(b.bone)), At = Array.ConvertAll(balls, b => HeroSprings.FromBlender(b.at)),
                });
            }
            HeroLoose f = file.loose;
            Arm of = f?.fingers is { Length: > 0 } ? _arms.Find(a => a.Zone == f.zone) : null;
            if (of == null || Array.Exists(new[] { "UpperChest", "LeftLowerArm", "LeftHand", "LeftUpperLeg", "LeftLowerLeg", "RightUpperLeg", "RightLowerLeg" }, n => find(n) == null)) return;
            Quaternion own = Quaternion.Inverse(root.rotation);
            Quaternion Rest(Transform t) => own * t.rotation;
            Transform[] legs = { find("LeftUpperLeg"), find("RightUpperLeg") }, knees = { find("LeftLowerLeg"), find("RightLowerLeg") }, fingers = Array.ConvertAll(f.fingers, n => find(n));
            if (Array.Exists(fingers, t => t == null)) return;
            _loose = new Loose
            {
                Of = of, Root = root, Chest = find("UpperChest"), Hips = hips, Upper = of.Upper, Lower = find("LeftLowerArm"), Hand = find("LeftHand"), Legs = legs, Fingers = fingers, Swing = f.swing,
                Down = new[] { own * (knees[0].position - legs[0].position), own * (knees[1].position - legs[1].position) }, LegRest = Array.ConvertAll(legs, Rest), Bend = new Vector3(-f.bend[0], f.bend[2], -f.bend[1]),
                UpperTurn = Turn(f.upper, 0), LowerTurn = Turn(f.lower, 0), HandTurn = Turn(f.hand, 0), FingerTurn = new Quaternion[fingers.Length],
            };
            (_loose.ChestRest, _loose.HipsRest, _loose.UpperRest, _loose.LowerRest, _loose.HandRest) = (Rest(_loose.Chest), Rest(hips), Rest(_loose.Upper), Rest(_loose.Lower), Rest(_loose.Hand));
            for (int i = 0; i < fingers.Length; i++) _loose.FingerTurn[i] = Quaternion.Inverse(Rest(fingers[i].parent)) * Turn(f.turns, i * 4) * Rest(fingers[i]);
        }

        // A turn in Blender's axes (x, y, z, w) in Unity's.
        private static Quaternion Turn(float[] q, int i) => new(q[i], -q[i + 2], q[i + 1], q[i + 3]);

        /// <summary>0..1: how firmly a hand lies on what belongs to a zone, as the clip has it.</summary>
        public float On(string zone)
        {
            float most = 0;
            foreach (Arm a in _arms) if (a.Zone == zone && Worn(zone)) most = Mathf.Max(most, a.On);
            return most;
        }

        /// <summary>Runs after the clips and before anything that hangs has moved: looks where the clips lay the hands, and lets the left arm hang if there is nothing to lay it on.</summary>
        public void Look(float dt)
        {
            foreach (Arm a in _arms)
            {
                a.On = 0;
                Rest(a, out Vector3 at, out Quaternion turn);
                for (int k = 0; k < a.Bones.Length; k++)
                {
                    if (!a.Hand[k]) continue;
                    float deep = Deep(a, k, Ball(a, k), at, turn, out float beside);
                    a.On = Mathf.Max(a.On, Mathf.SmoothStep(0, 1, deep / 0.012f) * beside);
                }
            }
            if (_loose != null) Hang(_loose, dt);
        }

        private void Hang(Loose a, float dt)
        {
            a.On += ((Worn(a.Of.Zone) ? 0 : a.Of.On) - a.On) * (1 - Mathf.Exp(-dt / 0.05f));
            Quaternion root = a.Root.rotation, back = Quaternion.Inverse(root), hips = Quaternion.Inverse(back * a.Hips.rotation * Quaternion.Inverse(a.HipsRest));
            float Ahead(int k)
            {
                Vector3 way = hips * (back * a.Legs[k].rotation * Quaternion.Inverse(a.LegRest[k])) * a.Down[k];
                return Mathf.Atan2(way.z, -way.y) * Mathf.Rad2Deg;
            }
            a.Way += (Mathf.Clamp(a.Swing * (Ahead(1) - Ahead(0)) / 2, -30, 30) - a.Way) * (1 - Mathf.Exp(-dt / 0.07f)); // it goes with the right leg
            if (a.On < 1e-3f) return;
            Quaternion chest = back * a.Chest.rotation * Quaternion.Inverse(a.ChestRest);
            Vector3 up = (chest * Vector3.up + Vector3.up).normalized, right = Vector3.ProjectOnPlane(chest * Vector3.right, up).normalized;
            Quaternion upper = Quaternion.LookRotation(Vector3.Cross(right, up), up) * Quaternion.AngleAxis(-a.Way, Vector3.right) * a.UpperTurn;
            Quaternion lower = upper * a.LowerTurn * Quaternion.AngleAxis(-0.6f * Mathf.Max(a.Way, 0), a.Bend), hand = lower * a.HandTurn, wasLower = a.Lower.rotation, wasHand = a.Hand.rotation;
            a.Upper.rotation = Quaternion.Slerp(a.Upper.rotation, root * upper * a.UpperRest, a.On);
            a.Lower.rotation = Quaternion.Slerp(wasLower, root * lower * a.LowerRest, a.On);
            a.Hand.rotation = Quaternion.Slerp(wasHand, root * hand * a.HandRest, a.On);
            for (int i = 0; i < a.Fingers.Length; i++) a.Fingers[i].localRotation = Quaternion.Slerp(a.Fingers[i].localRotation, a.FingerTurn[i], a.On);
        }

        /// <summary>Runs after everything that hangs has moved. share: 0 while a clip leads the hand to the thing itself.</summary>
        public void Tick(float share)
        {
            foreach (Arm a in _arms)
            {
                if (share <= 0 || !Worn(a.Zone)) continue;
                Rest(a, out Vector3 at, out Quaternion rest);
                Vector3 shoulder = a.Upper.position, away = a.Box.rotation * a.Away, axis = default;
                float most = -9;
                for (int k = 0; k < a.Bones.Length; k++)
                {
                    Vector3 w = Ball(a, k), lever = w - shoulder, turn = Vector3.Cross(lever, away);
                    float n = turn.magnitude, go = Deep(a, k, w, a.Box.position, a.Box.rotation, out float beside) - Mathf.Max(Deep(a, k, w, at, rest, out _), 0);
                    if (n < 1e-6f) continue;
                    go *= (go > 0 ? beside : 1) / Mathf.Max(n, 0.3f * lever.magnitude);
                    if (go > most) { most = go; axis = turn / n; }
                }
                if (axis == default) continue;
                float angle = share * (most > 0 ? Mathf.Min(most * Mathf.Rad2Deg, MostOut) : Mathf.Max(most * Mathf.Rad2Deg, -MostIn) * a.On);
                if (Mathf.Abs(angle) > 0.006f) a.Upper.rotation = Quaternion.AngleAxis(angle, axis) * a.Upper.rotation;
            }
        }

        private static void Rest(Arm a, out Vector3 at, out Quaternion turn)
        {
            turn = a.Hips.rotation;
            at = a.Hips.position + turn * a.RestAt;
            turn *= a.RestTurn;
        }

        private static Vector3 Ball(Arm a, int k) => a.Bones[k].position + a.Bones[k].rotation * a.At[k];

        // How deep a ball is in the box, and how much it is beside it: 1, fading to 0 before its edges come near.
        private static float Deep(Arm a, int k, Vector3 w, Vector3 at, Quaternion turn, out float beside)
        {
            Vector3 q = Quaternion.Inverse(turn) * (w - at);
            beside = Beside(Vector3.Dot(q, a.Back), a.AlongBack, a.R[k], 0.07f) * Beside(Vector3.Dot(q, a.Up), a.AlongUp, a.R[k], 0.06f);
            return a.Far + a.R[k] - Vector3.Dot(q, a.Side);
        }

        private static float Beside(float v, Vector2 range, float r, float soft) => Mathf.SmoothStep(0, 1, (v - range.x + r + soft) / soft) * Mathf.SmoothStep(0, 1, (range.y + r + soft - v) / soft);
    }

    /// <summary>Head and eyes follow something of interest within limits; the eyes go first. She blinks, and her eyes are never quite still.</summary>
    public sealed class HeroFace
    {
        private const float HeadYaw = 62, HeadUp = 24, HeadDown = 32, EyeYaw = 24, EyePitch = 16, TrunkLead = 0.2f, HeadLead = 0.36f;

        private readonly Transform _root, _neck, _head;
        private readonly Transform[] _eyes = new Transform[2], _trunk;
        private readonly Vector3[] _eyeAt = new Vector3[2], _eyeMiddle = new Vector3[2];
        private readonly Quaternion[] _straight = { Quaternion.identity, Quaternion.identity };
        private readonly Quaternion _neckIn, _headIn;
        private readonly System.Random _dice = new(7);
        private readonly SkinnedMeshRenderer[] _faces;
        private readonly int[,] _lids;
        private Vector2 _aim, _aimSpeed, _dart, _look;
        private float _lead, _leadSpeed;
        private float _nextBlink = 2, _blink = -1, _nextDart = 1, _weight;

        /// <summary>Finds eyes and lids in the bind pose.</summary>
        public HeroFace(Transform root, Func<string, Transform> find, SkinnedMeshRenderer[] faces, HeroEye[] eyes)
        {
            _root = root;
            _neck = find("Neck");
            _head = find("Head");
            _trunk = new[] { find("Spine"), find("Chest"), find("UpperChest") };
            _eyes[0] = find("LeftEye");
            _eyes[1] = find("RightEye");
            for (int i = 0; i < _eyes.Length; i++)
            {
                if (_eyes[i] == null) continue;
                HeroEye e = Array.Find(eyes, q => q.bone == _eyes[i].name);
                _eyeAt[i] = _eyes[i].localPosition;
                if (e is { centre: { Length: 3 } }) _eyeMiddle[i] = new Vector3(-e.centre[0], e.centre[1], e.centre[2]); // Blender's bone space to Unity's
                // the model's eyes may already look somewhere at rest; that is taken off first (Blender's axes to Unity's)
                if (e is { gaze: { Length: 3 } }) _straight[i] = Quaternion.Inverse(Quaternion.LookRotation(new Vector3(-e.gaze[0], e.gaze[2], -e.gaze[1])));
            }
            _neckIn = Quaternion.Inverse(_neck.rotation) * root.rotation;
            _headIn = Quaternion.Inverse(_head.rotation) * root.rotation;
            _faces = faces;
            _lids = new int[faces.Length, 2];
            for (int i = 0; i < faces.Length; i++)
            {
                _lids[i, 0] = faces[i].sharedMesh.GetBlendShapeIndex("Blink_L");
                _lids[i, 1] = faces[i].sharedMesh.GetBlendShapeIndex("Blink_R");
            }
        }

        /// <summary>True if the head has lids that can close.</summary>
        public bool CanBlink => _faces.Length > 0 && _lids[0, 0] >= 0;

        /// <summary>The point between her eyes.</summary>
        public Vector3 Middle => _eyes[0] == null || _eyes[1] == null ? _head.position + _root.up * 0.1f : (_eyes[0].TransformPoint(_eyeMiddle[0]) + _eyes[1].TransformPoint(_eyeMiddle[1])) / 2;

        /// <summary>Where her eyes look, in the world.</summary>
        public Vector3 Gaze { get; private set; } = Vector3.forward;

        /// <summary>The middle of one eyeball: 0 left, 1 right.</summary>
        public Vector3 Eye(int i) => _eyes[i] == null ? Middle : _eyes[i].TransformPoint(_eyeMiddle[i]);

        /// <summary>Closes the eyes now.</summary>
        public void Blink() => _blink = 0;

        /// <summary>Holds the lids at 0 (open) to 1 (shut), for pictures; below 0 they move by themselves.</summary>
        public float Lid { get; set; } = -1;

        /// <summary>Before the arms: in a turn the head goes first, then the shoulders, then the hips. <paramref name="ahead"/> are the degrees the body still has to turn.</summary>
        public void Lead(float ahead, float dt)
        {
            _lead = Mathf.SmoothDamp(_lead, Mathf.Clamp(ahead, -75, 75), ref _leadSpeed, 0.05f, 2400, Mathf.Max(dt, 1e-4f));
            for (int i = 0; i < _trunk.Length; i++) _trunk[i].rotation = Quaternion.AngleAxis(_lead * TrunkLead / _trunk.Length, _root.up) * _trunk[i].rotation;
        }

        /// <summary>After the animation. <paramref name="want"/> 0..1 is how much she cares for the point.</summary>
        public void Tick(Vector3 point, float want, float dt)
        {
            Quaternion now = _head.rotation * _headIn;                               // the head's own right, up and forward
            Vector3 way = Quaternion.Inverse(_root.rotation) * (point - Middle); // from the eyes, not from the joint below them: near a camera that is 8 degrees
            float yaw = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg, pitch = Mathf.Atan2(way.y, new Vector2(way.x, way.z).magnitude) * Mathf.Rad2Deg;
            if (Mathf.Abs(yaw) > 115) want = 0;                                      // nobody looks through the back of the head
            _weight = Mathf.MoveTowards(_weight, want, dt * 1.6f);
            float w = _weight * _weight * (3 - 2 * _weight);
            Vector2 goal = new Vector2(Mathf.Clamp(yaw, -HeadYaw, HeadYaw), Mathf.Clamp(pitch, -HeadDown, HeadUp)) * (0.72f * w);
            _aim = Vector2.SmoothDamp(_aim, goal, ref _aimSpeed, 0.22f, 260, Mathf.Max(dt, 1e-4f));
            Vector3 up = _root.up;
            float turn = Mathf.Clamp(_aim.x + _lead * HeadLead, -HeadYaw, HeadYaw);
            Quaternion half = Quaternion.AngleAxis(turn * 0.4f, up) * Quaternion.AngleAxis(-_aim.y * 0.35f, _root.right);
            _neck.rotation = half * _neck.rotation;
            Quaternion rest = Quaternion.AngleAxis(turn * 0.6f, up) * Quaternion.AngleAxis(-_aim.y * 0.65f, Quaternion.AngleAxis(turn * 0.4f, up) * _root.right);
            _head.rotation = rest * _head.rotation;
            Eyes(point, w, dt);
            Lids(dt);
        }

        private void Eyes(Vector3 point, float w, float dt)
        {
            _nextDart -= dt;
            if (_nextDart <= 0)
            {
                _nextDart = Mathf.Lerp(0.5f, 2.6f, Next());
                _dart = new Vector2(Mathf.Lerp(-1, 1, Next()) * 4.5f, Mathf.Lerp(-1, 1, Next()) * 2);
                if (Next() > 0.9f) Blink();                                          // large jumps of the eyes often come with a blink
            }
            Quaternion face = _head.rotation * _headIn;
            Vector3 way = Quaternion.Inverse(face) * (point - Middle);
            Vector2 to = new(Mathf.Atan2(way.x, Mathf.Max(0.01f, way.z)) * Mathf.Rad2Deg, Mathf.Atan2(way.y, new Vector2(way.x, way.z).magnitude) * Mathf.Rad2Deg);
            to = Vector2.Lerp(new Vector2(0, -2), to, w) + _dart;
            to = new Vector2(Mathf.Clamp(to.x, -EyeYaw, EyeYaw), Mathf.Clamp(to.y, -EyePitch, EyePitch * 0.7f));
            _look = Vector2.MoveTowards(_look, to, 420 * dt);
            Gaze = face * Quaternion.Euler(-_look.y, _look.x, 0) * Vector3.forward;
            for (int i = 0; i < _eyes.Length; i++)
            {
                Transform e = _eyes[i];
                if (e == null) continue;
                e.localPosition = _eyeAt[i];
                Quaternion turn = face * Quaternion.Euler(-_look.y, _look.x, 0) * _straight[i] * Quaternion.Inverse(face);
                Vector3 middle = e.TransformPoint(_eyeMiddle[i]);
                e.SetPositionAndRotation(middle + turn * (e.position - middle), turn * e.rotation);
            }
        }

        private void Lids(float dt)
        {
            _nextBlink -= dt;
            if (_nextBlink <= 0) { Blink(); _nextBlink = Mathf.Lerp(2.2f, 6.5f, Next()); }
            if (_blink >= 0) _blink += dt;
            float t = _blink / 0.075f, shut = _blink < 0 ? 0 : t < 1 ? t : Mathf.Max(0, 1 - (_blink - 0.095f) / 0.16f);
            if (_blink > 0.30f) _blink = -1;
            shut = Mathf.Clamp01(shut) * Mathf.Clamp01(shut) * (3 - 2 * Mathf.Clamp01(shut)) + Mathf.Clamp01(-_look.y / EyePitch) * 0.22f; // the lids go down with the gaze
            if (Lid >= 0) shut = Lid;
            for (int i = 0; i < _faces.Length; i++)
                for (int e = 0; e < 2; e++)
                    if (_lids[i, e] >= 0) _faces[i].SetBlendShapeWeight(_lids[i, e], 100 * Mathf.Clamp01(shut));
        }

        private float Next() => (float)_dice.NextDouble();
    }
}
