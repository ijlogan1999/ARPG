using System;
using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>
    /// Keeps a foot where it was set down. Clips laid over each other (starting, stopping, turning, walk into run) would drag the feet;
    /// here a foot that bears weight in the clips keeps its spot and its direction on the ground, and the leg makes up for the difference
    /// until it is lifted again: first the heel comes up, then the hips sink a little. A foot that is left behind too far takes a quick step
    /// instead of dragging. Once she stands, a foot still in the air goes straight to its place, and feet left too far out are gathered with
    /// a small step each. Soles never go into the ground and a foot in the air keeps clear of the other one.
    /// </summary>
    public sealed class HeroFeet
    {
        private const float Longest = 0.20f, Most = 0.44f, Widest = 34, Untidy = 0.035f, Askew = 14; // metres and degrees a foot may be held back: until a step, at all, and when she stands
        private const float Near = 0.012f, Away = 0.045f, High = 0.06f, Higher = 0.12f, Settle = 0.09f, Sink = 0.045f, Heel = 48, Gap = 0.135f, Straight = 0.99f;
        private const float StepTime = 0.30f, Pause = 0.12f, HurryTime = 0.17f, LandTime = 0.24f;

        private sealed class Leg
        {
            public Transform Hip, Knee, Ankle, Toe;
            public Vector3 Heel, Ball, Tip, Right;  // under the sole, in the space of ankle and toe
            public Vector3 HeelWas, BallWas, Goal;  // where the sole really was at the end of the last frame, and where the ankle goes now
            public Vector3 Off, OffSpeed, From;
            public Quaternion Turn;
            public float Yaw, YawSpeed, FaceFrom, FaceWas, Side, Borne, Low, Clear, Deep, Step = -1, Time, Rise;
        }

        private readonly Leg[] _legs = new Leg[2];
        private readonly Transform _hips, _body;
        private float _sunk, _deep, _still;
        private bool _known, _stood;

        /// <summary>How far each foot is held back from its place in the clip, in metres: left, right.</summary>
        public Vector2 Held => new(_legs[0]?.Off.magnitude ?? 0, _legs[1]?.Off.magnitude ?? 0);
        /// <summary>0..1: how much each foot bears: left, right.</summary>
        public Vector2 Borne => new(_legs[0]?.Borne ?? 0, _legs[1]?.Borne ?? 0);

        /// <summary>Measures the soles in the bind pose, in which she stands on the ground.</summary>
        public HeroFeet(Func<string, Transform> find, Transform body)
        {
            _hips = find("Hips");
            _body = body;
            for (int i = 0; i < 2; i++)
            {
                string s = i == 0 ? "Left" : "Right";
                Leg l = new() { Hip = find(s + "UpperLeg"), Knee = find(s + "LowerLeg"), Ankle = find(s + "Foot"), Toe = find(s + "Toes"), Side = i == 0 ? -1 : 1 };
                if (l.Hip == null || l.Knee == null || l.Ankle == null || l.Toe == null || _hips == null) return;
                float ground = body.position.y;
                Vector3 a = l.Ankle.position, t = l.Toe.position, ahead = t - a;
                ahead.y = 0;
                ahead = ahead.normalized;
                l.Heel = l.Ankle.InverseTransformPoint(new Vector3(a.x, ground, a.z) - ahead * 0.045f);
                l.Right = l.Ankle.InverseTransformDirection(Vector3.Cross(Vector3.up, ahead));
                l.Ball = l.Toe.InverseTransformPoint(new Vector3(t.x, ground, t.z));
                l.Tip = l.Toe.InverseTransformPoint(new Vector3(t.x, ground, t.z) + ahead * 0.065f);
                _legs[i] = l;
            }
        }

        /// <summary>Forgets where the feet stood, after she was put somewhere else.</summary>
        public void Reset()
        {
            _known = _stood = false;
            _sunk = _deep = _still = 0;
            foreach (Leg l in _legs) if (l != null) Free(l);
        }

        /// <summary>After the clips, before twist bones and everything that hangs. <paramref name="down"/>: what the clips say each foot bears; <paramref name="still"/>: she stands or comes to a stand now.</summary>
        public void Tick(float dt, float ground, Vector2 down, bool still)
        {
            if (_legs[1] == null) return;
            bool first = !_known; // nothing to hold on to yet: the feet go to their ground at once
            _still = still ? _still + dt : 0;
            if (_known && dt > 0) Steps(still);
            _stood = still;
            for (int i = 0; i < 2; i++) Hold(_legs[i], dt, ground, still ? 1 : i == 0 ? down.x : down.y);
            _known = true;
            Part(_legs[0], _legs[1]);
            Part(_legs[1], _legs[0]);
            float need = 0, deep = 0;
            foreach (Leg l in _legs) deep = Mathf.Max(deep, l.Deep * l.Borne);
            _deep = Mathf.MoveTowards(_deep, deep, first ? 1 : 0.25f * dt); // with one foot in a hollow she stands lower, not on her toes
            if (_deep > 1e-5f) _hips.position += Vector3.down * _deep;
            foreach (Leg l in _legs) { Vector3 at = Raise(l, out _); need = Mathf.Max(need, Lack(l, at) * l.Borne); }
            _sunk = Mathf.MoveTowards(_sunk, Mathf.Min(need, Sink), first ? 1 : 0.45f * dt);
            if (_sunk > 1e-5f) _hips.position += Vector3.down * _sunk;
            foreach (Leg l in _legs)
            {
                Vector3 at = Raise(l, out Quaternion heel);
                if ((at - l.Ankle.position).sqrMagnitude > 1e-9f || l.Yaw != 0) Reach(l, at, heel);
                l.HeelWas = l.Ankle.TransformPoint(l.Heel);
                l.BallWas = l.Toe.TransformPoint(l.Ball);
            }
        }

        // Who takes a step of its own now.
        private void Steps(bool still)
        {
            bool free = _legs[0].Step < 0 && _legs[1].Step < 0;
            Leg far = Bad(_legs[0]) > Bad(_legs[1]) ? _legs[0] : _legs[1], other = far == _legs[0] ? _legs[1] : _legs[0];
            if (still && !_stood) { foreach (Leg l in _legs) if (l.Step < 0 && l.Borne < 0.5f && l.Low > 0.012f) Begin(l, LandTime); }
            else if (!free) return;
            else if (still) { if (_still > Pause && (far.Off.sqrMagnitude > Untidy * Untidy || Mathf.Abs(far.Yaw) > Askew)) Begin(far, StepTime); }
            else if (far.Borne > 0.5f && far.Off.magnitude > (other.Borne > 0.5f ? Longest : Most * 0.95f)) Begin(far, HurryTime);
        }

        private static float Bad(Leg l) => l.Off.magnitude + Mathf.Abs(l.Yaw) * 0.0025f;

        private static void Begin(Leg l, float time)
        {
            l.Step = 0;
            l.Time = time;
            l.From = l.Goal;
            Vector3 way = l.From - l.Ankle.position;
            l.Rise = Mathf.Clamp(0.02f + 0.18f * new Vector2(way.x, way.z).magnitude, 0.02f, 0.07f); // the further, the higher
            l.FaceFrom = l.FaceWas + l.Yaw;
        }

        private static void Free(Leg l) { l.Off = l.OffSpeed = Vector3.zero; l.Yaw = l.YawSpeed = l.Borne = l.Clear = 0; l.Step = -1; }

        // Where this foot goes: its place in the clip and how far it is held back from it.
        private void Hold(Leg l, float dt, float ground, float down)
        {
            Vector3 a = l.Ankle.position, heel = l.Ankle.TransformPoint(l.Heel) - a, ball = l.Toe.TransformPoint(l.Ball) - a, tip = l.Toe.TransformPoint(l.Tip) - a;
            float h = a.y + heel.y - ground, b = a.y + Mathf.Min(ball.y, tip.y) - ground, low = Mathf.Min(h, b), face = Face(l), rise = 0;
            if (!_known || dt <= 0 || (a + l.Off + ball - l.BallWas).sqrMagnitude > 0.36f)
            {
                Free(l);
                l.Borne = down * (1 - Mathf.SmoothStep(0, 1, Mathf.InverseLerp(Near, 0.035f, low)));
            }
            else if (l.Step >= 0)
            {
                l.Step += dt / l.Time;
                l.Borne = 0;
                l.OffSpeed = Vector3.zero;
                l.YawSpeed = 0;
                float left = 1 - Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0.1f, 0.82f, l.Step)); // up first, then on, then down
                Vector3 back = l.From - a;
                back.y = 0;
                l.Off = back * left;
                l.Yaw = Mathf.DeltaAngle(face, l.FaceFrom) * left;
                rise = l.Rise * Mathf.Min(Mathf.SmoothStep(0, 1, l.Step / 0.4f), 1 - Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0.45f, 1, l.Step))); // sets down softly
                if (l.Step >= 1) l.Step = -1;
            }
            else
            {
                // a foot that comes down bears when it touches; one that bears may be drawn up a little by the blend
                float c = l.Borne = down * (1 - Mathf.SmoothStep(0, 1, l.Borne < 0.5f ? Mathf.InverseLerp(Near, 0.035f, low) : Mathf.InverseLerp(High, Higher, low)));
                l.Yaw = Mathf.Clamp(l.Yaw - Mathf.DeltaAngle(l.FaceWas, face) * c, -Widest, Widest); // further than that the foot turns on its ball
                Quaternion turn = Quaternion.AngleAxis(l.Yaw, Vector3.up);
                // the point that bears stays: the ball once it is down, before that the heel
                float share = Mathf.Max(Touches(b), 1 - Touches(h));
                Vector3 moved = Vector3.Lerp(a + l.Off + turn * heel - l.HeelWas, a + l.Off + turn * ball - l.BallWas, share);
                moved.y = 0;
                l.Off -= moved * c;
                l.Off = Vector3.Lerp(Vector3.SmoothDamp(l.Off, Vector3.zero, ref l.OffSpeed, Settle, 20, dt), l.Off, c);
                l.Yaw = Mathf.Lerp(Mathf.SmoothDampAngle(l.Yaw, 0, ref l.YawSpeed, Settle, 2000, dt), l.Yaw, c);
                l.Off = Vector3.ClampMagnitude(l.Off, Most);
            }
            // clips that fade into each other can draw a foot along just above the stones: while it goes on it is kept a little higher
            Vector3 gone = a + l.Off + ball - l.BallWas;
            gone.y = 0;
            float fast = dt > 0 && _known && l.Step < 0 ? gone.magnitude / dt : 0;
            l.Clear = Mathf.MoveTowards(l.Clear, (1 - l.Borne) * Mathf.InverseLerp(0.2f, 0.7f, fast) * Mathf.Max(0, 0.024f - low - rise), 0.7f * dt);
            l.FaceWas = face;
            l.Low = low;
            l.Turn = Quaternion.AngleAxis(l.Yaw, Vector3.up);
            l.Goal = a + l.Off + Vector3.up * (rise + l.Clear + (low < 0 ? -low : -low * l.Borne));
            l.Deep = ground - HeroGround.Level(l.Goal + ball, ground); // each foot finds its own depth in a puddle
            l.Goal.y -= l.Deep;
        }

        // A foot in the air goes round the one that stands.
        private void Part(Leg l, Leg other)
        {
            Vector3 to = l.Goal - other.Goal;
            to.y = 0;
            float near = Gap - to.magnitude;
            if (near > 0) l.Goal += _body.right * (l.Side * near * (1 - l.Borne));
        }

        private static float Touches(float height) => 1 - Mathf.SmoothStep(0, 1, Mathf.InverseLerp(Near, Away, height));

        private static float Face(Leg l)
        {
            Vector3 r = l.Ankle.TransformDirection(l.Right);
            return Mathf.Atan2(-r.z, r.x) * Mathf.Rad2Deg;
        }

        private static float Full(Leg l) => (l.Knee.position - l.Hip.position).magnitude + (l.Ankle.position - l.Knee.position).magnitude;

        // As long as the leg may get: not quite straight, unless the clip has it straighter.
        private static float Limit(Leg l) => Mathf.Max(Full(l) * Straight, Mathf.Min((l.Ankle.position - l.Hip.position).magnitude, Full(l) * 0.9995f));

        // If the leg is too short for a foot that bears, the heel comes up and the ball stays. Returns the ankle then.
        private static Vector3 Raise(Leg l, out Quaternion heel)
        {
            heel = Quaternion.identity;
            Vector3 hip = l.Hip.position, goal = l.Goal;
            float limit = Limit(l);
            if (l.Borne < 0.05f || (goal - hip).sqrMagnitude <= limit * limit) return goal;
            Vector3 foot = l.Turn * (l.Ankle.position - l.Toe.position), toe = goal - foot, axis = l.Turn * l.Ankle.TransformDirection(l.Right);
            float low = 0, high = Heel * l.Borne;
            for (int i = 0; i < 9; i++)
            {
                float mid = (low + high) * 0.5f;
                if ((toe + Quaternion.AngleAxis(mid, axis) * foot - hip).sqrMagnitude > limit * limit) low = mid; else high = mid;
            }
            heel = Quaternion.AngleAxis(high, axis);
            return toe + heel * foot;
        }

        // How much lower the hips have to be for the leg to reach.
        private static float Lack(Leg l, Vector3 ankle)
        {
            Vector3 to = ankle - l.Hip.position;
            float flat = new Vector2(to.x, to.z).magnitude, reach = Limit(l) + 1e-4f;
            return flat >= reach ? Sink : Mathf.Max(0, -to.y - Mathf.Sqrt(reach * reach - flat * flat));
        }

        // Bends hip and knee until the ankle is at the goal; the knee follows half of the foot's turn.
        private static void Reach(Leg l, Vector3 goal, Quaternion heel)
        {
            Quaternion foot = heel * l.Turn * l.Ankle.rotation, toe = l.Turn * l.Toe.rotation;
            Vector3 a = l.Hip.position, k = l.Knee.position, e = l.Ankle.position;
            float up = (k - a).magnitude, low = (e - k).magnitude, d = Mathf.Clamp((goal - a).magnitude, Mathf.Abs(up - low) + 0.001f, Limit(l));
            Vector3 dir = (goal - a).normalized, was = (e - a).normalized, bend = k - a - was * Vector3.Dot(k - a, was);
            if (bend.sqrMagnitude < 1e-8f) bend = l.Turn * Vector3.Cross(l.Ankle.TransformDirection(l.Right), Vector3.up);
            bend = Quaternion.AngleAxis(l.Yaw * 0.5f, Vector3.up) * Quaternion.FromToRotation(was, dir) * bend;
            bend = (bend - dir * Vector3.Dot(bend, dir)).normalized;
            float along = (up * up - low * low + d * d) / (2 * d);
            Vector3 knee = a + dir * along + bend * Mathf.Sqrt(Mathf.Max(0, up * up - along * along));
            l.Hip.rotation = Quaternion.FromToRotation(k - a, knee - a) * l.Hip.rotation;
            l.Knee.rotation = Quaternion.FromToRotation(l.Ankle.position - l.Knee.position, a + dir * d - l.Knee.position) * l.Knee.rotation;
            l.Ankle.rotation = foot;
            l.Toe.rotation = toe;
        }
    }
}
