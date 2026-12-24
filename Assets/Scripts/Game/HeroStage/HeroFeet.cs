using System;
using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>
    /// Keeps a foot where it was set down. Clips laid over each other (starting, stopping, turning, walk into run) would drag the feet;
    /// here a foot that bears weight stays on its spot on the ground, and the leg makes up for the difference until it is lifted again.
    /// A foot that is held back too far takes a quick step instead of dragging. Once she stands, a foot still in the air goes straight to its place,
    /// and feet that are left too far out are gathered with a small step each. Soles never go into the ground.
    /// </summary>
    public sealed class HeroFeet
    {
        private const float Near = 0.012f, Away = 0.045f, Longest = 0.20f, Settle = 0.075f, Sink = 0.045f;
        private const float Untidy = 0.035f, StepTime = 0.30f, StepHeight = 0.035f, Pause = 0.12f, HurryTime = 0.17f, HurryHeight = 0.06f, LandTime = 0.26f, LandHeight = 0.02f;

        private sealed class Leg
        {
            public Transform Hip, Knee, Ankle, Toe;
            public Vector3 Heel, Ball, Tip; // under the sole, in the space of ankle and toe
            public Vector3 HeelWas, BallWas, Off, At, From; // At: the ankle at the end of the last frame, From: the same when a step began
            public float Lift, Borne, Step = -1, Time, High;
        }

        private readonly Leg[] _legs = new Leg[2];
        private readonly Transform _hips;
        private float _sunk, _still;
        private bool _known, _stood;

        /// <summary>How far each foot is held back from its place in the clip, in metres: left, right.</summary>
        public Vector2 Held => new(_legs[0]?.Off.magnitude ?? 0, _legs[1]?.Off.magnitude ?? 0);
        /// <summary>0..1: how much each foot bears: left, right.</summary>
        public Vector2 Borne => new(_legs[0]?.Borne ?? 0, _legs[1]?.Borne ?? 0);

        /// <summary>Measures the soles in the bind pose, in which she stands on the ground.</summary>
        public HeroFeet(Func<string, Transform> find, Transform body)
        {
            _hips = find("Hips");
            for (int i = 0; i < 2; i++)
            {
                string s = i == 0 ? "Left" : "Right";
                Leg l = new() { Hip = find(s + "UpperLeg"), Knee = find(s + "LowerLeg"), Ankle = find(s + "Foot"), Toe = find(s + "Toes") };
                if (l.Hip == null || l.Knee == null || l.Ankle == null || l.Toe == null || _hips == null) return;
                float ground = body.position.y;
                Vector3 a = l.Ankle.position, t = l.Toe.position, ahead = t - a;
                ahead.y = 0;
                ahead = ahead.normalized;
                l.Heel = l.Ankle.InverseTransformPoint(new Vector3(a.x, ground, a.z) - ahead * 0.045f);
                l.Ball = l.Toe.InverseTransformPoint(new Vector3(t.x, ground, t.z));
                l.Tip = l.Toe.InverseTransformPoint(new Vector3(t.x, ground, t.z) + ahead * 0.065f);
                _legs[i] = l;
            }
        }

        /// <summary>Forgets where the feet stood, after she was put somewhere else.</summary>
        public void Reset()
        {
            _known = _stood = false;
            _sunk = _still = 0;
            foreach (Leg l in _legs) if (l != null) { l.Off = Vector3.zero; l.Lift = l.Borne = 0; l.Step = -1; }
        }

        /// <summary>After the clips, before twist bones and everything that hangs. <paramref name="still"/>: she stands and nothing else moves her.</summary>
        public void Tick(float dt, float ground, bool still)
        {
            if (_legs[1] == null) return;
            _still = still ? _still + dt : 0;
            bool free = _legs[0].Step < 0 && _legs[1].Step < 0;
            Leg far = _legs[0].Off.sqrMagnitude > _legs[1].Off.sqrMagnitude ? _legs[0] : _legs[1];
            if (_known && still && !_stood) { foreach (Leg l in _legs) if (l.Step < 0 && l.Borne < 0.5f) Begin(l, LandTime, LandHeight); }
            else if (_known && still && free && _still > Pause && far.Off.sqrMagnitude > Untidy * Untidy) Begin(far, StepTime, StepHeight);
            else if (_known && !still && free && far.Borne > 0.5f && far.Off.sqrMagnitude > Longest * Longest) Begin(far, HurryTime, HurryHeight);
            _stood = still;
            float need = 0;
            foreach (Leg l in _legs)
            {
                Vector3 heel = l.Ankle.TransformPoint(l.Heel), ball = l.Toe.TransformPoint(l.Ball), tip = l.Toe.TransformPoint(l.Tip);
                float h = heel.y - ground, b = Mathf.Min(ball.y, tip.y) - ground;
                Vector3 dh = heel - l.HeelWas, db = ball - l.BallWas;
                l.HeelWas = heel;
                l.BallWas = ball;
                if (!_known || dt <= 0 || db.sqrMagnitude > 0.25f) { l.Off = Vector3.zero; l.Borne = 0; l.Step = -1; continue; }
                l.Lift = Mathf.Max(0, -Mathf.Min(h, b));
                if (l.Step >= 0)
                {
                    l.Step += dt / l.Time;
                    l.Borne = 0;
                    if (l.Step < 1)
                    {
                        Vector3 back = l.From - l.Ankle.position;
                        back.y = 0;
                        l.Off = back * (1 - Mathf.SmoothStep(0, 1, l.Step));
                        l.Lift += l.High * Mathf.Sin(Mathf.PI * l.Step);
                        continue;
                    }
                    l.Step = -1;
                    l.Off = Vector3.zero;
                }
                // the point of the sole that is lower bears: first the heel, then the ball
                float wh = Bears(h), wb = Bears(b), c = Mathf.Max(wh, wb), share = wh + wb > 1e-4f ? wb / (wh + wb) : 0;
                Vector3 moved = Vector3.Lerp(dh, db, share);
                moved.y = 0;
                l.Borne = c;
                l.Off -= moved * l.Borne;
                l.Off *= Mathf.Exp(-(1 - l.Borne) * dt / Settle);
                float most = Longest * 1.6f; // only while the other foot is still in its step
                if (l.Off.sqrMagnitude > most * most) l.Off *= Mathf.Lerp(1, most / l.Off.magnitude, Mathf.Clamp01(dt / 0.05f));
                need = Mathf.Max(need, Lack(l));
            }
            _known = true;
            _sunk = Mathf.MoveTowards(_sunk, Mathf.Min(need, Sink), 0.45f * dt);
            if (_sunk > 1e-5f) _hips.position += Vector3.down * _sunk;
            foreach (Leg l in _legs)
            {
                Vector3 way = l.Off + Vector3.up * (l.Lift + (_sunk > 1e-5f ? _sunk : 0));
                if (way.sqrMagnitude > 1e-9f) Reach(l, l.Ankle.position + way);
                l.At = l.Ankle.position;
            }
        }

        private static void Begin(Leg l, float time, float high) { l.Step = 0; l.Time = time; l.High = high; l.From = l.At; }

        private static float Bears(float height) => 1 - Mathf.SmoothStep(0, 1, Mathf.InverseLerp(Near, Away, height));

        // How much lower the hips have to be so that the leg reaches its spot without locking the knee.
        private static float Lack(Leg l)
        {
            float full = (l.Knee.position - l.Hip.position).magnitude + (l.Ankle.position - l.Knee.position).magnitude;
            Vector3 to = l.Ankle.position + l.Off - l.Hip.position;
            float flat = new Vector2(to.x, to.z).magnitude, reach = full * 0.997f;
            return flat >= reach ? Sink : Mathf.Max(0, -to.y - Mathf.Sqrt(reach * reach - flat * flat));
        }

        // Bends hip and knee in the plane they lie in now until the ankle is at the goal; the foot keeps its direction.
        private static void Reach(Leg l, Vector3 goal)
        {
            Quaternion foot = l.Ankle.rotation;
            Vector3 a = l.Hip.position, k = l.Knee.position, e = l.Ankle.position;
            float up = (k - a).magnitude, low = (e - k).magnitude, d = Mathf.Clamp((goal - a).magnitude, Mathf.Abs(up - low) + 0.001f, (up + low) * 0.9995f);
            Vector3 dir = (goal - a).normalized, was = (e - a).normalized, bend = k - a - was * Vector3.Dot(k - a, was);
            if (bend.sqrMagnitude < 1e-8f) bend = l.Hip.forward;
            bend = Quaternion.FromToRotation(was, dir) * bend;
            bend = (bend - dir * Vector3.Dot(bend, dir)).normalized;
            float along = (up * up - low * low + d * d) / (2 * d);
            Vector3 knee = a + dir * along + bend * Mathf.Sqrt(Mathf.Max(0, up * up - along * along));
            l.Hip.rotation = Quaternion.FromToRotation(k - a, knee - a) * l.Hip.rotation;
            l.Knee.rotation = Quaternion.FromToRotation(l.Ankle.position - l.Knee.position, a + dir * d - l.Knee.position) * l.Knee.rotation;
            l.Ankle.rotation = foot;
        }
    }
}
