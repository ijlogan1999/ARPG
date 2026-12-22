using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Session;
using DrownedStar.Core.Skills;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class GroundHazardTests
    {
        private static (GameSession s, SimpleAiWorld w) New(string cls = "gunfighter")
        {
            var w = new SimpleAiWorld();
            var s = new GameSession(TestData.Db, cls, 9, 5, w);
            s.World.PlaceIn("z03_hollow_fields");
            s.Director.ZoneId = "z03_hollow_fields";
            Stand((s, w), new Position3(0, 0, 0));
            return (s, w);
        }

        private static void Stand((GameSession s, SimpleAiWorld w) g, Position3 at)
        {
            g.s.Player.SetPosition(at);
            g.w.PlayerPosition = at;
        }

        private static void Run(GameSession s, double seconds)
        {
            for (double t = 0; t < seconds - 1e-9; t += 0.05) { s.Rites.Tick(0.05); s.Director.Tick(0.05); s.TickSystems(0.05); }
        }

        // A monster far away that only makes the hazard. Events emitted between ticks are seen by the next TickSystems.
        private static AiAgent Maker(GameSession s, string enemy) =>
            s.Director.Spawn(enemy, 9, MonsterRarity.Normal, new Position3(300, 0, 300));

        [Fact]
        public void BurningGroundBurnsOnlyWhoStandsInItAndGoesOut()
        {
            var g = New();
            AiAgent gunman = Maker(g.s, "enemy_congregation_gunman");
            Run(g.s, 0.05);
            gunman.Emit(new AiEvent { Kind = AiEventKind.Hazard, Id = "burning_ground", Text = "atk_gunman_bottle_bomb", Position = new Position3(0.5f, 0, 0), Value = 2.5, Duration = 4 });
            Run(g.s, 0.05);
            Assert.Single(g.s.Hazards);
            Run(g.s, 1);
            Assert.True(g.s.Combat.Ailments.Has(g.s.Player, AilmentType.Burn));
            Assert.True(g.s.Player.Life.Current < g.s.Player.Life.Max);
            Stand(g, new Position3(10, 0, 0));
            Run(g.s, 1);
            Assert.False(g.s.Combat.Ailments.Has(g.s.Player, AilmentType.Burn));
            Run(g.s, 3);
            Assert.Empty(g.s.Hazards);
        }

        [Fact]
        public void PuddlesSlowWithoutAddingUpAndTheSlowEndsOutside()
        {
            var g = New();
            AiAgent spitter = Maker(g.s, "enemy_brine_spitter");
            Run(g.s, 0.05);
            double speed = g.s.Player.MoveSpeed;
            for (int i = 0; i < 2; i++)
                spitter.Emit(new AiEvent { Kind = AiEventKind.Hazard, Id = "brine_puddle", Position = new Position3(0.5f, 0, 0), Value = 2, Duration = 3, SlowPct = 15 });
            Run(g.s, 0.05);
            Assert.Equal(speed * 0.85, g.s.Player.MoveSpeed, 6);
            Stand(g, new Position3(5, 0, 0));
            Run(g.s, 0.1);
            Assert.Equal(speed, g.s.Player.MoveSpeed, 6);
        }

        [Fact]
        public void AStripLiesAlongItsDirection()
        {
            var g = New();
            AiAgent maker = Maker(g.s, "enemy_brine_spitter");
            maker.Emit(new AiEvent { Kind = AiEventKind.Hazard, Id = "burning_trail", Position = new Position3(0.5f, 0, 0), Value = 6, HalfWidth = 1, Direction = new Position3(1, 0, 0), Duration = 5 });
            Run(g.s, 0.05);
            GroundHazard h = g.s.Hazards.Single();
            Assert.True(h.Contains(new Position3(5.5f, 0, 0.5f)));
            Assert.False(h.Contains(new Position3(0, 0, 3)));
        }

        [Fact]
        public void ShootingADrumHurtsJonasAndBurnsAwayGreyPatches()
        {
            var g = New();
            AiAgent boss = g.s.SpawnBoss(TestData.Db.Zones.Get("z03_hollow_fields").Bosses[0]);
            var jonas = (OrchardFatherBehaviour)boss.Behaviour;
            Position3 drum = AiMath.Offset(boss.Position, new Position3(0, 0, -1), 4);
            g.s.PlaceDrums(jonas, new[] { drum });
            Breakable thing = g.s.Breakables.Single();

            // Before the fight nothing happens.
            Assert.False(jonas.Encounter.Started);
            g.s.HitBreakables(drum, drum, 0);
            Assert.True(jonas.DrumReady(0));

            Stand(g, AiMath.Offset(boss.Position, new Position3(0, 0, -1), 14));
            g.s.PlayerForward = new Position3(0, 0, 1);
            Run(g.s, 0.3);
            Assert.True(jonas.Encounter.Started);
            double before = boss.Monster.Life.Current;
            SkillActivation shot = g.s.Skills.TryActivate(g.s.Skills.Panel.SlotOf(TestData.Db.Classes.Get("gunfighter").StartingRite), thing.Position);
            Assert.Equal(SkillUseResult.Ok, shot.Result);
            g.s.Rites.Execute(shot);
            Run(g.s, 0.5);
            Assert.False(jonas.DrumReady(0));
            Assert.True(boss.Monster.Life.Current <= before - boss.Monster.Life.Max * 0.04 + 1);
        }

        [Fact]
        public void GreyPatchesSlowAndVanishWithTheirMaker()
        {
            var g = New();
            AiAgent boss = g.s.SpawnBoss(TestData.Db.Zones.Get("z03_hollow_fields").Bosses[0]);
            boss.Emit(new AiEvent { Kind = AiEventKind.Hazard, Id = "grey_patch", Position = new Position3(0.5f, 0, 0), Value = 4, SlowPct = 20 });
            Run(g.s, 0.05);
            Run(g.s, 20);
            Assert.Single(g.s.Hazards);
            boss.Despawn("test");
            Run(g.s, 0.1);
            Assert.Empty(g.s.Hazards);
        }

        [Fact]
        public void SaltBarrelsBreakOnceDuringTheFightAndTheirSaltSlowsHelpers()
        {
            var g = New();
            g.s.World.PlaceIn("z04_st_brine");
            AiAgent boss = g.s.SpawnBoss(TestData.Db.Zones.Get("z04_st_brine").Bosses[0]);
            var deacon = (LanternDeaconBehaviour)boss.Behaviour;
            Position3 niche = AiMath.Offset(boss.Position, new Position3(1, 0, 0), 12), barrel = AiMath.Offset(boss.Position, new Position3(0, 0, 1), 12);
            deacon.Encounter.Waves.Spots["niche"] = new[] { niche };
            int broken = 0;
            g.s.PlaceSaltBarrels(deacon, new[] { barrel }, i => broken++);
            g.s.HitBreakables(barrel, barrel, 0);
            Assert.Equal(0, broken); // not before the fight

            Stand(g, AiMath.Offset(boss.Position, new Position3(0, 0, -1), 14));
            Run(g.s, 0.3);
            Assert.True(deacon.Encounter.Started);
            AiAgent hearer = g.s.Director.Agents.First(a => a.Options.Tag == "niche");
            Assert.True(AiMath.Dist(hearer.Position, niche) < 0.5);

            AiAgent gutter = g.s.Director.Spawn("enemy_gill_gutter", 11, MonsterRarity.Normal, barrel);
            double free = gutter.MoveSpeedMultiplier;
            g.s.HitBreakables(barrel, barrel, 0);
            g.s.HitBreakables(barrel, barrel, 0);
            Assert.Equal(1, broken);
            Run(g.s, 0.05);
            Assert.Equal(free - 0.5, gutter.MoveSpeedMultiplier, 6);
            Run(g.s, 5);
            Assert.Equal(free, gutter.MoveSpeedMultiplier, 6);
        }

        [Fact]
        public void TheTideDoorIsLockedWithoutTheSextonsKey()
        {
            var g = New();
            var stairs = TestData.Db.Zones.Get("z04_st_brine").Stairs;
            Assert.False(g.s.IsStairOpen(stairs.First(x => x.Dir == "down")));
            Assert.True(g.s.IsStairOpen(stairs.First(x => x.Dir == "up")));
            g.s.Quests.SetFlag("flag_has_sexton_key");
            Assert.True(g.s.IsStairOpen(stairs.First(x => x.Dir == "down")));
        }
    
        [Fact]
        public void AClosedRatCrackKeepsTheRestInsideAndGivesXpOnce()
        {
            var g = New();
            PackPlan plan = g.s.Director.Packs.Plan("pk_rat_crack", "z03_hollow_fields", 9, 0, 0, new Core.Rng.Pcg32(1, 1));
            var at = new Position3(0, 0, 10);
            AiPack pack = g.s.Director.SpawnPack(plan, at);
            int hits = 0, closed = 0;
            g.s.PlaceRatCrack(pack, at, done => { hits++; if (done) closed++; });
            Run(g.s, 0.3);
            Assert.True(pack.InCrack < plan.Members.Count, "some came out");
            int inside = pack.InCrack;
            Assert.True(inside > 0);
            long xp = g.s.Progression.TotalXp;
            for (int i = 0; i < 5; i++) g.s.HitBreakables(at, at, 0.2); // one shot touches it for several frames
            Assert.Equal(1, hits);
            g.s.HitBreakables(new Position3(0, 0, 0), new Position3(0, 0, 5), 0.2); // passes in front of it
            for (int i = 0; i < 4; i++) { Run(g.s, 0.25); g.s.HitBreakables(at, at, 0.2); }
            Assert.Equal(1, closed);
            Assert.Equal((int)TestData.Db.Constants.Hazards.RatCrackHits, hits);
            Assert.True(pack.SpawnerDestroyed);
            Assert.Equal(0, pack.InCrack);
            Assert.Empty(g.s.Cracks);
            Assert.True(g.s.Progression.TotalXp > xp);
            int alive = pack.AliveCount;
            Assert.InRange(alive, 1, plan.Members.Count - 1);
            Run(g.s, 5);
            Assert.True(pack.AliveCount <= alive, "nobody comes out of a closed crack");
        }
    }
}
