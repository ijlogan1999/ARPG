using System;
using System.Collections.Generic;

namespace DrownedStar.Core.Data
{
    /// <summary>
    /// Collects id definitions, cross-references and enum violations while the generated
    /// <c>DataModelWalk</c> visits every loaded model. Mirrors the <c>x-id</c> / <c>x-ref</c> rules of
    /// <c>tools/validate_data.py</c> so Unity fails loudly on the same data problems.
    /// </summary>
    internal sealed class DataWalker
    {
        private readonly Dictionary<string, Dictionary<string, string>> _ids = new Dictionary<string, Dictionary<string, string>>(StringComparer.Ordinal);
        private readonly List<(string types, string value, string location)> _refs = new List<(string, string, string)>();
        private readonly List<string> _errors;

        public DataWalker(List<string> errors) { _errors = errors; }

        /// <summary>id type -> (id -> location of its definition).</summary>
        public IReadOnlyDictionary<string, Dictionary<string, string>> Ids => _ids;

        public void DefineId(string type, string id, string location)
        {
            if (id == null) return;
            if (!_ids.TryGetValue(type, out var table))
            {
                table = new Dictionary<string, string>(StringComparer.Ordinal);
                _ids[type] = table;
            }
            if (table.TryGetValue(id, out string first))
                _errors.Add(location + ": duplicate " + type + " id '" + id + "' (first defined at " + first + ")");
            else
                table[id] = location;
        }

        public void Ref(string types, string value, string location)
        {
            if (value == null) return;
            _refs.Add((types, value, location));
        }

        public void Enum(string value, string[] allowed, string location)
        {
            if (value == null) return;
            if (Array.IndexOf(allowed, value) < 0)
                _errors.Add(location + ": value '" + value + "' is not one of [" + string.Join(", ", allowed) + "]");
        }

        /// <summary>Every (stat, kind, location) triple seen on a stat modifier, checked against stats.json later.</summary>
        public List<(string stat, string kind, string location)> StatModifiers { get; } = new List<(string, string, string)>();

        public void StatModifier(string stat, string kind, string location)
        {
            if (stat == null || kind == null) return;
            StatModifiers.Add((stat, kind, location));
        }

        public bool HasId(string type, string id) => _ids.TryGetValue(type, out var t) && t.ContainsKey(id);

        /// <summary>Checks every recorded reference against the defined ids. Call after all files are walked.</summary>
        public void ResolveReferences()
        {
            foreach (var (types, value, location) in _refs)
            {
                bool ok = false;
                foreach (string t in types.Split('|'))
                {
                    if (HasId(t, value)) { ok = true; break; }
                }
                if (!ok)
                    _errors.Add(location + ": unresolved reference '" + value + "' (expected a " + types.Replace("|", " or ") + " id)");
            }
        }
    }
}
