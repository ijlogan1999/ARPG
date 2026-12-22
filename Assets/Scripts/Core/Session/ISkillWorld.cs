using DrownedStar.Core.AI;
using DrownedStar.Core.Entities;

namespace DrownedStar.Core.Session
{
    /// <summary>What Rites need to know about the level: walls and walkable ground. Implemented with physics and NavMesh in Unity.</summary>
    public interface ISkillWorld
    {
        /// <summary>First wall on a ray along the ground plane; <paramref name="hitDistance"/> is only set when it returns true.</summary>
        bool TryHitWall(Position3 from, Position3 direction, double distance, out double hitDistance);

        /// <summary>The walkable point nearest to <paramref name="to"/> that a body standing at <paramref name="from"/> may be placed on.</summary>
        Position3 Walkable(Position3 from, Position3 to);
    }

    /// <summary>Engine-free world over a <see cref="SimpleAiWorld"/>: its walls and pillars stop Rites, all other ground is walkable.</summary>
    public sealed class SimpleSkillWorld : ISkillWorld
    {
        private const double Step = 0.1;
        private readonly SimpleAiWorld _world;

        /// <summary>Creates the world.</summary>
        public SimpleSkillWorld(SimpleAiWorld world) { _world = world; }

        /// <inheritdoc/>
        public bool TryHitWall(Position3 from, Position3 direction, double distance, out double hitDistance)
        {
            hitDistance = 0;
            if (_world.IsPathClear(from, AiMath.Offset(from, direction, distance))) return false;
            while (hitDistance + Step < distance && _world.IsPathClear(from, AiMath.Offset(from, direction, hitDistance + Step))) hitDistance += Step;
            return true;
        }

        /// <inheritdoc/>
        public Position3 Walkable(Position3 from, Position3 to) => to;
    }
}
