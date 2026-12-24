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

    /// <summary>Her arm passes outside of what hangs at her hip: it is lifted sideways, just so far that the hand clears it. The same rule as Stage._apart in tools/blender/hero/posed.py.</summary>
    public sealed class HeroArms
    {
        private sealed class Arm { public string Zone; public Transform Box, Upper; public Vector3 Side, Away, Back, Up; public Vector2 AlongBack, AlongUp; public float Far; public Transform[] Bones; public Vector3[] At; public float[] R; }

        private readonly List<Arm> _arms = new();

        /// <summary>Whether she wears what belongs to a zone.</summary>
        public Func<string, bool> Worn = _ => true;

        public HeroArms(HeroFile file, Func<string, Transform> find)
        {
            foreach (HeroArm a in file.arms ?? Array.Empty<HeroArm>())
            {
                HeroBall[] balls = Array.FindAll(a.balls, b => find(b.bone) != null);
                if (find(a.bone) == null || find(a.arm) == null) continue;
                _arms.Add(new Arm { Zone = a.zone, Box = find(a.bone), Upper = find(a.arm), Side = HeroSprings.FromBlender(a.side), Away = HeroSprings.FromBlender(a.away), Back = HeroSprings.FromBlender(a.back), Up = HeroSprings.FromBlender(a.up), AlongBack = new(a.rangeBack[0], a.rangeBack[1]), AlongUp = new(a.rangeUp[0], a.rangeUp[1]), Far = a.far, Bones = Array.ConvertAll(balls, b => find(b.bone)), At = Array.ConvertAll(balls, b => HeroSprings.FromBlender(b.at)), R = Array.ConvertAll(balls, b => b.r) });
            }
        }

        /// <summary>Runs after everything that hangs has moved. share: 0 while a clip leads the hand to the thing itself.</summary>
        public void Tick(float share)
        {
            foreach (Arm a in _arms)
            {
                if (share <= 0 || !Worn(a.Zone)) continue;
                Quaternion back = Quaternion.Inverse(a.Box.rotation);
                Vector3 shoulder = a.Upper.position, out_ = a.Box.rotation * a.Away, axis = default;
                float most = 0;
                for (int k = 0; k < a.Bones.Length; k++)
                {
                    Vector3 w = a.Bones[k].position + a.Bones[k].rotation * a.At[k], q = back * (w - a.Box.position), lever = w - shoulder, turn = Vector3.Cross(lever, out_);
                    float go = a.Far + a.R[k] - Vector3.Dot(q, a.Side), n = turn.magnitude;
                    if (go <= 0 || n < 1e-6f) continue;
                    go *= Beside(Vector3.Dot(q, a.Back), a.AlongBack, a.R[k], 0.07f) * Beside(Vector3.Dot(q, a.Up), a.AlongUp, a.R[k], 0.06f) / Mathf.Max(n, 0.3f * lever.magnitude);
                    if (go > most) { most = go; axis = turn / n; }
                }
                if (most > 1e-4f) a.Upper.rotation = Quaternion.AngleAxis(Mathf.Min(most * Mathf.Rad2Deg, 30) * share, axis) * a.Upper.rotation;
            }
        }

        // 1 beside the box, fading out before its edges come near.
        private static float Beside(float v, Vector2 range, float r, float soft) => Mathf.SmoothStep(0, 1, (v - range.x + r + soft) / soft) * Mathf.SmoothStep(0, 1, (range.y + r + soft - v) / soft);
    }

    /// <summary>Head and eyes follow something of interest within limits; the eyes go first. She blinks, and her eyes are never quite still.</summary>
    public sealed class HeroFace
    {
        private const float HeadYaw = 62, HeadUp = 24, HeadDown = 32, EyeYaw = 24, EyePitch = 16;

        private readonly Transform _root, _neck, _head;
        private readonly Transform[] _eyes = new Transform[2];
        private readonly Vector3[] _eyeAt = new Vector3[2], _eyeMiddle = new Vector3[2];
        private readonly Quaternion[] _straight = { Quaternion.identity, Quaternion.identity };
        private readonly Quaternion _neckIn, _headIn;
        private readonly System.Random _dice = new(7);
        private readonly SkinnedMeshRenderer[] _faces;
        private readonly int[,] _lids;
        private Vector2 _aim, _aimSpeed, _dart, _look;
        private float _nextBlink = 2, _blink = -1, _nextDart = 1, _weight;

        /// <summary>Finds eyes and lids in the bind pose.</summary>
        public HeroFace(Transform root, Func<string, Transform> find, SkinnedMeshRenderer[] faces, HeroEye[] eyes)
        {
            _root = root;
            _neck = find("Neck");
            _head = find("Head");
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

        /// <summary>Closes the eyes now.</summary>
        public void Blink() => _blink = 0;

        /// <summary>Holds the lids at 0 (open) to 1 (shut), for pictures; below 0 they move by themselves.</summary>
        public float Lid { get; set; } = -1;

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
            Quaternion half = Quaternion.AngleAxis(_aim.x * 0.4f, up) * Quaternion.AngleAxis(-_aim.y * 0.35f, _root.right);
            _neck.rotation = half * _neck.rotation;
            Quaternion rest = Quaternion.AngleAxis(_aim.x * 0.6f, up) * Quaternion.AngleAxis(-_aim.y * 0.65f, Quaternion.AngleAxis(_aim.x * 0.4f, up) * _root.right);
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
