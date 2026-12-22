using System;
using System.Collections.Generic;
using DrownedStar.Core.Audio;
using DrownedStar.Core.Data;
using UnityEngine;

namespace DrownedStar.Game.Audio
{
    /// <summary>
    /// Plays the events of sounds.json: picks a take, varies the pitch, keeps to the limits of each event and of the whole,
    /// and sets every volume from the mix each frame.
    /// </summary>
    public sealed class SoundPlayer
    {
        private const float FullUpTo = 3;

        /// <summary>One sound that is being played.</summary>
        public sealed class Voice
        {
            internal AudioSource Source;
            internal SoundEventDef Event;
            internal float Base, Fade = 1, FadeTo = 1, FadePerS;
            internal Transform Follow;
            internal double Started, Until;
            internal bool Busy;

            /// <summary>Loudness now, before the player's sliders (tests, music).</summary>
            public float Level => Busy ? Fade : 0;
            /// <summary>True while it is heard or waits for its start.</summary>
            public bool IsPlaying => Busy;
            /// <summary>The event's id.</summary>
            public string Id => Event?.Id;

            /// <summary>Goes to a loudness (0 to 1) in some seconds.</summary>
            public void FadeInto(float level, float seconds)
            {
                FadeTo = level;
                FadePerS = 1 / Mathf.Max(0.01f, seconds);
            }

            /// <summary>Changes the loudness at once.</summary>
            public void SetLevel(float level) => Fade = FadeTo = level;
        }

        private readonly SoundBank _bank;
        private readonly Core.Save.AudioSettings _settings;
        private readonly Dictionary<string, SoundEventDef> _events = new Dictionary<string, SoundEventDef>(StringComparer.Ordinal);
        private readonly Dictionary<string, double> _last = new Dictionary<string, double>(StringComparer.Ordinal);
        private readonly Dictionary<string, int> _lastTake = new Dictionary<string, int>(StringComparer.Ordinal);
        private readonly List<Voice> _voices = new List<Voice>();
        private readonly System.Random _random = new System.Random(1928);
        private double _now;

        /// <summary>Creates the voices under a parent.</summary>
        public SoundPlayer(SoundsFile sounds, SoundBank bank, Core.Save.AudioSettings settings, Transform parent)
        {
            _bank = bank;
            _settings = settings;
            Mix = new AudioMix(sounds.Mix);
            foreach (SoundEventDef e in sounds.Events) _events[e.Id] = e;
            var root = new GameObject("Voices").transform;
            root.SetParent(parent, false);
            for (int i = 0; i < sounds.Mix.MaxVoices; i++)
            {
                var source = new GameObject("Voice " + i).AddComponent<AudioSource>();
                source.transform.SetParent(root, false);
                source.playOnAwake = false;
                source.dopplerLevel = 0;
                source.rolloffMode = AudioRolloffMode.Linear;
                source.minDistance = FullUpTo;
                source.spread = 30;
                _voices.Add(new Voice { Source = source });
            }
        }

        /// <summary>Sliders, ducking, pause.</summary>
        public AudioMix Mix { get; }
        /// <summary>Everything played so far, by id (tests).</summary>
        public Dictionary<string, int> Played { get; } = new Dictionary<string, int>(StringComparer.Ordinal);
        /// <summary>Voices in use.</summary>
        public int Active { get { int n = 0; foreach (Voice v in _voices) if (v.Busy) n++; return n; } }

        /// <summary>A number between two bounds.</summary>
        public float Random(double min, double max) => (float)(min + (max - min) * _random.NextDouble());

