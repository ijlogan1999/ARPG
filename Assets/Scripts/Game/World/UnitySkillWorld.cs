using DrownedStar.Core.Entities;
using DrownedStar.Core.Session;
using DrownedStar.Game.Util;
using UnityEngine;
using UnityEngine.AI;

namespace DrownedStar.Game.World
{
    /// <summary>Walls from physics and walkable ground from the NavMesh, for Rites.</summary>
    public sealed class UnitySkillWorld : ISkillWorld
    {
        private const float RayHeight = 1.1f, SnapDistance = 2f;
        private readonly LayerMask _worldMask;

        /// <summary>Creates the world. <paramref name="worldMask"/> holds the colliders that stop projectiles and dashes.</summary>
        public UnitySkillWorld(LayerMask worldMask) { _worldMask = worldMask; }

        /// <inheritdoc/>
        public bool TryHitWall(Position3 from, Position3 direction, double distance, out double hitDistance)
        {
            hitDistance = 0;
            if (distance <= 0) return false;
            Vector3 origin = from.ToUnity() + Vector3.up * RayHeight;
            if (!Physics.Raycast(origin, direction.ToUnity(), out RaycastHit hit, (float)distance, _worldMask, QueryTriggerInteraction.Ignore)) return false;
            hitDistance = hit.distance;
            return true;
        }

        /// <inheritdoc/>
        public Position3 Walkable(Position3 from, Position3 to)
        {
            if (NavMesh.SamplePosition(to.ToUnity(), out NavMeshHit hit, SnapDistance, NavMesh.AllAreas)) return hit.position.ToCore();
            // Nothing walkable there (beyond an edge): go as far as the ground reaches.
            if (NavMesh.SamplePosition(from.ToUnity(), out NavMeshHit start, SnapDistance, NavMesh.AllAreas)
                && NavMesh.Raycast(start.position, to.ToUnity(), out NavMeshHit edge, NavMesh.AllAreas)) return edge.position.ToCore();
            return from;
        }
    }
}
