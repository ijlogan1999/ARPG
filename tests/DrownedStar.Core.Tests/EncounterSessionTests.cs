using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Session;
using DrownedStar.Core.World;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class EncounterSessionTests
    {
        private static GameDatabase Db => TestData.Db;

        private static (GameSession s, SimpleAiWorld w) In(string zone, int level = 12)
        {
            var w = new SimpleAiWorld();
            var s = new GameSession(Db, "zealot", level, 5, w);
            s.World.PlaceIn(zone);
            s.Director.ZoneId = zone;
            return (s, w);
        }

        private static void Stand((GameSession s, SimpleAiWorld w) g, Position3 at)
        {
            g.s.Player.SetPosition(at);
            g.w.PlayerPosition = at;
        }

        private static void Run(GameSession s, double seconds)
        {
            for (double t = 0; t < seconds; t += 0.05) { s.Director.Tick(0.05); s.TickSystems(0.05); }
        }

        [Fact]
        public void EveryBossOfTheActStandsAtItsPlaceAndStartsWhenThePlayerComes()
        {
            foreach (ZoneDef z in Db.Zones)
                foreach (ZoneBoss b in z.Bosses)
                {
                    var g = In(z.Id);
                    AiAgent boss = g.s.SpawnBoss(b);
                    Assert.Equal(Db.Enemies.Get(b.Enemy).MonsterLevel, boss.Monster.Level);
                    Assert.True(boss.Monster.Rarity >= MonsterRarity.Unique);
                    Stand(g, AiMath.Offset(boss.Position, new Position3(0, 0, -1), 60));
                    Run(g.s, 0.5);
                    Assert.Null(g.s.Boss);
                    Assert.Equal(0, g.s.BossSanityDrain());
                    Stand(g, AiMath.Offset(boss.Position, new Position3(0, 0, -1), 10));
                    Run(g.s, 0.5);
                    Assert.Same(boss, g.s.Boss);
                }
        }

        [Fact]
        public void ABossSpeaksItsOwnLinesOnly()
        {
            foreach ((string zone, bool talks) in new[] { ("z02b_lighthouse", false), ("z03_hollow_fields", true), ("z04_st_brine", true) })
            {
                var g = In(zone);
                var said = new List<string>();
                g.s.Spoken += (who, text) => said.Add(who);
                AiAgent boss = g.s.SpawnBoss(Db.Zones.Get(zone).Bosses[0]);
                Stand(g, AiMath.Offset(boss.Position, new Position3(0, 0, -1), 10));
                Run(g.s, 1);
                if (talks) Assert.Equal(new[] { boss.Monster.Enemy.Name }, said.Distinct()); else Assert.Empty(said);
            }
        }

        [Fact]
        public void DyingStartsTheFightAnew()
        {
            var g = In("z02b_lighthouse");
            AiAgent boss = g.s.SpawnBoss(Db.Zones.Get("z02b_lighthouse").Bosses[0]);
            Stand(g, AiMath.Offset(boss.Position, new Position3(0, 0, -1), 10));
            Run(g.s, 0.5);
            boss.Monster.ApplyDamage(new DamageResult { LifeLost = boss.Monster.Life.Max * 0.6 });
            Run(g.s, 1);
            Stand(g, new Position3(0, 0, 0));
            g.s.Player.ApplyDamage(new DamageResult { LifeLost = 1e6 });
            Assert.True(g.s.Respawn(true));
            Run(g.s, 0.1);
            AiAgent again = Assert.Single(g.s.Director.Agents, a => a.Monster.IsAlive && a.Profile.Enemy.Id == boss.Profile.Enemy.Id);
            Assert.NotSame(boss, again);
            Assert.Equal(again.Monster.Life.Max, again.Monster.Life.Current);
            Assert.Null(g.s.Boss);
        }

        [Fact]
        public void TheWayBackIsOpenAndStairsLeadToEachOther()
        {
            var g = In("z02_saltworks");
            Assert.True(g.s.World.IsExitOpen("z02_saltworks", "z00_marrow_harbor"));
            Assert.False(g.s.World.IsExitOpen("z02_saltworks", "z02b_lighthouse")); // its quest has not begun
            Assert.True(g.s.World.TryEnterZone("z00_marrow_harbor"));
            foreach (ZoneDef z in Db.Zones.Where(z => z.Stairs.Count > 0))
            {
                g = In(z.Id);
                Assert.Equal(2, z.Stairs.Count);
                Assert.Equal(ZoneMap.Place(z, z.Stairs[1].Submap, z.Stairs[1].PosM), g.s.OtherEnd(z.Stairs[0]));
                Assert.Equal(ZoneMap.Place(z, z.Stairs[0].Submap, z.Stairs[0].PosM), g.s.OtherEnd(z.Stairs[1]));
            }
        }

        [Theory]
        [InlineData(0)]
        [InlineData(1)]
        public void NellGivesTheRingWhenNamedAndFightsWhenNot(int answer)
        {
            var g = In("z02_saltworks");
            const string quest = "quest_s02_what_the_water_kept", ring = "qitem_nells_ring";
            Assert.Null(g.s.MeetingAt("z02_q01"));
            Quest(g.s, quest);
            QuestMeeting m = g.s.MeetingAt("z02_q01");
            Assert.NotNull(m);
            Assert.True(g.s.StartMeeting(m));
            g.s.Dialogue.Choose(answer);
            while (g.s.Dialogue.IsActive) g.s.Dialogue.Advance();
            var dropped = new List<string>();
            g.s.Bus.Subscribe<OnItemDropped>(e => dropped.Add(e.Item.DefinitionId));
            AiAgent nell = g.s.EndMeeting(m, new Position3(26, 0, 50), out bool handedOver);
            Assert.True(handedOver);
            if (answer == 0)
            {
                Assert.Null(nell);
                Assert.Equal(1, g.s.Items.Inventory.CountOf(ring));
                Assert.Null(g.s.MeetingAt("z02_q01"));
                return;
            }
            Assert.Equal("enemy_named_nell_greeley", nell.Profile.Enemy.Id);
            Kill(g.s, nell);
            Assert.Contains(ring, dropped);
            Assert.NotNull(g.s.MeetingAt("z02_q01")); // left on the ground: she can be met again
            dropped.Clear();
            Kill(g.s, g.s.EndMeeting(m, new Position3(26, 0, 50), out _));
            Assert.Contains(ring, dropped);
        }

        private static void Kill(GameSession s, AiAgent a)
        {
            var hit = new Hit { Damage = new DamageByType { Physical = a.Monster.Life.Max * 100 }, Source = s.Player };
            s.Combat.Pipeline.Resolve(hit, a.Monster);
            Assert.False(a.Monster.IsAlive);
        }

        // Finishes what a quest requires, then starts it.
        private static void Quest(GameSession s, string id)
        {
            QuestDef q = Db.Quests.Get(id);
            foreach (string before in q.RequiresComplete.Concat(q.RequiresActive))
            {
                if (s.Quests.GetState(before) == QuestState.Complete) continue;
                Quest(s, before);
                foreach (QuestObjective o in Db.Quests.Get(before).Objectives) s.Quests.CompleteObjective(o.Id);
                s.Quests.TryTurnIn(before);
            }
            s.Quests.TryStart(id);
            Assert.Equal(QuestState.Active, s.Quests.GetState(id));
        }
    }
}
