using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>Which meshes are visible for what she wears. The model holds all zones at once; an item shows some and hides others.</summary>
    public sealed class HeroGear
    {
        private readonly HeroFile _file;
        private readonly Dictionary<string, List<Renderer>> _zones = new();
        private readonly Dictionary<string, string> _worn = new();

        /// <summary>Item worn in each slot; a missing slot is empty.</summary>
        public IReadOnlyDictionary<string, string> Worn => _worn;
        /// <summary>Slots in the order of the keys 1 to 5.</summary>
        public string[] Slots => _file.slots;
        /// <summary>Called after every change of clothes.</summary>
        public event Action Changed;
        /// <summary>Whether a zone can be seen now.</summary>
        public bool Shows(string zone) => _zones.TryGetValue(zone, out List<Renderer> r) && r[0].enabled;
        /// <summary>Zones that can be seen now.</summary>
        public IEnumerable<string> Visible => _zones.Where(z => z.Value[0].enabled).Select(z => z.Key);

        /// <summary>Sorts the meshes of the model by zone (name without _LOD0).</summary>
        public HeroGear(HeroFile file, IEnumerable<Renderer> meshes)
        {
            _file = file;
            foreach (Renderer r in meshes)
            {
                int cut = r.name.LastIndexOf("_LOD", StringComparison.Ordinal);
                string zone = cut > 0 ? r.name[..cut] : r.name;
                if (!_zones.TryGetValue(zone, out List<Renderer> list)) _zones[zone] = list = new List<Renderer>();
                list.Add(r);
            }
            foreach (string z in file.@base.Concat(file.items.SelectMany(i => (i.show ?? Array.Empty<string>()).Concat(i.hide ?? Array.Empty<string>()))).Distinct())
                if (!_zones.ContainsKey(z)) Debug.LogWarning("[HeroStage] hero.json names the zone " + z + ", the model has none");
            Apply();
        }

        /// <summary>Everything off.</summary>
        public void Strip() { _worn.Clear(); Apply(); }

        /// <summary>The whole set named in hero.json.</summary>
        public void Dress() => Wear(_file.full);

        /// <summary>Exactly these items.</summary>
        public void Wear(IEnumerable<string> ids)
        {
            _worn.Clear();
            foreach (string id in ids)
            {
                HeroItem i = Array.Find(_file.items, q => q.id == id);
                if (i == null) Debug.LogWarning("[HeroStage] no item " + id);
                else _worn[i.slot] = i.id;
            }
            Apply();
        }

        /// <summary>The next item of a slot, after the last one nothing.</summary>
        public string Next(int slot)
        {
            if (slot < 0 || slot >= _file.slots.Length) return null;
            string s = _file.slots[slot];
            HeroItem[] choice = _file.items.Where(i => i.slot == s).ToArray();
            int now = _worn.TryGetValue(s, out string id) ? Array.FindIndex(choice, i => i.id == id) : -1;
            if (now + 1 < choice.Length) _worn[s] = choice[now + 1].id; else _worn.Remove(s);
            Apply();
            return _worn.TryGetValue(s, out id) ? id : null;
        }

        /// <summary>Name of the item in a slot for people.</summary>
        public string NameOf(string slot) => _worn.TryGetValue(slot, out string id) ? Array.Find(_file.items, i => i.id == id).name : "-";

        private void Apply()
        {
            var shown = new HashSet<string>(_file.@base);
            HeroItem[] worn = _file.items.Where(i => _worn.ContainsValue(i.id)).ToArray();
            foreach (HeroItem i in worn) shown.UnionWith(i.show ?? Array.Empty<string>());
            foreach (HeroItem i in worn) shown.ExceptWith(i.hide ?? Array.Empty<string>());
            foreach (HeroVariant v in _file.variants)
            {
                if (string.IsNullOrEmpty(v.use) || !_zones.ContainsKey(v.use)) continue;
                bool other = _worn.ContainsValue(v.with) && shown.Contains(v.zone);
                if (other) { shown.Remove(v.zone); shown.Add(v.use); }
            }
            foreach (KeyValuePair<string, List<Renderer>> z in _zones)
                foreach (Renderer r in z.Value) r.enabled = shown.Contains(z.Key);
            Changed?.Invoke();
        }
    }
}
