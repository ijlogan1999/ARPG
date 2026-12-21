using System.Collections.Generic;
using DrownedStar.Core.Entities;

namespace DrownedStar.Core.AI
{
    /// <summary>
    /// Engine facts the AI reads. Implemented by the Unity layer (NavMesh, physics raycasts, the level's marker
    /// registries: cover nodes, wall anchors, corner anchors, water cells, light sources); <see cref="SimpleAiWorld"/>
    /// is the engine-free implementation for tests and tools. Calls must be cheap: agents query every tick.
    /// </summary>
    public interface IAiWorld
    {
        /// <summary>Player position.</summary>
        Position3 PlayerPosition { get; }
        /// <summary>Player facing (unit, ground plane).</summary>
        Position3 PlayerForward { get; }
        /// <summary>False while the player is dead or not in the level.</summary>
        bool PlayerAlive { get; }
        /// <summary>True while the player is knocked down, rooted or held (Lath-Crawler Pin).</summary>
        bool PlayerDisabled { get; }
        /// <summary>Player sanity state (Unseen presence and fade).</summary>
        SanityState PlayerSanityState { get; }
        /// <summary>True when nothing that blocks sight/projectiles lies between the points (walls, pillars, cover).</summary>
        bool HasLineOfSight(Position3 from, Position3 to);
        /// <summary>True when a straight walk/charge between the points is unobstructed.</summary>
        bool IsPathClear(Position3 from, Position3 to);
        /// <summary>True when the navmesh connects the points.</summary>
        bool HasPath(Position3 from, Position3 to);
        /// <summary>True when the point is in water or a puddle.</summary>
        bool IsInWater(Position3 point);
        /// <summary>Nearest water cell within <paramref name="maxDistance"/>.</summary>
        bool TryFindWater(Position3 near, double maxDistance, out Position3 water);
        /// <summary>Nearest cover node within <paramref name="maxDistance"/> of <paramref name="near"/> that still sees <paramref name="threat"/>.</summary>
        bool TryFindCover(Position3 near, Position3 threat, double maxDistance, out Position3 cover);
        /// <summary>A wall anchor within <paramref name="maxDistance"/>, other than one at <paramref name="avoid"/>.</summary>
        bool TryFindWallAnchor(Position3 near, double maxDistance, Position3 avoid, out Position3 anchor);
        /// <summary>A sharp corner anchor within <paramref name="maxDistance"/>, other than one at <paramref name="avoid"/>.</summary>
        bool TryFindCorner(Position3 near, double maxDistance, Position3 avoid, out Position3 corner);
        /// <summary>Number of player-lit lights within the radius.</summary>
        int CountLights(Position3 center, double radius);
        /// <summary>Nearest lit light within the radius.</summary>
        bool TryFindLight(Position3 near, double radius, out Position3 light);
        /// <summary>True when the point is hazardous ground the AI avoids (burning, eldritch, salt).</summary>
        bool IsHazard(Position3 point);
    }

    /// <summary>
    /// A simple 2D test world: circular obstacles (pillars, block sight and paths), wall segments, water circles,
    /// hazard circles and marker lists. The player is a settable point. Engine-free; used by tests and the headless
    /// <see cref="AiCombatHarness"/>.
    /// </summary>
    public sealed class SimpleAiWorld : IAiWorld
    {
        /// <summary>A circle on the ground plane.</summary>
        public struct Circle
        {
            /// <summary>Centre.</summary>
            public Position3 Center;
            /// <summary>Radius.</summary>
            public double Radius;
            /// <summary>Creates a circle.</summary>
            public Circle(Position3 center, double radius) { Center = center; Radius = radius; }
        }

        /// <summary>A wall segment.</summary>
        public struct Segment
        {
            /// <summary>Start.</summary>
            public Position3 A;
            /// <summary>End.</summary>
            public Position3 B;
            /// <summary>Creates a segment.</summary>
            public Segment(Position3 a, Position3 b) { A = a; B = b; }
        }

        /// <inheritdoc/>
        public Position3 PlayerPosition { get; set; }
        /// <inheritdoc/>
        public Position3 PlayerForward { get; set; } = new Position3(0, 0, 1);
        /// <inheritdoc/>
        public bool PlayerAlive { get; set; } = true;
        /// <inheritdoc/>
        public bool PlayerDisabled { get; set; }
        /// <inheritdoc/>
        public SanityState PlayerSanityState { get; set; } = SanityState.Lucid;

