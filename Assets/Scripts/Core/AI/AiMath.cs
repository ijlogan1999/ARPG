using System;
using DrownedStar.Core.Entities;

namespace DrownedStar.Core.AI
{
    /// <summary>Ground-plane (x, z) vector helpers over <see cref="Position3"/> for the AI layer.</summary>
    public static class AiMath
    {
        /// <summary>Ground distance.</summary>
        public static double Dist(Position3 a, Position3 b)
        {
            double dx = b.X - a.X, dz = b.Z - a.Z;
            return Math.Sqrt(dx * dx + dz * dz);
        }

        /// <summary>Unit ground direction from <paramref name="from"/> to <paramref name="to"/>; (0,0,1) when they coincide.</summary>
        public static Position3 Dir(Position3 from, Position3 to)
        {
            double dx = to.X - from.X, dz = to.Z - from.Z;
            double len = Math.Sqrt(dx * dx + dz * dz);
            return len < 1e-9 ? new Position3(0, 0, 1) : new Position3((float)(dx / len), 0, (float)(dz / len));
        }

        /// <summary><paramref name="p"/> + <paramref name="dir"/> × <paramref name="distance"/> (keeps p's height).</summary>
        public static Position3 Offset(Position3 p, Position3 dir, double distance) =>
            new Position3((float)(p.X + dir.X * distance), p.Y, (float)(p.Z + dir.Z * distance));

        /// <summary>Direction rotated by <paramref name="degrees"/> (counter-clockwise seen from above, x east, z north).</summary>
        public static Position3 Rotate(Position3 dir, double degrees)
        {
            double r = degrees * Math.PI / 180.0, c = Math.Cos(r), s = Math.Sin(r);
            return new Position3((float)(dir.X * c - dir.Z * s), 0, (float)(dir.X * s + dir.Z * c));
        }

        /// <summary>Perpendicular (rotated +90°).</summary>
        public static Position3 Perp(Position3 dir) => new Position3(-dir.Z, 0, dir.X);

        /// <summary>Ground dot product.</summary>
        public static double Dot(Position3 a, Position3 b) => a.X * b.X + a.Z * b.Z;

        /// <summary>Unsigned angle between two directions in degrees.</summary>
        public static double AngleBetween(Position3 a, Position3 b)
        {
            double la = Math.Sqrt(a.X * a.X + a.Z * a.Z), lb = Math.Sqrt(b.X * b.X + b.Z * b.Z);
            if (la < 1e-9 || lb < 1e-9) return 0;
            double c = Math.Max(-1, Math.Min(1, Dot(a, b) / (la * lb)));
            return Math.Acos(c) * 180.0 / Math.PI;
        }

        /// <summary>Moves <paramref name="from"/> toward <paramref name="to"/> by at most <paramref name="step"/> metres.</summary>
        public static Position3 MoveToward(Position3 from, Position3 to, double step)
        {
            double d = Dist(from, to);
            if (d <= step || d < 1e-9) return new Position3(to.X, from.Y, to.Z);
            return Offset(from, Dir(from, to), step);
        }

        /// <summary>Distance from <paramref name="p"/> to the segment <paramref name="a"/>–<paramref name="b"/>.</summary>
        public static double DistToSegment(Position3 p, Position3 a, Position3 b)
        {
            double abx = b.X - a.X, abz = b.Z - a.Z;
            double len2 = abx * abx + abz * abz;
            double t = len2 < 1e-12 ? 0 : Math.Max(0, Math.Min(1, ((p.X - a.X) * abx + (p.Z - a.Z) * abz) / len2));
            double cx = a.X + abx * t - p.X, cz = a.Z + abz * t - p.Z;
            return Math.Sqrt(cx * cx + cz * cz);
        }

        /// <summary>The point of segment a–b nearest to p (ground plane).</summary>
        public static Position3 NearestOnSegment(Position3 p, Position3 a, Position3 b)
        {
            double abx = b.X - a.X, abz = b.Z - a.Z, len2 = abx * abx + abz * abz;
            double t = len2 < 1e-12 ? 0 : Math.Max(0, Math.Min(1, ((p.X - a.X) * abx + (p.Z - a.Z) * abz) / len2));
            return new Position3((float)(a.X + abx * t), a.Y, (float)(a.Z + abz * t));
        }

        /// <summary>True when segments p1–p2 and q1–q2 intersect (ground plane).</summary>
        public static bool SegmentsIntersect(Position3 p1, Position3 p2, Position3 q1, Position3 q2)
        {
            double d1 = Cross(q1, q2, p1), d2 = Cross(q1, q2, p2), d3 = Cross(p1, p2, q1), d4 = Cross(p1, p2, q2);
            return ((d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0)) && ((d3 > 0 && d4 < 0) || (d3 < 0 && d4 > 0));
        }

        private static double Cross(Position3 a, Position3 b, Position3 c) => (b.X - a.X) * (c.Z - a.Z) - (b.Z - a.Z) * (c.X - a.X);
    }

    /// <summary>Point-in-area tests for <see cref="AttackShape"/> (headless resolution and Unity fallbacks).</summary>
    public static class TelegraphGeometry
    {
        /// <summary>
        /// True when <paramref name="point"/> is inside <paramref name="area"/> at impact (rings count their whole disc,
        /// sweeps use the final direction). Tells resolve as a circle of <c>Radius</c> (or 1.5 m) around the origin.
        /// </summary>
        public static bool Contains(in AttackShape area, Position3 point)
        {
            double d = AiMath.Dist(area.Origin, point);
            switch (area.Shape)
            {
                case TelegraphShape.Circle:
                    return d <= area.Radius;
                case TelegraphShape.Cone:
                {
                    if (d > area.Radius) return false;
                    if (d < 1e-6) return true;
                    return AiMath.AngleBetween(area.Direction, AiMath.Dir(area.Origin, point)) <= area.AngleDeg / 2.0 + 1e-6;
                }
                case TelegraphShape.Line:
                {
                    double along = (point.X - area.Origin.X) * area.Direction.X + (point.Z - area.Origin.Z) * area.Direction.Z;
                    if (along < 0 || along > area.Length) return false;
                    double across = Math.Abs((point.X - area.Origin.X) * -area.Direction.Z + (point.Z - area.Origin.Z) * area.Direction.X);
                    return across <= area.Width / 2.0;
                }
                case TelegraphShape.Ring:
                    return d <= area.Radius;
                case TelegraphShape.Band:
                    return d <= area.Length;
                case TelegraphShape.SafeRing:
                    return d <= area.Radius && (d < area.InnerRadius || d > area.InnerRadius + area.Thickness);
                case TelegraphShape.Tell:
                    if (area.Length > 0)
                    {
                        var line = area;
                        line.Shape = TelegraphShape.Line;
                        return Contains(line, point);
                    }
                    return d <= (area.Radius > 0 ? area.Radius : 1.5);
                default:
                    return false;
            }
        }
    }
}
