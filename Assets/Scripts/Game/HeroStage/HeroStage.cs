using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>
    /// The hero on her test stage. Puts input, movement, clips, gear, hanging things, face and camera in their order each frame.
    /// Knows nothing of the game's rules, stats or saves.
    /// </summary>
    [DefaultExecutionOrder(200)]
    public sealed class HeroStage : MonoBehaviour
    {
        [SerializeField] private TextAsset hero, clipInfo;
        [SerializeField] private HeroClipSlot[] clips;
        [SerializeField] private Animator body;
        [SerializeField] private HeroCamera eye;
        [SerializeField] private Vector3 wind = new(1.9f, 0, 0.95f);
        [SerializeField, Tooltip("Seconds she stands before she grows restless")] private Vector2 restless = new(7, 13);

        private readonly Dictionary<string, Transform> _bones = new();
        private HeroMover _mover;
        private HeroSprings _springs;
        private HeroRopes _ropes;
        private HeroTwist _twist;
        private HeroArms _arms;
        private float _lead = 1; // 0 while a clip leads the hand and what hangs at the hip itself
        private HeroShapes _shapes;
        private readonly HashSet<string> _hung = new(); // zones of what hangs at her hip now
        private HeroFeet _feet;
        private HeroFace _face;
        private HeroIntent _late;
        private float _lateFor, _facing, _nextRestless;
        private Vector3 _interest;
        private bool _ready, _posed;

        /// <summary>The clips of the body.</summary>
        public HeroAnimator Clips { get; private set; }
        /// <summary>What she wears.</summary>
        public HeroGear Gear { get; private set; }
        /// <summary>Her camera.</summary>
        public HeroCamera Eye => eye;
        /// <summary>Head, eyes and lids.</summary>
        public HeroFace Face => _face;
        /// <summary>Movement.</summary>
        public HeroMover Mover => _mover;
        /// <summary>What keeps the feet on their spot.</summary>
        public HeroFeet Feet => _feet;
        /// <summary>The key list is shown.</summary>
        public bool ShowKeys { get; set; } = true;
        /// <summary>The mouse belongs to the stage.</summary>
        public bool Grabbed { get; private set; }
        /// <summary>How strong the spell in her arm is now, 0 to 1: it gathers until it leaves her and dies away slowly.</summary>
        public float Spell { get; private set; }
        /// <summary>When true nothing runs by itself; a tool calls <see cref="Tick"/> or <see cref="Pose"/>.</summary>
        public bool Manual { get; set; }
        /// <summary>Things that happened in clips, newest last.</summary>
        public List<string> Log { get; } = new();

        /// <summary>Set by the scene builder.</summary>
        public void Wire(TextAsset heroJson, TextAsset clipsJson, HeroClipSlot[] slots, Animator animator, HeroCamera cam)
        {
            hero = heroJson; clipInfo = clipsJson; clips = slots; body = animator; eye = cam;
        }

        /// <summary>A bone by name, or null.</summary>
        public Transform Bone(string id) => _bones.TryGetValue(id, out Transform t) ? t : null;

        private void Start() => Begin();

        /// <summary>Builds everything from the bind pose. Safe to call twice.</summary>
        public void Begin()
        {
            if (_ready) return;
            _ready = true;
            foreach (Transform t in body.GetComponentsInChildren<Transform>(true)) _bones.TryAdd(t.name, t);
            HeroFile file = HeroFile.Read(hero.text);
            SkinnedMeshRenderer[] meshes = body.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            Gear = new HeroGear(file, meshes);
            Light[] glows = body.GetComponentsInChildren<Light>(true); // each is named after the zone it belongs to
            Gear.Changed += () => { foreach (Light l in glows) l.enabled = Gear.Shows(l.name); };
            Gear.Changed += () =>
            {
                _hung.Clear();
                foreach (HeroBox b in file.boxes ?? Array.Empty<HeroBox>())
                    if (Gear.Visible.Any(z => z.StartsWith(b.zone))) _hung.Add(b.zone);
                foreach (HeroSpring s in file.springs) // a short jacket swings quicker than the long coat
                    if (!string.IsNullOrEmpty(s.shortZone) && Gear.Visible.Any(z => z.StartsWith(s.shortZone))) _hung.Add(s.shortZone);
            };
            Gear.Dress();
            _springs = new HeroSprings(file, Bone, body.transform) { Wind = wind, Worn = _hung.Contains };
            _ropes = new HeroRopes(file, Bone, body.transform);
            _twist = new HeroTwist(Bone, body.transform);
            _arms = new HeroArms(file, Bone, body.transform) { Worn = _hung.Contains };
            _springs.Pressed = zone => _lead * _arms.On(zone);
            _shapes = new HeroShapes(file, Bone, body.transform, meshes);
            _feet = new HeroFeet(Bone, body.transform);
            _face = new HeroFace(transform, Bone, meshes.Where(m => m.sharedMesh.GetBlendShapeIndex("Blink_L") >= 0).ToArray(), file.eyes);
            Clips = new HeroAnimator(body, clips, HeroClips.Read(clipInfo.text));
            Clips.Happened += e => { Log.Add(Clips.Action + ":" + e); };
            _mover = GetComponent<HeroMover>();
            _mover.Begin(Clips.SpeedOf("walk", 1.4f), Clips.SpeedOf("run", 4.2f));
            _facing = transform.eulerAngles.y;
            _nextRestless = restless.x;
            if (eye != null) eye.Begin(transform.position);
        }

        private void LateUpdate()
        {
            if (Manual) return;
            HeroIntent w = HeroInput.Read();
            if (w.Free) Grab(false);
            else if (w.Grab && !Grabbed) Grab(true);
            Tick(w, Time.deltaTime);
        }

        private void Grab(bool on)
        {
            Grabbed = on;
            Cursor.lockState = on && eye != null && eye.Close ? CursorLockMode.Locked : on ? CursorLockMode.Confined : CursorLockMode.None;
            Cursor.visible = !on || eye == null || !eye.Close;
        }

        /// <summary>One frame.</summary>
        public void Tick(HeroIntent w, float dt)
        {
            _posed = false;
            Dress(w);
            if (w.Keys) ShowKeys = !ShowKeys;
            if (w.CloseUp && eye != null) { eye.Toggle(transform.eulerAngles.y); Grab(Grabbed); }
            Remember(ref w, dt);
            Vector3 ahead = eye != null ? eye.Forward : Vector3.forward, right = new(ahead.z, 0, -ahead.x);
            Vector3 wish = Vector3.ClampMagnitude(right * w.Move.x + ahead * w.Move.y, 1);
            if (!Clips.Busy) Begin(w, wish);
            if (Clips.Ending && wish.sqrMagnitude > 0.01f) Clips.Leave();
            bool held = Clips.Busy || (Clips.Ending && Clips.Action != "idle_restless");
            if (held)
            {
                Vector2 way = Clips.Way(dt);
                bool roll = Clips.Action == "roll";
                _mover.Follow(way, _facing, dt, roll && wish.sqrMagnitude > 0.1f ? (w.Run ? _mover.Run : _mover.Walk) * 0.8f : 0, !roll);
            }
            else
            {
                _mover.Step(wish, w.Run, dt);
            }
            Restless(dt);
            Clips.Tick(_mover.Speed, dt);
            Spell = Mathf.Max(Spell * Mathf.Exp(-dt / 0.4f), Clips.Action == "cast" ? Gathered(Clips.ActionTime) : 0);
            if (eye != null) { eye.Eyes = _face.Middle - transform.position; eye.Tick(transform.position, w, Grabbed || Manual, dt); }
            After(Interest(w), dt, wish.sqrMagnitude < 0.01f && !held && _mover.Speed < _mover.Walk * 1.02f);
        }

        private void Begin(in HeroIntent w, Vector3 wish)
        {
            if (w.Roll && Clips.Has("roll"))
            {
                _facing = wish.sqrMagnitude > 0.01f ? Yaw(wish) : transform.eulerAngles.y;
                Clips.Play("roll", 0.1f, 0.2f, 0.75f, 0.93f);
            }
            else if (w.Cast && Clips.Has("cast")) { _facing = Toward(w); Clips.Play("cast", Into(0.1f), 0.25f, 0.69f, 0.88f); }
            else if (w.Strike && Clips.Has("strike")) { _facing = Toward(w); Clips.Play("strike", Into(0.08f), 0.3f, 0.58f, 0.88f); }
        }

        // Out of a run the legs still make the steps in which she brakes.
        private float Into(float fade) => Mathf.Lerp(fade, 0.32f, _mover.Speed / _mover.Run);

        // A press shortly before the end of a clip still counts.
        private void Remember(ref HeroIntent w, float dt)
        {
            if (w.Roll || w.Cast || w.Strike) { _late = w; _lateFor = 0.3f; }
            else if (_lateFor > 0 && !Clips.Busy) { w.Roll = _late.Roll; w.Cast = _late.Cast; w.Strike = _late.Strike; w.Pointer = _late.Pointer; }
            _lateFor = Clips.Busy ? _lateFor - dt : 0;
        }

        private void Dress(in HeroIntent w)
        {
            if (w.Gear == 0) return;
            if (w.Gear < 0) Gear.Strip();
            else if (w.Gear == 9) Gear.Dress();
            else Gear.Next(w.Gear - 1);
        }

        private void Restless(float dt)
        {
            if (Clips.Standing < _nextRestless || !Clips.Has("idle_restless")) return;
            Clips.Play("idle_restless", 0.45f, 0.45f, 0, 0.96f);
            _nextRestless = Mathf.Lerp(restless.x, restless.y, UnityEngine.Random.value);
        }

        private float Toward(in HeroIntent w)
        {
            // close to her the mouse turns the camera, so she casts and strikes the way she stands
            if (eye == null || eye.Close || !eye.Ground(w.Pointer, transform.position.y, out Vector3 at)) return transform.eulerAngles.y;
            Vector3 way = at - transform.position;
            return way.sqrMagnitude > 0.04f ? Yaw(way) : transform.eulerAngles.y;
        }

        // The spell leaves her at 0.95 s (clips.json, "release").
        private static float Gathered(float t) => t < 0.95f ? Mathf.Pow(Mathf.InverseLerp(0.2f, 0.95f, t), 2.2f) : Mathf.Exp(-(t - 0.95f) / 0.3f);

        private static float Yaw(Vector3 v) => Mathf.Atan2(v.x, v.z) * Mathf.Rad2Deg;

        // The cursor in the game view, the camera in the close one.
        private Vector4 Interest(in HeroIntent w)
        {
            Vector3 goal = transform.position + transform.forward * 4 + Vector3.up * 1.6f;
            float care = 0;
            if (eye != null && eye.Close) { goal = eye.transform.position; care = 0.75f; }
            else if (eye != null && eye.Ground(w.Pointer, transform.position.y, out Vector3 at) && (at - transform.position).sqrMagnitude > 1) { goal = at + Vector3.up * 1.2f; care = 1; }
            if (Clips.Busy) care = 0;
            care *= Mathf.Lerp(1, 0.45f, _mover.Speed / _mover.Run);
            _interest = _interest == default ? goal : Vector3.Lerp(_interest, goal, 0.25f);
            return new Vector4(_interest.x, _interest.y, _interest.z, care);
        }

        private void After(Vector4 interest, float dt, bool stands)
        {
            _feet.Tick(dt, transform.position.y, Clips.Down, stands);
            _face.Lead(_mover.Ahead, dt);
            _arms.Look(dt);
            _twist.Tick();
            _face.Tick(interest, interest.w, dt);
            Hang(dt);
        }

        private void Hang(float dt)
        {
            _lead = 1;
            foreach ((HeroProp _, float _, float weight) in Clips.Props()) _lead = Mathf.Min(_lead, 1 - Mathf.Clamp01(weight));
            _springs.Floor = transform.position.y;
            _springs.Tick(dt);
            Carry();
            _arms.Tick(_lead);
            _twist.Tick();
            _shapes.Tick();
            _ropes.Grip = Clips.Held();
            _ropes.Tick();
        }

        // What a clip swings itself (the folio in the strike) leaves its place at the belt for as long.
        private void Carry()
        {
            foreach ((HeroProp prop, float frame, float weight) in Clips.Props())
            {
                Transform b = Bone(prop.bone);
                if (b == null) continue;
                prop.At(frame, out Vector3 place, out Quaternion turn);
                Vector3 to = transform.TransformPoint(place);
                b.SetPositionAndRotation(Vector3.Lerp(b.position, to, weight), Quaternion.Slerp(b.rotation, transform.rotation * turn, weight));
            }
        }

        /// <summary>Holds one moment of a clip and lets everything that hangs come to rest. For pictures.</summary>
        public void Pose(string clip, float time, Vector3 lookAt, float care)
        {
            Clips.Pose(clip, time);
            Spell = clip == "cast" ? Gathered(time) : 0;
            if (!_posed) _springs.Reset();
            _posed = true;
            _feet.Reset();
            _feet.Tick(0, transform.position.y, Vector2.one, false); // each foot has its own depth in a puddle
            _arms.Look(1);
            _twist.Tick();
            _face.Tick(lookAt, care, 1f / 30);
            Hang(1f / 30);
        }

        /// <summary>Moves her without a way there.</summary>
        public void Place(Vector3 at, float yaw)
        {
            _mover.Place(at, yaw);
            _facing = yaw;
            _feet.Reset();
            _springs.Reset();
            if (eye != null) eye.Begin(at);
        }

        private void OnDestroy() => Clips?.Dispose();

        private void OnDrawGizmosSelected() => _springs?.Draw();
    }
}
