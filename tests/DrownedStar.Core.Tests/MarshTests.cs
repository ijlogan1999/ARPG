using System;
using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Save;
using DrownedStar.Core.Session;
using DrownedStar.Core.World;
using Xunit;

namespace DrownedStar.Core.Tests
{
    /// <summary>The Tide Marsh: the water, the sleepwalkers, the ferryman, and characters from before it existed.</summary>
    public class MarshTests
    {
        private static readonly GameDatabase Db = TestData.Db;
        private static ZoneDef Zone => Db.Zones.Get(GameSession.MarshZone);
        private static readonly Position3 Far = At(1, 8);

        private static Position3 At(int column, int row) => new ZoneMap(Db, Zone).Center(column, row);

        private static GameSession New(Position3? at = null)
        {
            var s = new GameSession(Db, "gunfighter", 3, 5, new SimpleAiWorld());
            s.World.PlaceIn(GameSession.MarshZone);
            s.Player.SetPosition(at ?? Far);
            s.TickSystems(0.01);
            return s;
        }

        private static void Run(GameSession s, double seconds) { for (double t = 0; t < seconds; t += 0.05) s.TickSystems(0.05); }
        private static Sleepwalker Who(GameSession s, string npc) => s.Sleepwalkers.First(w => w.Data.Npc == npc);

        [Fact]
        public void TheTideComesAndGoesAndTheBoardsStayDry()
        {
            GameSession s = New(At(4, 12)); // open mud
            var said = new List<string>();
            s.Spoken += (who, text) => said.Add(text);
            double dry = s.Player.MoveSpeed;
            Run(s, Zone.Tide.LowS - 1);
            Assert.Equal(0, s.TideShare);
            Assert.False(s.InTide);
            Run(s, Zone.Tide.TurnS + 2);
            Assert.Equal(1, s.TideShare);
            Assert.True(s.InTide);
            Assert.Equal(dry * 0.7, s.Player.MoveSpeed, 6);
            Assert.Equal(15, s.Player.Stats.Get("lightning_damage_taken_pct"), 6);
            Assert.Contains(Zone.Tide.Warning, said);

            s.Player.SetPosition(At(8, 8)); // the boards
            Run(s, 0.1);
            Assert.False(s.InTide);
            Assert.Equal(dry, s.Player.MoveSpeed, 6);
            s.Player.SetPosition(At(4, 12));
            Run(s, Zone.Tide.HighS + Zone.Tide.TurnS);
            Assert.Equal(0, s.TideShare);
            Assert.Equal(dry, s.Player.MoveSpeed, 6);
            Assert.Equal(0, s.Player.Stats.Get("lightning_damage_taken_pct"), 6);
        }

        [Fact]
        public void TheWholeWayAcrossIsDry()
        {
            var map = new ZoneMap(Db, Zone);
            Assert.NotNull(PathTo(map, (1, 8), (75, 8), (c, r) => Zone.Tide.DrySymbols.IndexOf(map[c, r]) >= 0));
        }

        [Fact]
        public void AReachedSleepwalkerWakesGoesHomeAndIsNotThereAgain()
        {
            GameSession s = New();
            Sleepwalker tuck = Who(s, "npc_orrin_tuck");
            var said = new List<string>();
            s.Spoken += (who, text) => said.Add(who + ": " + text);
            s.Player.SetPosition(At(10, 8));
            Run(s, 3);
            Assert.Equal(SleepwalkerState.Walking, tuck.State);
            double walked = tuck.Walked, xp = s.Progression.TotalXp;
            Assert.True(walked > 3);
            s.Player.SetPosition(tuck.Position);
            Run(s, 0.1);
            Assert.Equal(SleepwalkerState.Woken, tuck.State);
            Assert.True(s.Quests.HasFlag("flag_woke_tuck"));
            Assert.True(s.Progression.TotalXp > xp);
            Assert.Contains(said, t => t.StartsWith("Orrin Tuck: "));
            Run(s, 5);
            Assert.True(tuck.IsHome);

            s.World.PlaceIn("z00_marrow_harbor");
            s.TickSystems(0.05);
            Assert.Empty(s.Sleepwalkers);
            s.World.PlaceIn(GameSession.MarshZone);
            s.TickSystems(0.05);
            Assert.DoesNotContain(s.Sleepwalkers, w => w.Data.Npc == "npc_orrin_tuck");
            Assert.Equal(6, s.Sleepwalkers.Count);
        }

