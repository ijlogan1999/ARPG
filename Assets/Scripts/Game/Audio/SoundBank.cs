using System;
using System.Collections.Generic;
using UnityEngine;

namespace DrownedStar.Game.Audio
{
    /// <summary>The clips of every sound event, filled by the editor from Assets/Audio. How they sound together is in sounds.json.</summary>
    public sealed class SoundBank : ScriptableObject
    {
        [Serializable]
        public struct Entry
        {
            public string id;
            public AudioClip[] clips;
        }

        [SerializeField] private List<Entry> entries = new List<Entry>();
        private Dictionary<string, AudioClip[]> _clips;

        /// <summary>The takes of a sound.</summary>
        public AudioClip[] this[string id]
        {
            get
            {
                if (_clips == null)
                {
                    _clips = new Dictionary<string, AudioClip[]>(StringComparer.Ordinal);
                    foreach (Entry e in entries) _clips[e.id] = e.clips;
                }
                return _clips.TryGetValue(id, out AudioClip[] found) ? found : throw new KeyNotFoundException("SoundBank has no '" + id + "'; run Drowned Star/Levels/Build Greybox");
            }
        }

        /// <summary>Fills the bank (editor builder).</summary>
        public void Set(List<Entry> all)
        {
            entries = all;
            _clips = null;
        }
    }
}
