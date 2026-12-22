using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace DrownedStar.Game.Animation
{
    /// <summary>What a body should be doing right now. The rules own the time: the clip only follows <see cref="Progress"/>.</summary>
    public struct ActionPose
    {
        /// <summary>Clip name, or null for none.</summary>
        public string Clip;
        /// <summary>Changes when the action starts again.</summary>
        public int Key;
        /// <summary>0..1 through the clip; the strike is at 0.5. Ignored by looping clips.</summary>
        public float Progress;
        /// <summary>The legs may walk while the upper body finishes the action.</summary>
        public bool FeetFree;
    }

    /// <summary>
    /// Plays the clips of one body without an Animator Controller: a movement blend whose feet match the ground speed,
    /// an action on top whose time is set by the game rules, and a flinch. Works for humanoid and own-rig models.
    /// </summary>
    public sealed class ActorAnimator : IDisposable
    {
        private const int Idle = 0, Walk = 1, Run = 2, Back = 3, Left = 4, Right = 5, Gaits = 6;
        private const float BlendIn = 0.07f, BlendOut = 0.16f, FlinchSeconds = 0.35f, MaxFlinch = 0.75f, CatchUp = 4, GaitBlend = 0.16f;
        private static readonly string[] GaitNames = { "idle", "walk", "run", "run_back", "strafe_l", "strafe_r" };

        // One clip on the full-body layer and again on the upper-body layer, so the legs can be released smoothly.
        private struct Slot
        {
            public AnimationClipPlayable Full, Upper;
            public ClipLibrary.Entry Entry;
            public float Time;
        }

        private readonly ClipLibrary _library;
        private readonly string[] _sets;
        private readonly bool _human;
        private readonly float _stride;
        private PlayableGraph _graph;
        private AnimationLayerMixerPlayable _layers;
        private AnimationMixerPlayable _gait, _full, _upper;
        private AnimationClipPlayable _flinch;
        private readonly AnimationClipPlayable[] _gaits = new AnimationClipPlayable[Gaits];
        private readonly ClipLibrary.Entry[] _gaitEntries = new ClipLibrary.Entry[Gaits];
        private readonly float[] _weights = new float[Gaits];
        private readonly Slot[] _slots = new Slot[2];
        private AvatarMask _mask;
        private int _now;
        private int _key;
        private string _clip;
        private float _phase, _idleTime, _layer, _swap = 1, _feet, _flinchLeft;
        private float _moving, _running;
        private Vector2 _move, _direction = Vector2.up;

        /// <summary>Creates the graph. <paramref name="sets"/> are searched in order for each clip.</summary>
        public ActorAnimator(Animator animator, ClipLibrary library, params string[] sets)
        {
            _library = library;
            _sets = sets;
            _human = animator.isHuman;
            _stride = _human ? animator.humanScale / Mathf.Max(0.01f, library.BaseHumanScale) : 1;
            animator.runtimeAnimatorController = null;
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.CullUpdateTransforms;
            _graph = PlayableGraph.Create(animator.name);
            _graph.SetTimeUpdateMode(DirectorUpdateMode.GameTime);
            _layers = AnimationLayerMixerPlayable.Create(_graph, 4);
            _gait = AnimationMixerPlayable.Create(_graph, Gaits);
            _full = AnimationMixerPlayable.Create(_graph, 2);
            _upper = AnimationMixerPlayable.Create(_graph, 2);
            _graph.Connect(_gait, 0, _layers, 0);
            _graph.Connect(_full, 0, _layers, 1);
            _graph.Connect(_upper, 0, _layers, 2);
            _layers.SetInputWeight(0, 1);
            if (_human)
            {
                _mask = new AvatarMask();
                for (AvatarMaskBodyPart p = 0; p < AvatarMaskBodyPart.LastBodyPart; p++)
                    _mask.SetHumanoidBodyPartActive(p, p == AvatarMaskBodyPart.Body || p == AvatarMaskBodyPart.Head || p == AvatarMaskBodyPart.LeftArm
                        || p == AvatarMaskBodyPart.RightArm || p == AvatarMaskBodyPart.LeftFingers || p == AvatarMaskBodyPart.RightFingers);
                _layers.SetLayerMaskFromAvatarMask(2, _mask);
                _layers.SetLayerMaskFromAvatarMask(3, _mask);
                if (library.TryFind(sets, "hit_light", out ClipLibrary.Entry hit))
                {
                    _flinch = NewClip(hit.clip);
                    _graph.Connect(_flinch, 0, _layers, 3);
                }
            }
            for (int i = 0; i < Gaits; i++)
            {
                if (!library.TryFind(sets, GaitNames[i], out _gaitEntries[i])) continue;
                _gaits[i] = NewClip(_gaitEntries[i].clip);
                _graph.Connect(_gaits[i], 0, _gait, i);
            }
            if (_gaitEntries[Idle].clip == null) Debug.LogError("[Game] " + animator.name + " has no idle clip in " + string.Join(",", sets));
            AnimationPlayableOutput.Create(_graph, "Body", animator).SetSourcePlayable(_layers);
            _phase = UnityEngine.Random.value;
            _idleTime = UnityEngine.Random.value * 3;
            _graph.Play();
            Tick(Vector3.zero, default, 0, false);
        }

        /// <summary>Name of the clip being played as an action, or null.</summary>
        public string ActionClip => _layer > 0 ? _clip : null;
        /// <summary>0..1: how much the action shows.</summary>
        public float ActionWeight => _layer;

        /// <summary>A short flinch of the upper body.</summary>
        public void Flinch()
        {
            if (_flinchLeft <= FlinchSeconds * 0.5f) _flinchLeft = FlinchSeconds;
        }

        /// <summary>Advances everything. <paramref name="velocity"/> is relative to the body (z = forward). Frozen bodies hold their pose.</summary>
        public void Tick(Vector3 velocity, in ActionPose action, float dt, bool frozen)
        {
            if (!_graph.IsValid()) return;
            if (frozen) dt = 0;
            TickGait(new Vector2(velocity.x, velocity.z), dt);
            TickAction(action, new Vector2(velocity.x, velocity.z).magnitude, dt);
            if (!_flinch.IsValid()) return;
            _flinchLeft = Mathf.Max(0, _flinchLeft - dt);
            float t = 1 - _flinchLeft / FlinchSeconds;
            Seek(_flinch, t);
            _layers.SetInputWeight(3, _flinchLeft > 0 ? MaxFlinch * Mathf.Clamp01(Mathf.Min(t * 6, (1 - t) * 3)) : 0);
        }

        private void TickGait(Vector2 wanted, float dt)
        {
            _move = Vector2.MoveTowards(_move, wanted, 40 * dt);
            float speed = _move.magnitude, walk = SpeedOf(Walk), run = SpeedOf(Run);
            Array.Clear(_weights, 0, Gaits);
            // The body reaches full speed in a tenth of a second; arms that followed at once would snap from pose to pose.
            float moving = _moving = Mathf.MoveTowards(_moving, Mathf.Clamp01(speed / Mathf.Max(0.1f, walk * 0.6f)), dt / GaitBlend);
            float running = _running = Mathf.MoveTowards(_running, run > walk ? Mathf.Clamp01((speed - walk) / (run - walk)) : 0, dt / GaitBlend);
            moving = moving * moving * (3 - 2 * moving);
            _weights[Idle] = 1 - moving;
            if (speed > 0.3f) _direction = Vector2.MoveTowards(_direction, _move / speed, dt * 2 / GaitBlend);
            Vector2 direction = _direction.sqrMagnitude > 1e-4f ? _direction.normalized : Vector2.up;
            float side = Mathf.Abs(direction.x), back = Mathf.Max(0, -direction.y), ahead = Mathf.Max(0, direction.y), sum = side + back + ahead;
            bool turns = _gaits[Back].IsValid() && _gaits[Left].IsValid() && _gaits[Right].IsValid();
            float straight = turns ? ahead / sum : 1;
            _weights[Walk] = moving * straight * (1 - running);
            _weights[Run] = moving * straight * running;
            if (turns)
            {
                _weights[Back] = moving * back / sum;
                _weights[direction.x < 0 ? Left : Right] = moving * side / sum;
            }
            float stride = 0, weight = 0;
            for (int i = Walk; i < Gaits; i++)
            {
                if (_weights[i] <= 0 || !_gaits[i].IsValid()) continue;
                stride += _weights[i] * SpeedOf(i) * _gaitEntries[i].clip.length;
                weight += _weights[i];
            }
            if (weight > 0 && stride > 0) _phase = Mathf.Repeat(_phase + speed * dt / (stride / weight), 1);
            _idleTime += dt;
            for (int i = 0; i < Gaits; i++)
            {
                if (!_gaits[i].IsValid()) continue;
                _gait.SetInputWeight(i, _weights[i]);
                float length = _gaitEntries[i].clip.length;
                Seek(_gaits[i], i == Idle ? Mathf.Repeat(_idleTime, length) / length : _phase);
            }
        }

        private float SpeedOf(int gait) => _gaitEntries[gait].speed * _stride;

        private void TickAction(in ActionPose action, float speed, float dt)
        {
            bool has = action.Clip != null;
            if (has && (action.Key != _key || action.Clip != _clip) && _library.TryFind(_sets, action.Clip, out ClipLibrary.Entry entry))
            {
                _swap = _layer < 0.05f ? 1 : 0;
                _now = 1 - _now;
                Load(ref _slots[_now], entry, _now);
                _slots[_now].Time = entry.loop ? 0 : action.Progress;
                _clip = action.Clip;
                _key = action.Key;
            }
            has &= action.Clip == _clip;
            _layer = Mathf.MoveTowards(_layer, has ? 1 : 0, dt / (has ? BlendIn : BlendOut));
            _swap = Mathf.MoveTowards(_swap, 1, dt / BlendIn);
            if (!has && _layer <= 0) { _clip = null; _key = 0; }
            // Released legs only take over while the body really moves; otherwise the stance of the action stays.
            _feet = Mathf.MoveTowards(_feet, has ? (action.FeetFree && speed > 0.3f ? 1 : 0) : speed > 0.3f ? 1 : _feet, dt / 0.1f);
            ref Slot slot = ref _slots[_now];
            if (slot.Full.IsValid())
            {
                if (slot.Entry.loop) slot.Time = Mathf.Repeat(slot.Time + dt / slot.Entry.clip.length, 1);
                else if (has && dt > 0) slot.Time = Mathf.MoveTowards(slot.Time, action.Progress, CatchUp * dt + Mathf.Abs(action.Progress - slot.Time) * 0.5f);
                Seek(slot.Full, slot.Time);
                if (slot.Upper.IsValid()) Seek(slot.Upper, slot.Time);
            }
            _full.SetInputWeight(_now, _swap);
            _full.SetInputWeight(1 - _now, 1 - _swap);
            _upper.SetInputWeight(_now, _swap);
            _upper.SetInputWeight(1 - _now, 1 - _swap);
            float free = _human ? _feet : 0;
            _layers.SetInputWeight(1, _layer * (1 - free));
            _layers.SetInputWeight(2, _human ? _layer : 0);
        }

        private void Load(ref Slot slot, in ClipLibrary.Entry entry, int input)
        {
            if (slot.Full.IsValid()) { _full.DisconnectInput(input); slot.Full.Destroy(); }
            if (slot.Upper.IsValid()) { _upper.DisconnectInput(input); slot.Upper.Destroy(); }
            slot.Entry = entry;
            slot.Full = NewClip(entry.clip);
            _graph.Connect(slot.Full, 0, _full, input);
            if (!_human) return;
            slot.Upper = NewClip(entry.clip);
            _graph.Connect(slot.Upper, 0, _upper, input);
        }

        private AnimationClipPlayable NewClip(AnimationClip clip)
        {
            AnimationClipPlayable p = AnimationClipPlayable.Create(_graph, clip);
            p.SetApplyFootIK(_human);
            p.SetApplyPlayableIK(false);
            p.SetSpeed(0);
            return p;
        }

        private static void Seek(AnimationClipPlayable p, float progress) => p.SetTime(Mathf.Clamp01(progress) * p.GetAnimationClip().length * 0.9999f);

        /// <summary>Destroys the graph.</summary>
        public void Dispose()
        {
            if (_graph.IsValid()) _graph.Destroy();
            if (_mask != null) UnityEngine.Object.Destroy(_mask);
        }
    }
}