        [Fact]
        public void WhoReachesTheSeaIsLostUntilTheNextVisit()
        {
            GameSession s = New(At(10, 8));
            Sleepwalker tuck = Who(s, "npc_orrin_tuck");
            double sanity = s.Player.SanitySystem.Value;
            int told = 0;
            s.SleepwalkerChanged += w => told++;
            for (int i = 0; i < 1200 && tuck.State != SleepwalkerState.Lost; i++) s.TickSystems(0.05);
            Assert.Equal(SleepwalkerState.Lost, tuck.State);
            Assert.Equal(1, told);
            Assert.True(s.Player.SanitySystem.Value < sanity);
            Assert.False(s.Quests.HasFlag("flag_woke_tuck"));
            s.World.PlaceIn("z01_rail_cut");
            s.TickSystems(0.05);
            s.World.PlaceIn(GameSession.MarshZone);
            s.Player.SetPosition(Far);
            s.TickSystems(0.05);
            Assert.True(Who(s, "npc_orrin_tuck").Walked < 1, "back at the start of the way");
        }

        // Out of a fight and at a run, straight there, dry ground: the best anybody can do on foot.
        [Theory]
        [InlineData("npc_caleb_stroud", "npc_nan_purdy", true)]
        [InlineData("npc_amory_finch", "npc_edith_sayle", false)]
        [InlineData("npc_edith_sayle", "npc_amory_finch", false)]
        public void OnePairCanBothBeReachedAndTheOtherCannot(string first, string second, bool both)
        {
            GameSession s = New();
            string trigger = both ? "npc_caleb_stroud" : "npc_amory_finch";
            (int c, int r) at = both ? (24, 13) : (45, 15);
            var map = new ZoneMap(Db, Zone);
            s.Player.SetPosition(At(at.c, at.r));
            const double step = 0.05;
            void Go(Func<Position3> to, Func<bool> until)
            {
                for (double t = 0; t < 60 && !until(); t += step)
                {
                    List<(int c, int r)> way = PathTo(map, map.CellAt(s.Player.Position), map.CellAt(to()), map.IsWalkable);
                    Position3 next = way == null || way.Count < 2 ? to() : map.Center(way[1].c, way[1].r);
                    Position3 from = s.Player.Position;
                    double d = AiMath.Dist(from, next), m = Math.Min(d, s.Player.MoveSpeed * step);
                    if (d > 1e-6) s.Player.SetPosition(AiMath.Offset(from, AiMath.Dir(from, next), m));
                    s.TickSystems(step);
                }
            }
            Go(() => Who(s, trigger).Position, () => Who(s, trigger).State != SleepwalkerState.Waiting);
            foreach (string npc in new[] { first, second }) Go(() => Who(s, npc).Position, () => Who(s, npc).State != SleepwalkerState.Walking);
            Assert.Equal(both ? 2 : 1, new[] { first, second }.Count(n => Who(s, n).State == SleepwalkerState.Woken));
        }

