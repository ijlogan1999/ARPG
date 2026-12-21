using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Save;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Progression
{
    /// <summary>
    /// Passive-tree allocation on The Constellation: a node is allocatable when adjacent to an allocated node;
    /// the class start is pre-allocated; other classes' start nodes cannot be taken or passed through (D62);
    /// refunds must keep the allocated set connected; respec is free in town (D61). Allocated node mods are
    /// added to the player's StatCollection with the node id as source.
    /// </summary>
    public interface IConstellationAllocator
    {
        /// <summary>Allocated node ids, including the class start.</summary>
        IReadOnlyCollection<string> Allocated { get; }
        /// <summary>Unspent passive points.</summary>
        int PointsAvailable { get; }
        /// <summary>True when the node can be allocated now.</summary>
        bool CanAllocate(string nodeId);
        /// <summary>Allocates a node and applies its mods. Returns false if not allowed.</summary>
        bool TryAllocate(string nodeId);
        /// <summary>Refunds a node if the rest stays connected. Returns false if not allowed.</summary>
        bool TryRefund(string nodeId);
        /// <summary>Refunds everything except the class start.</summary>
        void RefundAll();
    }

    /// <summary>Passive point budget (CANON: 16 points at level 15 = 14 from levels + 2 from quests).</summary>
    public static class PassivePoints
    {
        /// <summary>Total points a character has earned: <c>(level − 1) × per_level_after_1 + quest points</c>.</summary>
        public static int Total(XpRules rules, int level, int questPoints)
        {
            if (rules == null) throw new ArgumentNullException(nameof(rules));
            return Math.Max(0, level - 1) * rules.PassivePointsPerLevel + Math.Max(0, questPoints);
        }
    }

    /// <summary>
    /// Default <see cref="IConstellationAllocator"/> over <see cref="GameDatabase.Constellation"/>.
    /// Points come from a callback (level points + quest points, see <see cref="PassivePoints.Total"/>), so the budget
    /// follows the character without extra wiring. Refunds are only allowed while <c>canRespec</c> returns true
    /// (D61: in town); allocation is allowed anywhere. Saves into <see cref="CharacterSave.AllocatedNodes"/>.
    /// </summary>
    public sealed class ConstellationAllocator : IConstellationAllocator, ISaveable
    {
        private readonly GameDatabase _db;
        private readonly ConstellationGraph _graph;
        private readonly StatCollection _stats;
        private readonly Func<int> _totalPoints;
        private readonly Func<bool> _canRespec;
        private readonly HashSet<string> _blocked = new HashSet<string>(StringComparer.Ordinal);
        private readonly HashSet<string> _allocated = new HashSet<string>(StringComparer.Ordinal);
        private readonly List<string> _order = new List<string>();

        /// <summary>Creates an allocator with only the class start allocated.</summary>
        /// <param name="db">Loaded data.</param>
        /// <param name="classId">Class id (classes.json); selects the start node.</param>
        /// <param name="stats">The player's stats (node mods are added with the node id as source), or null for headless checks.</param>
        /// <param name="totalPoints">Total points earned so far (spent + unspent).</param>
        /// <param name="canRespec">True when refunds are allowed (D61: in town), or null to always allow.</param>
        public ConstellationAllocator(GameDatabase db, string classId, StatCollection stats, Func<int> totalPoints, Func<bool> canRespec = null)
        {
            _db = db ?? throw new ArgumentNullException(nameof(db));
            _graph = db.Constellation;
            _stats = stats;
            _totalPoints = totalPoints ?? throw new ArgumentNullException(nameof(totalPoints));
            _canRespec = canRespec;
            ClassId = classId;
            foreach (ConstellationNodeDef n in db.ConstellationData.Nodes)
            {
                if (n.ClassStart == null) continue;
                if (n.ClassStart == classId) StartNode = n.Id;
                else _blocked.Add(n.Id);
            }
            if (StartNode == null) throw new ArgumentException("No constellation start node for class '" + classId + "' (constellation.json class_start).", nameof(classId));
            _allocated.Add(StartNode);
            _order.Add(StartNode);
        }

        /// <summary>Class id.</summary>
        public string ClassId { get; }

        /// <summary>This class's start node (always allocated, never refunded).</summary>
        public string StartNode { get; }

        /// <summary>Raised after any allocation, refund or load.</summary>
        public event Action Changed;

        /// <inheritdoc/>
        public IReadOnlyCollection<string> Allocated => _order;

        /// <summary>Points spent (allocated nodes minus the start).</summary>
        public int PointsSpent => _allocated.Count - 1;

        /// <summary>Total points earned (from the callback).</summary>
        public int PointsTotal => _totalPoints();

        /// <inheritdoc/>
        public int PointsAvailable => PointsTotal - PointsSpent;

        /// <summary>True when refunds are allowed now (D61).</summary>
        public bool CanRespec => _canRespec == null || _canRespec();

        /// <summary>True when the node is allocated.</summary>
        public bool IsAllocated(string nodeId) => nodeId != null && _allocated.Contains(nodeId);

        /// <summary>True for other classes' start nodes (D62: never allocatable, never pathed through).</summary>
        public bool IsBlocked(string nodeId) => nodeId != null && _blocked.Contains(nodeId);

        /// <summary>Allocated keystone node ids, in allocation order.</summary>
        public IReadOnlyList<string> AllocatedKeystones
        {
            get
            {
                var list = new List<string>();
                foreach (string id in _order) if (_db.Nodes.Get(id).Type == "keystone") list.Add(id);
                return list;
            }
        }

        /// <summary>Keystone rule-flag stats (<c>keystone_*</c>) granted by allocated nodes.</summary>
        public IReadOnlyList<string> KeystoneFlags
        {
            get
            {
                var list = new List<string>();
                foreach (string id in _order)
                    foreach (StatMod m in _db.Nodes.Get(id).Mods)
                        if (m.Stat.StartsWith("keystone_", StringComparison.Ordinal) && m.Value >= 1) list.Add(m.Stat);
                return list;
            }
        }

        /// <summary>True when the node is adjacent to the allocated set and could be taken with a free point.</summary>
        public bool IsReachable(string nodeId)
        {
            if (nodeId == null || !_db.Nodes.Contains(nodeId) || _allocated.Contains(nodeId) || _blocked.Contains(nodeId)) return false;
            foreach (string n in _graph.Neighbours(nodeId)) if (_allocated.Contains(n)) return true;
            return false;
        }

        /// <inheritdoc/>
        public bool CanAllocate(string nodeId) => PointsAvailable > 0 && IsReachable(nodeId);

        /// <inheritdoc/>
        public bool TryAllocate(string nodeId)
        {
            if (!CanAllocate(nodeId)) return false;
            Add(nodeId);
            Changed?.Invoke();
            return true;
        }

        /// <summary>True when the node is allocated, is not the start, respec is allowed and the rest stays connected.</summary>
        public bool CanRefund(string nodeId)
        {
            if (!CanRespec || nodeId == null || nodeId == StartNode || !_allocated.Contains(nodeId)) return false;
            return StaysConnectedWithout(nodeId);
        }

        /// <inheritdoc/>
        public bool TryRefund(string nodeId)
        {
            if (!CanRefund(nodeId)) return false;
            Remove(nodeId);
            Changed?.Invoke();
            return true;
        }

        /// <inheritdoc/>
        /// <exception cref="InvalidOperationException">Respec is not allowed here (D61: town only).</exception>
        public void RefundAll()
        {
            if (!CanRespec) throw new InvalidOperationException("Constellation respec is only allowed in town (D61).");
            ClearAll();
            Changed?.Invoke();
        }

        /// <summary>
        /// Cheapest path (fewest new nodes) from the allocated set to <paramref name="nodeId"/>, avoiding blocked starts:
        /// the nodes to allocate, in order, ending with the target. Empty if already allocated; null if unreachable.
        /// </summary>
        public List<string> PathTo(string nodeId)
        {
            if (nodeId == null || !_db.Nodes.Contains(nodeId) || _blocked.Contains(nodeId)) return null;
            if (_allocated.Contains(nodeId)) return new List<string>();
            var prev = new Dictionary<string, string>(StringComparer.Ordinal);
            var queue = new Queue<string>();
            foreach (string a in _order) { prev[a] = null; queue.Enqueue(a); }
            while (queue.Count > 0)
            {
                string n = queue.Dequeue();
                foreach (string m in _graph.Neighbours(n))
                {
                    if (_blocked.Contains(m) || prev.ContainsKey(m)) continue;
                    prev[m] = n;
                    if (m == nodeId)
                    {
                        var path = new List<string>();
                        for (string c = m; c != null && !_allocated.Contains(c); c = prev[c]) path.Add(c);
                        path.Reverse();
                        return path;
                    }
                    queue.Enqueue(m);
                }
            }
            return null;
        }

        /// <summary>Allocates every node on <see cref="PathTo"/> in order. Returns false (allocating nothing) if unreachable or too expensive.</summary>
        public bool TryAllocatePath(string nodeId)
        {
            List<string> path = PathTo(nodeId);
            if (path == null || path.Count > PointsAvailable) return false;
            foreach (string n in path) Add(n);
            if (path.Count > 0) Changed?.Invoke();
            return true;
        }

        // ------------------------------------------------------------------ save

        /// <inheritdoc/>
        public void WriteTo(SaveGame save)
        {
            if (save == null) throw new ArgumentNullException(nameof(save));
            save.Character.AllocatedNodes = new List<string>(_order);
        }

        /// <inheritdoc/>
        /// <exception cref="InvalidOperationException">The saved set has unknown or blocked nodes, is disconnected, or exceeds the point budget.</exception>
        public void ReadFrom(SaveGame save)
        {
            if (save == null) throw new ArgumentNullException(nameof(save));
            List<string> nodes = save.Character.AllocatedNodes ?? new List<string>();
            var wanted = new HashSet<string>(StringComparer.Ordinal) { StartNode };
            foreach (string n in nodes)
            {
                if (!_db.Nodes.Contains(n)) throw new InvalidOperationException("Saved constellation node '" + n + "' does not exist in constellation.json.");
                if (_blocked.Contains(n)) throw new InvalidOperationException("Saved constellation node '" + n + "' is another class's start (D62).");
                wanted.Add(n);
            }
            if (wanted.Count - 1 > PointsTotal)
                throw new InvalidOperationException("Saved constellation spends " + (wanted.Count - 1) + " points but only " + PointsTotal + " are earned.");
            ClearAll();
            // Re-add in connected (BFS) order so allocation order stays valid.
            var queue = new Queue<string>();
            queue.Enqueue(StartNode);
            while (queue.Count > 0)
            {
                string n = queue.Dequeue();
                foreach (string m in _graph.Neighbours(n))
                {
                    if (!wanted.Contains(m) || _allocated.Contains(m)) continue;
                    Add(m);
                    queue.Enqueue(m);
                }
            }
            if (_allocated.Count != wanted.Count)
            {
                var missing = new List<string>();
                foreach (string n in wanted) if (!_allocated.Contains(n)) missing.Add(n);
                missing.Sort(StringComparer.Ordinal);
                ClearAll();
                throw new InvalidOperationException("Saved constellation nodes are not connected to " + StartNode + ": " + string.Join(", ", missing));
            }
            Changed?.Invoke();
        }

        // ------------------------------------------------------------------ internals

        private void Add(string nodeId)
        {
            _allocated.Add(nodeId);
            _order.Add(nodeId);
            if (_stats == null) return;
            foreach (StatMod m in _db.Nodes.Get(nodeId).Mods) _stats.AddModifier(StatModifier.FromData(m, nodeId));
        }

        private void Remove(string nodeId)
        {
            _allocated.Remove(nodeId);
            _order.Remove(nodeId);
            _stats?.RemoveModifiersFromSource(nodeId);
        }

        private void ClearAll()
        {
            for (int i = _order.Count - 1; i >= 0; i--)
                if (_order[i] != StartNode) Remove(_order[i]);
        }

        private bool StaysConnectedWithout(string removed)
        {
            var seen = new HashSet<string>(StringComparer.Ordinal) { StartNode };
            var queue = new Queue<string>();
            queue.Enqueue(StartNode);
            while (queue.Count > 0)
            {
                string n = queue.Dequeue();
                foreach (string m in _graph.Neighbours(n))
                {
                    if (m == removed || !_allocated.Contains(m)) continue;
                    if (seen.Add(m)) queue.Enqueue(m);
                }
            }
            return seen.Count == _allocated.Count - 1;
        }
    }
}