        /// <summary>Pillars/rocks: block sight and paths.</summary>
        public readonly List<Circle> Obstacles = new List<Circle>();
        /// <summary>Walls: block sight and paths.</summary>
        public readonly List<Segment> Walls = new List<Segment>();
        /// <summary>Water and puddles.</summary>
        public readonly List<Circle> Water = new List<Circle>();
        /// <summary>Hazardous ground.</summary>
        public readonly List<Circle> Hazards = new List<Circle>();
        /// <summary>Cover nodes.</summary>
        public readonly List<Position3> CoverPoints = new List<Position3>();
        /// <summary>Wall anchors (Lath-Crawler).</summary>
        public readonly List<Position3> WallAnchors = new List<Position3>();
        /// <summary>Corner anchors (Angle-Whelp).</summary>
        public readonly List<Position3> Corners = new List<Position3>();
        /// <summary>Lit player lights (lamps, braziers, fire effects).</summary>
        public readonly List<Position3> Lights = new List<Position3>();

        /// <inheritdoc/>
        public bool HasLineOfSight(Position3 from, Position3 to) => !Blocked(from, to);

        /// <inheritdoc/>
        public bool IsPathClear(Position3 from, Position3 to) => !Blocked(from, to);

        /// <inheritdoc/>
        public bool HasPath(Position3 from, Position3 to) => true;

        /// <inheritdoc/>
        public bool IsInWater(Position3 point) => InAny(Water, point);

        /// <summary>True when the point lies on hazardous ground.</summary>
        public bool IsHazard(Position3 point) => InAny(Hazards, point);

        /// <inheritdoc/>
        public bool TryFindWater(Position3 near, double maxDistance, out Position3 water)
        {
            water = near;
            double best = double.MaxValue;
            bool found = false;
            foreach (Circle c in Water)
            {
                double d = AiMath.Dist(near, c.Center);
                if (d <= maxDistance && d < best) { best = d; water = c.Center; found = true; }
            }
            return found;
        }

        /// <inheritdoc/>
        public bool TryFindCover(Position3 near, Position3 threat, double maxDistance, out Position3 cover) =>
            Nearest(CoverPoints, near, maxDistance, near, false, out cover, threat, true);

        /// <inheritdoc/>
        public bool TryFindWallAnchor(Position3 near, double maxDistance, Position3 avoid, out Position3 anchor) =>
            Nearest(WallAnchors, near, maxDistance, avoid, true, out anchor, default, false);

        /// <inheritdoc/>
        public bool TryFindCorner(Position3 near, double maxDistance, Position3 avoid, out Position3 corner) =>
            Nearest(Corners, near, maxDistance, avoid, true, out corner, default, false);

        /// <inheritdoc/>
        public int CountLights(Position3 center, double radius)
        {
            int n = 0;
            foreach (Position3 l in Lights) if (AiMath.Dist(center, l) <= radius) n++;
            return n;
        }

        /// <inheritdoc/>
        public bool TryFindLight(Position3 near, double radius, out Position3 light) =>
            Nearest(Lights, near, radius, near, false, out light, default, false);

        private bool Nearest(List<Position3> list, Position3 near, double maxDistance, Position3 avoid, bool useAvoid,
            out Position3 result, Position3 sightTo, bool needSight)
        {
            result = near;
            double best = double.MaxValue;
            bool found = false;
            foreach (Position3 p in list)
            {
                double d = AiMath.Dist(near, p);
                if (d > maxDistance || d >= best) continue;
                if (useAvoid && AiMath.Dist(p, avoid) < 1.0) continue;
                if (needSight && !HasLineOfSight(p, sightTo)) continue;
                best = d; result = p; found = true;
            }
            return found;
        }

        private static bool InAny(List<Circle> list, Position3 p)
        {
            foreach (Circle c in list) if (AiMath.Dist(c.Center, p) <= c.Radius) return true;
            return false;
        }

        private bool Blocked(Position3 from, Position3 to)
        {
            foreach (Circle c in Obstacles)
                if (AiMath.DistToSegment(c.Center, from, to) < c.Radius && AiMath.Dist(c.Center, from) > c.Radius && AiMath.Dist(c.Center, to) > c.Radius)
                    return true;
            foreach (Segment w in Walls)
                if (AiMath.SegmentsIntersect(from, to, w.A, w.B)) return true;
            return false;
        }
    }
}