        [Fact]
        public void TheFerrymanLeadsAndWaits()
        {
            GameSession s = New(At(55, 12));
            Sleepwalker enoch = Who(s, "npc_enoch_gage");
            Run(s, 2);
            Assert.Equal(SleepwalkerState.Waiting, enoch.State);
            Assert.False(s.Quests.HasFlag(GameSession.FerrymanFlag), "standing beside a guide does not wake him");
            s.Quests.SetFlag(GameSession.FerrymanFlag);
            Run(s, 20);
            Assert.Equal(SleepwalkerState.Guiding, enoch.State);
            Assert.False(enoch.Arrived);
            Assert.InRange(AiMath.Dist(s.Player.Position, enoch.Position), 11, 13);
            for (int i = 0; i < 100 && !enoch.Arrived; i++) { s.Player.SetPosition(enoch.Position); Run(s, 0.5); }
            Assert.True(enoch.Arrived);
            Assert.InRange(AiMath.Dist(enoch.Position, At(75, 8)), 0, 6);
        }

        [Fact]
        public void EveryoneWhoWalksHasAPlaceInTownAndSomethingToSay()
        {
            GameSession s = New();
            ZoneDef town = Db.Zones.Get("z00_marrow_harbor");
            var map = new ZoneMap(Db, town);
            foreach (ZoneWalker w in Zone.Walkers)
            {
                ZoneHubNpc n = Assert.Single(town.HubNpcs, h => h.Npc == w.Npc);
                Assert.Equal(w.Flag, n.NeedsFlag);
                Assert.True(map.IsWalkable(n.Cell.Col, n.Cell.Row), w.Npc);
                s.Quests.SetFlag(w.Flag);
                Assert.True(s.Dialogue.TryTalkTo(w.Npc), w.Npc);
                s.Dialogue.Cancel();
            }
        }

        [Fact]
        public void OlderCharactersInTownHaveCrossedTheMarsh()
        {
            var s = new GameSession(Db, "gunfighter", 4, 5, new SimpleAiWorld());
            s.World.PlaceIn("z01_rail_cut");
            s.SkipOpening();
            s.World.PlaceIn("z00_marrow_harbor");
            SaveGame file = SaveSerializer.Deserialize(SaveSerializer.Serialize(s.Save()));
            QuestSave quest = file.World.Quests["quest_m01_dead_mans_letter"];
            quest.CompletedObjectives.RemoveAll(o => o.Contains("lantern")); // the file was written before they existed
            var again = new GameSession(Db, "gunfighter", 1, 3, new SimpleAiWorld());
            again.Load(file);
            Assert.True(again.Quests.IsObjectiveComplete("obj_m01_follow_lanterns"));
            Assert.True(again.Quests.IsObjectiveComplete("obj_m01_lantern_bearer"));
            Assert.True(again.Quests.HasFlag(GameSession.FerrymanFlag));
            Assert.True(again.World.IsExitOpen("z00_marrow_harbor", GameSession.MarshZone));
        }

        // Shortest way over the map with diagonal steps that cut no corners.
        private static List<(int c, int r)> PathTo(ZoneMap map, (int c, int r) from, (int c, int r) to, Func<int, int, bool> open)
        {
            var best = new Dictionary<(int, int), double> { [from] = 0 };
            var came = new Dictionary<(int, int), (int c, int r)>();
            var queue = new PriorityQueue<(int c, int r), double>();
            queue.Enqueue(from, 0);
            while (queue.TryDequeue(out (int c, int r) u, out double d))
            {
                if (u == to)
                {
                    var way = new List<(int c, int r)> { to };
                    while (way[0] != from) way.Insert(0, came[way[0]]);
                    return way;
                }
                if (d > best[u] + 1e-9) continue;
                for (int i = -1; i <= 1; i++)
                    for (int j = -1; j <= 1; j++)
                    {
                        (int c, int r) v = (u.c + i, u.r + j);
                        if (v == u || !open(v.c, v.r) || (i != 0 && j != 0 && !(open(u.c + i, u.r) && open(u.c, u.r + j)))) continue;
                        double n = d + Math.Sqrt(i * i + j * j);
                        if (best.TryGetValue(v, out double old) && old <= n + 1e-9) continue;
                        best[v] = n;
                        came[v] = u;
                        queue.Enqueue(v, n);
                    }
            }
            return null;
        }
    }
}
