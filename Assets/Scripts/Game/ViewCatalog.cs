using System;
using System.Collections.Generic;
using DrownedStar.Game.Animation;
using UnityEngine;

namespace DrownedStar.Game
{
    /// <summary>Prefabs keyed by data id. Holds no numbers: those live in Assets/Data (ARCHITECTURE 4, rule 4).</summary>
    public sealed class ViewCatalog : ScriptableObject
    {
        [Serializable]
        public struct Entry
        {
            public string id;
            public GameObject prefab;
        }

        [SerializeField] private List<Entry> classes = new List<Entry>();
        [SerializeField] private List<Entry> enemies = new List<Entry>();
        [SerializeField] private List<Entry> props = new List<Entry>();
        [SerializeField] private List<Entry> npcs = new List<Entry>();
        [SerializeField] private ClipLibrary clips;
        [SerializeField] private Audio.SoundBank sounds;
        [SerializeField] private Vfx.EffectSet effects;

        /// <summary>Materials of particles, marks and beams.</summary>
        public Vfx.EffectSet Effects { get => effects; set => effects = value; }
        /// <summary>Clips of every sound event.</summary>
        public Audio.SoundBank Sounds { get => sounds; set => sounds = value; }
        /// <summary>Animation clips.</summary>
        public ClipLibrary Clips => clips;
        public GameObject ClassPrefab(string id) => Find(classes, id);
        public GameObject EnemyPrefab(string id) => Find(enemies, id);

        /// <summary>The body a boss takes on in a later phase (2, 3, ...), or null when he keeps the one he has.</summary>
        public GameObject PhasePrefab(string id, int phase)
        {
            string name = id + "_p" + phase;
            foreach (Entry e in enemies) if (e.id == name) return e.prefab;
            return null;
        }

        /// <summary>Model held in a hand for an item class or a Rite's weapon prop, or null when there is none yet.</summary>
        public GameObject PropPrefab(string id)
        {
            foreach (Entry e in props) if (e.id == id) return e.prefab;
            return null;
        }

        /// <summary>Body of an NPC, or null when there is none yet.</summary>
        public GameObject NpcPrefab(string id)
        {
            foreach (Entry e in npcs) if (e.id == id) return e.prefab;
            return null;
        }

        /// <summary>Fills the catalog (editor builder).</summary>
        public void Set(List<Entry> classEntries, List<Entry> enemyEntries, List<Entry> propEntries, List<Entry> npcEntries, ClipLibrary library)
        {
            props = propEntries;
            npcs = npcEntries;
            clips = library;
            classes = classEntries;
            enemies = enemyEntries;
        }

        /// <summary>Gives an item class its model (editor builder).</summary>
        public void SetProp(string id, GameObject prefab)
        {
            int i = props.FindIndex(e => e.id == id);
            var entry = new Entry { id = id, prefab = prefab };
            if (i < 0) props.Add(entry); else props[i] = entry;
        }

        /// <summary>Puts another body in for one class (editor builder).</summary>
        public void SetClass(string id, GameObject prefab)
        {
            int i = classes.FindIndex(e => e.id == id);
            var entry = new Entry { id = id, prefab = prefab };
            if (i < 0) classes.Add(entry); else classes[i] = entry;
        }

        /// <summary>A body made for one person goes to the entry with its name, whatever that entry borrowed before.</summary>
        public int Own(GameObject prefab)
        {
            int n = 0;
            foreach (List<Entry> list in new[] { npcs, enemies })
                for (int i = 0; i < list.Count; i++)
                {
                    if (list[i].id != prefab.name || list[i].prefab == prefab) continue;
                    list[i] = new Entry { id = list[i].id, prefab = prefab };
                    n++;
                }
            return n;
        }

        /// <summary>Adds the body of a later phase, named after the boss with _p2 or _p3 at the end (editor builder).</summary>
        public int AddPhase(GameObject prefab)
        {
            string name = prefab.name;
            if (name.Length < 4 || name[name.Length - 3] != '_' || name[name.Length - 2] != 'p' || !enemies.Exists(e => e.id == name.Substring(0, name.Length - 3))) return 0;
            enemies.RemoveAll(e => e.id == name);
            enemies.Add(new Entry { id = name, prefab = prefab });
            return 1;
        }

        /// <summary>Puts a newer body in wherever the one of that name stands, and returns how many places that were (editor builder).</summary>
        public int Replace(string prefabName, GameObject prefab)
        {
            int n = 0;
            foreach (List<Entry> list in new[] { npcs, enemies })
                for (int i = 0; i < list.Count; i++)
                {
                    if (list[i].prefab == null || list[i].prefab.name != prefabName) continue;
                    list[i] = new Entry { id = list[i].id, prefab = prefab };
                    n++;
                }
            return n;
        }

        private static GameObject Find(List<Entry> list, string id)
        {
            foreach (Entry e in list) if (e.id == id && e.prefab != null) return e.prefab;
            throw new KeyNotFoundException("ViewCatalog has no prefab for '" + id + "'; run Drowned Star/Levels/Build Greybox");
        }
    }
}