        /// <summary>
        /// Plays a sound; without a place it is heard the same everywhere. Null when there is no id, it came too soon after the
        /// last one, or it is too far away.
        /// </summary>
        public Voice Play(string id, Vector3? at = null, double db = 0, float delay = 0, Transform follow = null, float level = 1, float pitch = 1)
        {
            if (id == null) return null;
            if (!_events.TryGetValue(id, out SoundEventDef e)) throw new KeyNotFoundException("sounds.json has no event '" + id + "'");
            if (follow != null) at = follow.position;
            bool placed = at.HasValue && e.RangeM.HasValue;
            bool loop = e.Loop == true;
            if (placed && !loop && (at.Value - Ear).sqrMagnitude > e.RangeM.Value * e.RangeM.Value) return null;
            if (!loop && _last.TryGetValue(id, out double before) && _now - before < Math.Max(0.02, e.CooldownS ?? 0)) return null;
            Voice v = Free(e);
            if (v == null) return null;
            _last[id] = _now;
            Played.TryGetValue(id, out int times);
            Played[id] = times + 1;

            AudioClip clip = Take(id);
            AudioSource s = v.Source;
            v.Busy = true;
            v.Event = e;
            v.Base = (float)Loudness.Gain(e.VolumeDb + db);
            v.Fade = v.FadeTo = level;
            v.Follow = follow;
            v.Started = _now + delay;
            s.clip = clip;
            s.loop = loop;
            s.pitch = pitch * (1 + Random(-1, 1) * (float)e.PitchPct / 100);
            v.Until = loop ? double.MaxValue : v.Started + clip.length / Mathf.Max(0.1f, s.pitch) + 0.05;
            s.spatialBlend = placed ? 1 : 0;
            s.maxDistance = placed ? Mathf.Max(FullUpTo + 1, (float)e.RangeM.Value) : 500;
            s.reverbZoneMix = Mix.IsDry(e.Group) ? 0 : 1;
            s.bypassListenerEffects = e.Group == "ui" || e.Group == "sanity" || e.Group == "voice";
            s.transform.position = placed ? at.Value : Ear;
            s.volume = Volume(v);
            if (delay > 0) s.PlayDelayed(delay); else s.Play();
            if (e.Group == "tells" || e.Group == "stinger" || e.Group == "voice") Mix.Heard(e.Group, delay + clip.length);
            return v;
        }

        /// <summary>Starts several loops on the same sample, silent, so they stay together.</summary>
        public List<Voice> PlayTogether(IReadOnlyList<string> ids)
        {
            double start = DspTime + 0.1;
            var all = new List<Voice>();
            foreach (string id in ids)
            {
                Voice v = Play(id, level: 0);
                if (v != null) { v.Source.Stop(); v.Source.PlayScheduled(start); }
                all.Add(v);
            }
            return all;
        }

        private static double DspTime => UnityEngine.AudioSettings.dspTime;

        /// <summary>Ends a sound at once.</summary>
        public void Stop(Voice v)
        {
            if (v == null || !v.Busy) return;
            v.Busy = false;
            v.Follow = null;
            v.Source.Stop();
            v.Source.clip = null;
        }

        /// <summary>Where the listener is.</summary>
        public Vector3 Ear { get; set; }

        /// <summary>Moves fades and volumes on. Runs in real time, also while the game is paused.</summary>
        public void Tick(float dt)
        {
            _now += dt;
            Mix.Tick(dt);
            foreach (Voice v in _voices)
            {
                if (!v.Busy) continue;
                v.Fade = Mathf.MoveTowards(v.Fade, v.FadeTo, v.FadePerS * dt);
                if (_now >= v.Until) { Stop(v); continue; }
                if (v.Follow != null) v.Source.transform.position = v.Follow.position;
                v.Source.volume = Volume(v);
            }
        }

        private float Volume(Voice v) => v.Base * v.Fade * (float)Mix.GroupGain(v.Event.Group, _settings);

        private AudioClip Take(string id)
        {
            AudioClip[] clips = _bank[id];
            if (clips.Length == 1) return clips[0];
            int take = _random.Next(clips.Length - 1);
            if (_lastTake.TryGetValue(id, out int last) && take >= last) take++; // never the same twice in a row
            _lastTake[id] = take;
            return clips[take];
        }

        // A free voice; an event over its limit, or a full house, gives up its oldest sound that is not a loop.
        private Voice Free(SoundEventDef e)
        {
            Voice free = null, oldest = null, oldestSame = null;
            int same = 0;
            foreach (Voice v in _voices)
            {
                if (!v.Busy) { free = free ?? v; continue; }
                if (v.Event == e)
                {
                    same++;
                    if (oldestSame == null || v.Started < oldestSame.Started) oldestSame = v;
                }
                if (v.Event.Loop != true && (oldest == null || v.Started < oldest.Started)) oldest = v;
            }
            if (same >= e.MaxVoices) { if (e.Loop == true) return null; Stop(oldestSame); return oldestSame; }
            if (free != null) return free;
            if (oldest != null) Stop(oldest);
            return oldest;
        }
    }
}
