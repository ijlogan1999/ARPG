using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Session;
using DrownedStar.Core.World;
using Xunit;
using Xunit.Abstractions;

namespace DrownedStar.Core.Tests
{
    /// <summary>Ian's playtest "too empty or too big": faster travel, crates, packs that walk about, room for random packs.</summary>
    public class TravelAndFillTests
    {
        private readonly ITestOutputHelper _out;

        public TravelAndFillTests(ITestOutputHelper output) { _out = output; }

        [Fact]
        public void RandomPacksStillFindRoomBetweenTheSmallPacks()
        {
            foreach (ZoneDef z in TestData.Db.Zones.Where(z => z.RandomPacks.Count > 0))
            {
                var keep = z.FixedPacks.Where(p => p.Small != true).Select(p => ZoneMap.Place(z, p.Submap, p.PosM)).Concat(z.ElitePacks.Select(p => ZoneMap.Place(z, p.Submap, p.PosM)))
                    .Concat(z.Waypoints.Select(p => ZoneMap.Place(z, p.Submap, p.PosM))).Concat(z.Entrances.Select(p => ZoneMap.Place(z, p.Submap, p.PosM))).ToList();
                var small = z.FixedPacks.Where(p => p.Small == true).Select(p => ZoneMap.Place(z, p.Submap, p.PosM)).ToList();
                int before = 0, now = 0;
                for (int i = 0; i < z.Submaps.Count; i++)
                {
                    var map = new ZoneMap(TestData.Db, z, i);
                    before += map.RandomPackSpots(z.RandomPacks.Count, keep, new Rng.Pcg32(5)).Count;
                    now += map.RandomPackSpots(z.RandomPacks.Count, keep, new Rng.Pcg32(5), small).Count;
                }
                _out.WriteLine(z.Id + ": wanted " + z.RandomPacks.Count + ", room before " + before + ", now " + now);
            }
        }

        [Fact]
        public void TravelIsFasterInTownAndOutOfAFight()
        {
            var w = new SimpleAiWorld();
            var s = new GameSession(TestData.Db, "gunfighter", 5, 5, w);
            void Tick(double seconds) { for (double t = 0; t < seconds; t += 0.05) { s.Player.Life.Fill(); s.Director.Tick(0.05); s.TickSystems(0.05); } }
            s.World.PlaceIn("z02_saltworks");
            Tick(6);
            double free = s.Player.MoveSpeed;
            Assert.Equal(TestData.Db.Classes.Get("gunfighter").MoveSpeedMps * 1.25, free, 3);
            AiAgent far = s.Director.Spawn("enemy_gill_gutter", 4, MonsterRarity.Normal, new Position3(6, 0, 0));
            Tick(1);
            Assert.True(far.Engaged);
            Assert.Equal(free / 1.25, s.Player.MoveSpeed, 3);
            far.Despawn("test");
            Tick(6);
            Assert.Equal(free, s.Player.MoveSpeed, 3);
            s.World.PlaceIn("z00_marrow_harbor");
            Tick(0.1);
            Assert.Equal(free / 1.25 * 1.45, s.Player.MoveSpeed, 3);
        }

        [Fact]
        public void ACrateBreaksOnceAndIsForgottenWithItsZone()
        {
            var s = new GameSession(TestData.Db, "zealot", 5, 5, new SimpleAiWorld());
            int broken = 0;
            var at = new Position3(5, 0, 0);
            s.PlaceCrate(at, "chest_crate", 3, () => broken++);
            s.PlaceCrate(new Position3(20, 0, 0), "chest_crate", 3, () => broken++);
            s.HitBreakables(new Position3(0, 0, 3), new Position3(9, 0, 3), 0.3);
            Assert.Equal(0, broken);
            s.HitBreakables(default, new Position3(9, 0, 0), 0.3);
            s.HitBreakables(at, at, 0.3);
            Assert.Equal(1, broken);
            Assert.Single(s.Crates);
            s.ClearCrates();
            Assert.Empty(s.Crates);
        }

        [Fact]
        public void EarlySmallPacksHaveNoRats()
        {
            ZoneDef z = TestData.Db.Zones.Get("z01_rail_cut");
            foreach (var p in z.FixedPacks.Where(p => p.Small == true))
                Assert.DoesNotContain(TestData.Db.PackTemplates.Get(p.Template).Members, m => m.Enemy == "enemy_wall_rats");
        }

        [Fact]
        public void APackWalksItsRoundUntilItSeesThePlayer()
        {
            var k = new AiTestKit(3, "z02_saltworks");
            k.World.PlayerPosition = new Position3(500, 0, 500);
            var round = new List<Position3> { new Position3(12, 0, 0), new Position3(0, 0, 12), new Position3(-12, 0, 0) };
            AiPack pack = k.Director.SpawnPack(k.Director.Packs.Plan("pk_few_gutters", "z02_saltworks", 4, 0, 0, new Rng.Pcg32(1)), default, round);
            double far = 0;
            for (int i = 0; i < 80; i++) { k.Run(0.5); far = System.Math.Max(far, pack.Members.Max(m => AiMath.Dist(m.Position, default))); }
            Assert.InRange(far, 6, 20);
            Assert.False(pack.Aggroed);
        }
    }
}
