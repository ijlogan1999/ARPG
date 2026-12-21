using System;
using System.Collections;
using System.Collections.Generic;

namespace DrownedStar.Core.Data
{
    /// <summary>
    /// Read-only, id-keyed view over a list of data definitions, preserving file order.
    /// <see cref="Get"/> throws a <see cref="KeyNotFoundException"/> naming the id type and the id,
    /// so a typo in code or data is obvious; use <see cref="TryGet"/> for optional lookups.
    /// </summary>
    /// <typeparam name="T">Definition type.</typeparam>
    public sealed class IdIndex<T> : IReadOnlyList<T> where T : class
    {
        private readonly List<T> _items;
        private readonly Dictionary<string, T> _byId;
        private readonly string _typeName;

        /// <summary>Builds the index. Later duplicates are ignored (the loader reports them as errors).</summary>
        public IdIndex(string typeName, IEnumerable<T> items, Func<T, string> idOf)
        {
            _typeName = typeName;
            _items = new List<T>();
            _byId = new Dictionary<string, T>(StringComparer.Ordinal);
            if (items == null) return;
            foreach (T item in items)
            {
                if (item == null) continue;
                string id = idOf(item);
                if (id == null || _byId.ContainsKey(id)) continue;
                _byId[id] = item;
                _items.Add(item);
            }
        }

        /// <summary>The id type name used in error messages (e.g. <c>rite</c>).</summary>
        public string TypeName => _typeName;

        /// <summary>Number of definitions.</summary>
        public int Count => _items.Count;

        /// <summary>Definition at a position, in file order.</summary>
        public T this[int index] => _items[index];

        /// <summary>Returns the definition with this id or throws <see cref="KeyNotFoundException"/>.</summary>
        public T Get(string id)
        {
            if (id != null && _byId.TryGetValue(id, out T v)) return v;
            throw new KeyNotFoundException("Unknown " + _typeName + " id '" + (id ?? "<null>") + "'.");
        }

        /// <summary>Looks up a definition without throwing.</summary>
        public bool TryGet(string id, out T value)
        {
            if (id != null && _byId.TryGetValue(id, out value)) return true;
            value = null;
            return false;
        }

        /// <summary>True when the id exists.</summary>
        public bool Contains(string id) => id != null && _byId.ContainsKey(id);

        /// <inheritdoc/>
        public IEnumerator<T> GetEnumerator() => _items.GetEnumerator();

        IEnumerator IEnumerable.GetEnumerator() => _items.GetEnumerator();
    }
}
