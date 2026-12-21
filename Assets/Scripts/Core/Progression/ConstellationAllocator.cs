using System.Collections.Generic;

namespace DrownedStar.Core.Progression
{
    /// <summary>
    /// Passive-tree allocation on The Constellation: a node is allocatable when adjacent to an allocated node;
    /// the class start is pre-allocated; other classes' start nodes cannot be taken or passed through (D62);
    /// refunds must keep the allocated set connected; respec is free in town (D61). Allocated node mods are
    /// added to the player's StatCollection with the node id as source.
    /// </summary>
    // TODO(swarm): Progression owner (Gameplay Programmer unless the Lead reassigns) — implement over
    // GameDatabase.Constellation (ConstellationGraph) with tests for D62 and connected refunds; save via ISaveable.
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
}
