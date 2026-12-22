using System;
using System.Collections.Generic;
using DrownedStar.Core.Actors;
using DrownedStar.Core.AI;
using DrownedStar.Core.Entities;
using DrownedStar.Game.Util;
using UnityEngine;
using UnityEngine.AI;

namespace DrownedStar.Game.World
{
    /// <summary>
    /// The engine facts the AI asks for: line of sight from physics, paths from the NavMesh, and level markers
    /// (<see cref="AiMarker"/>). The player is bound after the session exists, because the session needs the world first.
    /// </summary>
    public sealed class NavMeshAiWorld : IAiWorld
    {
        private const float EyeHeight = 1.2f, SnapDistance = 2f;
        private readonly LayerMask _worldMask;
        private readonly NavMeshPath _path = new NavMeshPath();
        private Character _player;
        private Func<Vector3> _facing;

        /// <summary>Creates the world. <paramref name="worldMask"/> holds the colliders that block sight.</summary>
        public NavMeshAiWorld(LayerMask worldMask) { _worldMask = worldMask; }

        /// <summary>Connects the player character and its facing direction.</summary>
        public void Bind(Character player, Func<Vector3> facing)
        {
            _player = player;
            _facing = facing;
        }

        /// <inheritdoc/>
        public Position3 PlayerPosition => _player != null ? _player.Position : default;
        /// <inheritdoc/>
        public Position3 PlayerForward => _facing != null ? _facing().ToCore() : new Position3(0, 0, 1);
        /// <inheritdoc/>
        public bool PlayerAlive => _player != null && _player.IsAlive;
        /// <inheritdoc/>
        public bool PlayerDisabled => _player != null && (_player.IsStunned || _player.IsFrozen);
        /// <inheritdoc/>
        public SanityState PlayerSanityState => _player?.SanitySystem?.State ?? SanityState.Lucid;

        /// <inheritdoc/>
        public bool HasLineOfSight(Position3 from, Position3 to)
        {
            Vector3 up = Vector3.up * EyeHeight;
            return !Physics.Linecast(from.ToUnity() + up, to.ToUnity() + up, _worldMask, QueryTriggerInteraction.Ignore);
        }

        /// <inheritdoc/>
        public bool IsPathClear(Position3 from, Position3 to) =>
            Snap(from, out Vector3 a) && Snap(to, out Vector3 b) && !NavMesh.Raycast(a, b, out _, NavMesh.AllAreas);

        /// <inheritdoc/>
        public bool HasPath(Position3 from, Position3 to) =>
            Snap(from, out Vector3 a) && Snap(to, out Vector3 b) && NavMesh.CalculatePath(a, b, NavMesh.AllAreas, _path)
            && _path.status == NavMeshPathStatus.PathComplete;

        /// <inheritdoc/>
        public bool IsInWater(Position3 point) => Inside(AiMarkerKind.Water, point);

        /// <inheritdoc/>
        public bool IsHazard(Position3 point) => Inside(AiMarkerKind.Hazard, point);

        /// <inheritdoc/>
        public bool TryFindWater(Position3 near, double maxDistance, out Position3 water) =>
            Nearest(AiMarkerKind.Water, near, maxDistance, null, null, out water);

        /// <inheritdoc/>
        public bool TryFindCover(Position3 near, Position3 threat, double maxDistance, out Position3 cover) =>
            Nearest(AiMarkerKind.Cover, near, maxDistance, null, threat, out cover);

        /// <inheritdoc/>
        public bool TryFindWallAnchor(Position3 near, double maxDistance, Position3 avoid, out Position3 anchor) =>
            Nearest(AiMarkerKind.WallAnchor, near, maxDistance, avoid, null, out anchor);

        /// <inheritdoc/>
        public bool TryFindCorner(Position3 near, double maxDistance, Position3 avoid, out Position3 corner) =>
            Nearest(AiMarkerKind.Corner, near, maxDistance, avoid, null, out corner);

        /// <inheritdoc/>
        public int CountLights(Position3 center, double radius)
        {
            int n = 0;
            foreach (AiMarker m in AiMarker.All)
                if (m.Kind == AiMarkerKind.Light && AiMath.Dist(center, m.Position) <= radius) n++;
            return n;
        }

        /// <inheritdoc/>
        public bool TryFindLight(Position3 near, double radius, out Position3 light) =>
            Nearest(AiMarkerKind.Light, near, radius, null, null, out light);

        private static bool Snap(Position3 p, out Vector3 onMesh)
        {
            bool found = NavMesh.SamplePosition(p.ToUnity(), out NavMeshHit hit, SnapDistance, NavMesh.AllAreas);
            onMesh = hit.position;
            return found;
        }

        private static bool Inside(AiMarkerKind kind, Position3 point)
        {
            foreach (AiMarker m in AiMarker.All)
                if (m.Kind == kind && AiMath.Dist(m.Position, point) <= m.Radius) return true;
            return false;
        }

        private bool Nearest(AiMarkerKind kind, Position3 near, double maxDistance, Position3? avoid, Position3? mustSee, out Position3 result)
        {
            result = near;
            double best = double.MaxValue;
            foreach (AiMarker m in AiMarker.All)
            {
                if (m.Kind != kind) continue;
                double d = AiMath.Dist(near, m.Position);
                if (d > maxDistance || d >= best) continue;
                if (avoid.HasValue && AiMath.Dist(m.Position, avoid.Value) < 1.0) continue;
                if (mustSee.HasValue && !HasLineOfSight(m.Position, mustSee.Value)) continue;
                best = d;
                result = m.Position;
            }
            return best < double.MaxValue;
        }
    }

    /// <summary>What a level marker tells the AI.</summary>
    public enum AiMarkerKind { Cover, WallAnchor, Corner, Water, Light, Hazard }
}
