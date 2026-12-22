using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Rng;

namespace DrownedStar.Core.World
{
    /// <summary>One submap of a zone as a grid (zones.json <c>layout_ascii</c>): what each cell is and where it lies in the scene.</summary>
    public sealed class ZoneMap
    {
        /// <summary>Metres between the origins of two submaps of one zone in the scene.</summary>
        public const float SubmapSpacing = 400;
        /// <summary>Least distance of a random pack from fixed packs, havens, waypoints and entrances (LEVELS 4).</summary>
        public const double RandomPackClearance = 20;
        /// <summary>Least distance of a random pack from a small fixed pack.</summary>
        public const double SmallPackClearance = 12;

        private readonly IReadOnlyList<string> _rows;

        /// <summary>Reads submap <paramref name="index"/> of a zone.</summary>
        public ZoneMap(GameDatabase db, ZoneDef zone, int index = 0)
        {
            if (db == null) throw new ArgumentNullException(nameof(db));
            Zone = zone ?? throw new ArgumentNullException(nameof(zone));
            Id = zone.Submaps[index].Id;
            _rows = zone.Submaps[index].LayoutAscii;
            CellSize = (float)zone.Submaps[index].CellM;
            OffsetZ = index * SubmapSpacing;
            Height = _rows.Count;
            foreach (string r in _rows) Width = Math.Max(Width, r.Length);
        }

        /// <summary>The zone.</summary>
        public ZoneDef Zone { get; }
        /// <summary>Submap id.</summary>
        public string Id { get; }
        /// <summary>Cell edge in metres.</summary>
        public float CellSize { get; }
        /// <summary>Scene z of the submap's south edge.</summary>
        public float OffsetZ { get; }
        /// <summary>Columns.</summary>
        public int Width { get; }
        /// <summary>Rows.</summary>
        public int Height { get; }

        /// <summary>Symbol of a cell; out of bounds is impassable.</summary>
        public char this[int column, int row] =>
            row < 0 || row >= Height || column < 0 || column >= _rows[row].Length ? '#' : _rows[row][column];

        /// <summary>True for symbols one can stand on.</summary>
        public static bool IsWalkable(char c) => " #~ToR".IndexOf(c) < 0;
        /// <summary>True when the cell can be stood on.</summary>
        public bool IsWalkable(int column, int row) => IsWalkable(this[column, row]);
        /// <summary>True for symbols that stop sight and projectiles; deep water stops only feet.</summary>
        public static bool BlocksSight(char c) => c != '~' && !IsWalkable(c);

        /// <summary>Scene position of a cell's centre (x east, z north).</summary>
        public Position3 Center(int column, int row) =>
            new Position3((column + 0.5f) * CellSize, 0, OffsetZ + (Height - row - 0.5f) * CellSize);

        /// <summary>Scene position of a marker (zones.json <c>submap</c> + <c>pos_m</c>).</summary>
        /// <exception cref="KeyNotFoundException">The zone has no such submap.</exception>
        public static Position3 Place(ZoneDef zone, string submapId, Vec2 pos)
        {
            for (int i = 0; i < zone.Submaps.Count; i++)
                if (zone.Submaps[i].Id == submapId) return new Position3((float)pos.X, 0, (float)pos.Z + i * SubmapSpacing);
            throw new KeyNotFoundException("Zone '" + zone.Id + "' has no submap '" + submapId + "'.");
        }

        /// <summary>Cell under a scene position.</summary>
        public (int column, int row) CellAt(Position3 p) =>
            ((int)Math.Floor(p.X / CellSize), Height - 1 - (int)Math.Floor((p.Z - OffsetZ) / CellSize));

        /// <summary>Symbol under a scene position.</summary>
        public char At(Position3 p)
        {
            (int c, int r) = CellAt(p);
            return this[c, r];
        }

        /// <summary>
        /// Cells for the zone's random packs, all different: walkable, with walkable neighbours, and far
        /// from every point in <paramref name="keepClear"/>. Returns fewer when the map has no room.
        /// </summary>
        public List<Position3> RandomPackSpots(int count, IReadOnlyList<Position3> keepClear, IRandom rng, IReadOnlyList<Position3> small = null)
        {
            var free = new List<Position3>();
            for (int r = 0; r < Height; r++)
                for (int c = 0; c < Width; c++)
                    if (HasRoom(c, r) && Far(Center(c, r), keepClear, RandomPackClearance) && (small == null || Far(Center(c, r), small, SmallPackClearance))) free.Add(Center(c, r));
            var spots = new List<Position3>();
            while (spots.Count < count && free.Count > 0)
            {
                Position3 pick = free[rng.NextInt(0, free.Count)];
                spots.Add(pick);
                free.RemoveAll(p => Distance(p, pick) < RandomPackClearance / 2);
            }
            return spots;
        }

        /// <summary>Cells with room around them that can be walked to from <paramref name="center"/> without going further away than <paramref name="reach"/>.</summary>
        public List<Position3> RoamSpots(Position3 center, double reach)
        {
            var spots = new List<Position3>();
            var seen = new HashSet<(int, int)>();
            var open = new Queue<(int c, int r)>();
            open.Enqueue(CellAt(center));
            seen.Add(CellAt(center));
            while (open.Count > 0)
            {
                (int c, int r) = open.Dequeue();
                if (!IsWalkable(c, r) || Distance(Center(c, r), center) > reach) continue;
                if (HasRoom(c, r)) spots.Add(Center(c, r));
                foreach ((int dc, int dr) in new[] { (1, 0), (-1, 0), (0, 1), (0, -1) }) if (seen.Add((c + dc, r + dr))) open.Enqueue((c + dc, r + dr));
            }
            return spots;
        }

        private bool HasRoom(int column, int row)
        {
            for (int r = row - 1; r <= row + 1; r++)
                for (int c = column - 1; c <= column + 1; c++)
                    if (!IsWalkable(c, r)) return false;
            return true;
        }

        private static bool Far(Position3 p, IReadOnlyList<Position3> points, double distance)
        {
            foreach (Position3 q in points) if (Distance(p, q) < distance) return false;
            return true;
        }

        /// <summary>Distance on the ground plane.</summary>
        public static double Distance(Position3 a, Position3 b) => Math.Sqrt((a.X - b.X) * (a.X - b.X) + (a.Z - b.Z) * (a.Z - b.Z));
    }
}
