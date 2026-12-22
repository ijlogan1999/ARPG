using DrownedStar.Core.Entities;

namespace DrownedStar.Core.AI
{
    /// <summary>
    /// The world as a taunted or distracted agent sees it: "the player" is another target (a servitor or a totem).
    /// Every behaviour and attack then aims at that target without knowing about it.
    /// </summary>
    internal sealed class DecoyWorld : IAiWorld
    {
        private readonly IAiWorld _world;

        internal DecoyWorld(IAiWorld world, IEntity target) { _world = world; Target = target; }

        internal IEntity Target { get; }

        public Position3 PlayerPosition => Target.Position;
        public Position3 PlayerForward => _world.PlayerForward;
        public bool PlayerAlive => true;
        public bool PlayerDisabled => false;
        public SanityState PlayerSanityState => _world.PlayerSanityState;
        public bool HasLineOfSight(Position3 from, Position3 to) => _world.HasLineOfSight(from, to);
        public bool IsPathClear(Position3 from, Position3 to) => _world.IsPathClear(from, to);
        public bool HasPath(Position3 from, Position3 to) => _world.HasPath(from, to);
        public bool IsInWater(Position3 point) => _world.IsInWater(point);
        public bool TryFindWater(Position3 near, double maxDistance, out Position3 water) => _world.TryFindWater(near, maxDistance, out water);
        public bool TryFindCover(Position3 near, Position3 threat, double maxDistance, out Position3 cover) => _world.TryFindCover(near, threat, maxDistance, out cover);
        public bool TryFindWallAnchor(Position3 near, double maxDistance, Position3 avoid, out Position3 anchor) => _world.TryFindWallAnchor(near, maxDistance, avoid, out anchor);
        public bool TryFindCorner(Position3 near, double maxDistance, Position3 avoid, out Position3 corner) => _world.TryFindCorner(near, maxDistance, avoid, out corner);
        public int CountLights(Position3 center, double radius) => _world.CountLights(center, radius);
        public bool TryFindLight(Position3 near, double radius, out Position3 light) => _world.TryFindLight(near, radius, out light);
        public bool IsHazard(Position3 point) => _world.IsHazard(point);
    }
}
