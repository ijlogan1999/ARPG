using System;
using System.Collections.Generic;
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
        [SerializeField] private Material effectMaterial;

        /// <summary>Unlit transparent material for grey-box decals and projectiles.</summary>
        public Material EffectMaterial => effectMaterial;
        public GameObject ClassPrefab(string id) => Find(classes, id);
        public GameObject EnemyPrefab(string id) => Find(enemies, id);

        /// <summary>Fills the catalog (editor builder).</summary>
        public void Set(List<Entry> classEntries, List<Entry> enemyEntries, Material effects)
        {
            classes = classEntries;
            enemies = enemyEntries;
            effectMaterial = effects;
        }

        private static GameObject Find(List<Entry> list, string id)
        {
            foreach (Entry e in list) if (e.id == id && e.prefab != null) return e.prefab;
            throw new KeyNotFoundException("ViewCatalog has no prefab for '" + id + "'; run Drowned Star/Levels/Build Greybox");
        }
    }
}
