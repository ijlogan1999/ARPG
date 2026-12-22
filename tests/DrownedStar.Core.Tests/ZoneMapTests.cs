using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Rng;
using DrownedStar.Core.World;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class ZoneMapTests
    {
        private static GameDatabase Db => TestData.Db;

        // Every marker a player has to reach, with its submap, cell and position.
        private static IEnumerable<(string what, string submap, Cell cell, Vec2 pos)> Markers(ZoneDef z)
        {
            foreach (var m in z.Entrances) yield return ("entrance " + m.From, m.Submap, m.Cell, m.PosM);
            foreach (var m in z.Exits) yield return ("exit " + m.To, m.Submap, m.Cell, m.PosM);
            foreach (var m in z.Waypoints) yield return (m.Id, m.Submap, m.Cell, m.PosM);
            foreach (var m in z.Havens) yield return (m.Id, m.Submap, m.Cell, m.PosM);
            foreach (var m in z.FixedPacks) yield return (m.Id, m.Submap, m.Cell, m.PosM);
            foreach (var m in z.ElitePacks) yield return (m.Id, m.Submap, m.Cell, m.PosM);
            foreach (var m in z.Chests) yield return (m.Id, m.Submap, m.Cell, m.PosM);
            foreach (var m in z.Breakables) yield return (m.Id, m.Submap, m.Cell, m.PosM);
            foreach (var m in z.Lore) yield return (m.Id, m.Submap, m.Cell, m.PosM);
            foreach (var m in z.QuestMarkers) yield return (m.Id, m.Submap, m.Cell, m.PosM);
        }

        [Fact]
        public void MarkerPositionsMatchTheirCellsAndCanBeStoodOn()
        {
            foreach (ZoneDef z in Db.Zones)
                foreach (var m in Markers(z))
                {
                    int i = z.Submaps.FindIndex(s => s.Id == m.submap);
                    var map = new ZoneMap(Db, z, i);
                    Position3 at = ZoneMap.Place(z, m.submap, m.pos);
                    Assert.True(ZoneMap.Distance(at, map.Center(m.cell.Col, m.cell.Row)) < 0.01, z.Id + " " + m.what);
                    Assert.Equal((m.cell.Col, m.cell.Row), map.CellAt(at));
                    Assert.True(map.IsWalkable(m.cell.Col, m.cell.Row), z.Id + " " + m.what + " stands on '" + map.At(at) + "'");
                }
        }

        [Fact]
        public void EveryMarkerCanBeWalkedToFromTheFirstEntrance()
        {
            foreach (ZoneDef z in Db.Zones)
            {
                // Stairs link the submaps, so each submap is checked from its own entrance or stair.
                for (int i = 0; i < z.Submaps.Count; i++)
                {
                    var map = new ZoneMap(Db, z, i);
                    var seen = new HashSet<(int, int)>();
                    var open = new Queue<(int c, int r)>();
                    foreach (var e in z.Entrances.Where(e => e.Submap == map.Id).Select(e => e.Cell).Concat(z.Stairs.Where(s => s.Submap == map.Id).Select(s => s.Cell)))
                        if (seen.Add((e.Col, e.Row))) open.Enqueue((e.Col, e.Row));
                    while (open.Count > 0)
                    {
                        (int c, int r) = open.Dequeue();
                        foreach ((int dc, int dr) in new[] { (1, 0), (-1, 0), (0, 1), (0, -1) })
                            if (map.IsWalkable(c + dc, r + dr) && seen.Add((c + dc, r + dr))) open.Enqueue((c + dc, r + dr));
                    }
                    foreach (var m in Markers(z).Where(m => m.submap == map.Id))
                        Assert.True(seen.Contains((m.cell.Col, m.cell.Row)), z.Id + "/" + map.Id + " " + m.what + " is walled in");
                }
            }
        }

        [Fact]
        public void RandomPacksKeepTheirDistance()
        {
            foreach (ZoneDef z in Db.Zones.Where(z => z.RandomPacks.Count > 0))
            {
                var keep = new List<Position3>();
                foreach (var p in z.FixedPacks.Where(p => p.Small != true)) keep.Add(ZoneMap.Place(z, p.Submap, p.PosM));
                foreach (var w in z.Waypoints) keep.Add(ZoneMap.Place(z, w.Submap, w.PosM));
                var map = new ZoneMap(Db, z);
                List<Position3> spots = map.RandomPackSpots(z.RandomPacks.Count, keep, new Pcg32(7), z.FixedPacks.Where(p => p.Small == true).Select(p => ZoneMap.Place(z, p.Submap, p.PosM)).ToList());
                Assert.NotEmpty(spots);
                foreach (Position3 s in spots)
                {
                    Assert.True(ZoneMap.IsWalkable(map.At(s)));
                    Assert.All(keep, k => Assert.True(ZoneMap.Distance(k, s) >= ZoneMap.RandomPackClearance));
                }
            }
        }
    }
}
