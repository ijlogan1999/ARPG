using System;
using System.Collections.Generic;

namespace DrownedStar.Core.Data
{
    /// <summary>
    /// The Constellation (passive tree) as an undirected adjacency graph built from
    /// <c>constellation.json</c> edges. Allocation rules (adjacency, D62 blocked start nodes, points)
    /// live in the Progression module; this type only answers graph questions.
    /// </summary>
    public sealed class ConstellationGraph
    {
        private static readonly IReadOnlyList<string> Empty = new string[0];
        private readonly Dictionary<string, List<string>> _adjacent = new Dictionary<string, List<string>>(StringComparer.Ordinal);
        private readonly HashSet<string> _nodes = new HashSet<string>(StringComparer.Ordinal);

        /// <summary>Builds the graph.</summary>
        public ConstellationGraph(ConstellationFile file)
        {
            foreach (ConstellationNodeDef n in file.Nodes) _nodes.Add(n.Id);
            foreach (ConstellationEdge e in file.Edges)
            {
                Link(e.From, e.To);
                Link(e.To, e.From);
            }
        }

        private void Link(string a, string b)
        {
            if (!_adjacent.TryGetValue(a, out var list)) { list = new List<string>(); _adjacent[a] = list; }
            if (!list.Contains(b)) list.Add(b);
        }

        /// <summary>Number of nodes.</summary>
        public int NodeCount => _nodes.Count;

        /// <summary>Nodes joined to <paramref name="nodeId"/> by an edge.</summary>
        public IReadOnlyList<string> Neighbours(string nodeId) =>
            nodeId != null && _adjacent.TryGetValue(nodeId, out var l) ? l : Empty;

        /// <summary>True when an edge joins the two nodes.</summary>
        public bool AreAdjacent(string a, string b) => _adjacent.TryGetValue(a, out var l) && l.Contains(b);

        /// <summary>Nodes that cannot be reached from <paramref name="start"/> without entering <paramref name="blocked"/> nodes.</summary>
        public List<string> UnreachableFrom(string start, ICollection<string> blocked = null)
        {
            var seen = new HashSet<string>(StringComparer.Ordinal) { start };
            var queue = new Queue<string>();
            queue.Enqueue(start);
            while (queue.Count > 0)
            {
                string n = queue.Dequeue();
                foreach (string m in Neighbours(n))
                {
                    if (blocked != null && blocked.Contains(m)) continue;
                    if (seen.Add(m)) queue.Enqueue(m);
                }
            }
            var missing = new List<string>();
            foreach (string n in _nodes) if (!seen.Contains(n) && (blocked == null || !blocked.Contains(n))) missing.Add(n);
            missing.Sort(StringComparer.Ordinal);
            return missing;
        }
    }
}
