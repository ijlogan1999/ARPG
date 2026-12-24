using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>A clip with what is known about it.</summary>
    [Serializable] public sealed class HeroClipSlot { public string id; public AnimationClip clip; }

    /// <summary>
    /// Plays the hero's clips without an Animator Controller. Standing, walking and running are one blend whose steps follow the real way
    /// over the ground; rolls, spells, blows and the restless idle lie on top and fade in and out.
    /// </summary>
    public sealed class HeroAnimator : IDisposable
    {
        private const int Idle = 0, Walk = 1, Run = 2;
        private const float Fade = 0.16f;

        private sealed class Shot { public HeroClip Info; public AnimationClipPlayable Play; public float Time, Weight, In, Out, Free, End; public bool Leaves, Soft; public int Port; }

        private readonly Dictionary<string, AnimationClip> _clips = new();
        private readonly HeroClips _info;
        private readonly AnimationClipPlayable[] _gaits = new AnimationClipPlayable[3];
        private readonly HeroClip[] _gaitInfo = new HeroClip[3];
        private readonly float[] _down = new float[3];
        private readonly List<Shot> _shots = new();
        private PlayableGraph _graph;
        private AnimationMixerPlayable _mix, _gait;
        private float _phase, _idle, _moving, _running;
        private Shot _now;

        /// <summary>Called with the name of an event (release, hit) when its time comes.</summary>
        public event Action<string> Happened;
        /// <summary>Clip lying on top of the walk, or null.</summary>
        public string Action => _now?.Info.id;
        /// <summary>Seconds since that clip began.</summary>
        public float ActionTime => _now?.Time ?? 0;
        /// <summary>True while that clip still holds her.</summary>
        public bool Busy => _now != null && !_now.Leaves && !_now.Soft;
        /// <summary>True while that clip runs on only as long as she does nothing else.</summary>
        public bool Ending => _now is { Leaves: false, Soft: true };
        /// <summary>Seconds she has been standing.</summary>
        public float Standing { get; private set; }
        /// <summary>0..1: how much each foot bears in the clips as they lie over each other now: left, right.</summary>
        public Vector2 Down { get; private set; } = Vector2.one;
        /// <summary>0..1 through the current step.</summary>
        public float Phase => _phase;

        /// <summary>Builds the graph for one body.</summary>
        public HeroAnimator(Animator body, IEnumerable<HeroClipSlot> clips, HeroClips info)
        {
            _info = info;
            foreach (HeroClipSlot c in clips) if (c.clip != null) _clips[c.id] = c.clip;
            body.runtimeAnimatorController = null;
            body.applyRootMotion = false;
            body.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            _graph = PlayableGraph.Create("Hero");
            _graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
            _mix = AnimationMixerPlayable.Create(_graph, 5);
            _gait = AnimationMixerPlayable.Create(_graph, 3);
            _graph.Connect(_gait, 0, _mix, 0);
            string[] names = { "idle", "walk", "run" };
            for (int i = 0; i < 3; i++)
            {
                _gaitInfo[i] = _info.Find(names[i]);
                if (_gaitInfo[i] == null || !_clips.TryGetValue(names[i], out AnimationClip c)) { _gaitInfo[i] = null; continue; }
                _gaits[i] = New(c);
                _down[i] = i == Idle ? 0 : _gaitInfo[i].LeftDown();
                _graph.Connect(_gaits[i], 0, _gait, i);
            }
            AnimationPlayableOutput.Create(_graph, "Body", body).SetSourcePlayable(_mix);
            _graph.Play();
            Tick(0, 0);
        }

        /// <summary>Speed of a gait in its clip, or the given one.</summary>
        public float SpeedOf(string gait, float otherwise) => _info.Find(gait) is { speed: > 0.05f } c ? c.speed : otherwise;

        /// <summary>True if the clip is there.</summary>
        public bool Has(string id) => _clips.ContainsKey(id) && _info.Find(id) != null;

        /// <summary>What is known about a clip.</summary>
        public HeroClip Info(string id) => _info.Find(id);

        /// <summary>Lays a clip over the walk. It fades in and out: from <paramref name="free"/> (0..1 of its length) on whatever else she does breaks it off, from <paramref name="end"/> on it goes by itself.</summary>
        public void Play(string id, float fadeIn, float fadeOut, float free, float end)
        {
            if (!Has(id)) return;
            if (_now != null) _now.Leaves = true;
            HeroClip info = _info.Find(id);
            int port = 1;
            while (port < 5 && _shots.Exists(s => s.Port == port)) port++;
            if (port == 5) { Drop(_shots[0]); port = _shots.Count == 0 ? 1 : FreePort(); }
            _now = new Shot { Info = info, Play = New(_clips[id]), In = fadeIn, Out = fadeOut, Free = info.seconds * free, End = info.seconds * end, Soft = free <= 0, Port = port };
            _graph.Connect(_now.Play, 0, _mix, port);
            _shots.Add(_now);
        }

        /// <summary>Lets go of the clip on top.</summary>
        public void Leave() { if (_now != null) _now.Leaves = true; }

        /// <summary>Travel of the clip on top between two moments, in metres right and forward.</summary>
        public Vector2 Way(float dt) => _now == null ? Vector2.zero : (_now.Info.Travel(_now.Time + dt) - _now.Info.Travel(_now.Time)) * Mathf.Clamp01(_now.Weight + 0.35f);

        /// <summary>Things the clips on top move themselves, with the weight of their clip.</summary>
        public IEnumerable<(HeroProp prop, float frame, float weight)> Props()
        {
            foreach (Shot s in _shots)
                if (s.Info.props != null)
                    foreach (HeroProp p in s.Info.props) yield return (p, s.Time * s.Info.fps, Smooth(s.Weight));
        }

        /// <summary>0..1: how firmly the clip on top holds the chain, between its events "grip" and "let".</summary>
        public float Held()
        {
            float h = 0;
            foreach (Shot s in _shots)
            {
                float a = s.Info.Event("grip"), b = s.Info.Event("let");
                if (a >= 0 && b > a) h = Mathf.Max(h, Mathf.Clamp01((s.Time - a) / 0.07f) * Mathf.Clamp01((b - s.Time) / 0.07f) * s.Weight);
            }
            return h;
        }

        /// <summary>Moves everything on by dt at a real speed over the ground.</summary>
        public void Tick(float speed, float dt)
        {
            if (!_graph.IsValid()) return;
            Vector2 walks = Gaits(speed, dt), down = Vector2.zero;
            float left = 1;
            for (int i = _shots.Count - 1; i >= 0; i--)
            {
                Shot s = _shots[i];
                float before = s.Time;
                s.Time += dt;
                if (s.Info.events != null)
                    foreach (HeroEvent e in s.Info.events)
                        if (before < e.time && s.Time >= e.time && !s.Leaves) Happened?.Invoke(e.name);
                if (s.Time >= s.Free) s.Soft = true;
                if (s.Time >= s.End) s.Leaves = true;
                s.Weight = Mathf.MoveTowards(s.Weight, s.Leaves ? 0 : 1, dt / Mathf.Max(0.01f, s.Leaves ? s.Out : s.In));
                if (s.Leaves && s.Weight <= 0) { Drop(s); continue; }
                s.Play.SetTime(Mathf.Min(s.Time, s.Info.seconds - 0.001f));
                float w = Smooth(s.Weight) * left;
                left -= w;
                down += s.Info.Down(s.Time) * w;
                _mix.SetInputWeight(s.Port, w);
            }
            if (_now is { Leaves: true } && !_shots.Contains(_now)) _now = null;
            _mix.SetInputWeight(0, left);
            Down = down + walks * left;
            _graph.Evaluate(0);
        }

        /// <summary>Holds one clip at one moment, for pictures.</summary>
        public void Pose(string id, float time)
        {
            while (_shots.Count > 0) Drop(_shots[0]);
            _now = null;
            int gait = Array.IndexOf(new[] { "idle", "walk", "run" }, id);
            if (gait >= 0 && _gaitInfo[gait] != null)
            {
                for (int i = 0; i < 3; i++) if (_gaits[i].IsValid()) _gait.SetInputWeight(i, i == gait ? 1 : 0);
                _gaits[gait].SetTime(Mathf.Repeat(time, _gaitInfo[gait].seconds));
                _mix.SetInputWeight(0, 1);
            }
            else if (Has(id))
            {
                Shot s = new() { Info = _info.Find(id), Play = New(_clips[id]), Weight = 1, Time = time, Port = 1, Free = 1e9f, End = 1e9f, In = 1, Out = 1 };
                _graph.Connect(s.Play, 0, _mix, 1);
                _shots.Add(s);
                s.Play.SetTime(Mathf.Min(time, s.Info.seconds - 0.001f));
                _mix.SetInputWeight(0, 0);
                _mix.SetInputWeight(1, 1);
            }
            _graph.Evaluate(0);
        }

        // Returns how much each foot bears in this blend.
        private Vector2 Gaits(float speed, float dt)
        {
            Vector2 down = Vector2.zero;
            float walk = Mathf.Max(0.1f, SpeedOf("walk", 1.4f)), run = Mathf.Max(walk + 0.1f, SpeedOf("run", 4.2f));
            Standing = speed < 0.05f && _shots.Count == 0 ? Standing + dt : 0;
            _moving = Mathf.MoveTowards(_moving, Mathf.Clamp01(speed / (walk * 0.55f)), dt / Fade);
            _running = Mathf.MoveTowards(_running, Mathf.Clamp01((speed - walk * 1.15f) / (run * 0.85f - walk * 1.15f)), dt / 0.22f);
            float m = Smooth(_moving), r = Smooth(_running);
            float[] w = { 1 - m, m * (1 - r), m * r };
            if (_gaitInfo[Run] == null) { w[Walk] += w[Run]; w[Run] = 0; }
            float stride = 0, sum = 0;
            for (int i = Walk; i <= Run; i++)
                if (_gaitInfo[i] != null && w[i] > 0) { stride += w[i] * _gaitInfo[i].speed * _gaitInfo[i].seconds; sum += w[i]; }
            if (sum > 0 && stride > 0) _phase = Mathf.Repeat(_phase + speed * dt * sum / stride, 1);
            if (m <= 0) _phase = 0.72f; // she sets off with the left foot: it swings already, the right one stands under her
            _idle += dt;
            for (int i = 0; i < 3; i++)
            {
                if (!_gaits[i].IsValid()) continue;
                _gait.SetInputWeight(i, w[i]);
                float length = _gaitInfo[i].seconds;
                float time = i == Idle ? Mathf.Repeat(_idle, length) : Mathf.Repeat(_phase + _down[i], 1) * length;
                _gaits[i].SetTime(time);
                down += _gaitInfo[i].Down(time) * w[i];
            }
            return down;
        }

        private int FreePort() { int p = 1; while (_shots.Exists(s => s.Port == p)) p++; return p; }

        private void Drop(Shot s)
        {
            _mix.SetInputWeight(s.Port, 0);
            _graph.Disconnect(_mix, s.Port);
            s.Play.Destroy();
            _shots.Remove(s);
            if (_now == s) _now = null;
        }

        private AnimationClipPlayable New(AnimationClip clip)
        {
            AnimationClipPlayable p = AnimationClipPlayable.Create(_graph, clip);
            p.SetApplyFootIK(false);
            p.SetApplyPlayableIK(false);
            p.SetSpeed(0);
            return p;
        }

        private static float Smooth(float t) => t * t * (3 - 2 * t);

        /// <summary>Frees the graph.</summary>
        public void Dispose() { if (_graph.IsValid()) _graph.Destroy(); }
    }
}
