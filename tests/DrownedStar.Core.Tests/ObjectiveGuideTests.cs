using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Session;
using DrownedStar.Core.World;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class ObjectiveGuideTests
    {
        private static GameSession In(string zone, Position3? at = null)
        {
            var s = new GameSession(TestData.Db, "gunfighter", 5, 5, new SimpleAiWorld());
            s.World.PlaceIn(zone);
            ZoneDef z = TestData.Db.Zones.Get(zone);
            s.Player.SetPosition(at ?? ZoneMap.Place(z, z.Entrances[0].Submap, z.Entrances[0].PosM));
            return s;
        }

        private static Position3 At(string zone, string submap, double x, double z) => ZoneMap.Place(TestData.Db.Zones.Get(zone), submap, new Vec2(x, z));

        [Fact]
        public void EveryObjectiveHasAPlaceSeenFromEveryZone()
        {
            var lost = new List<string>();
            foreach (ZoneDef z in TestData.Db.Zones)
            {
                var s = In(z.Id);
                var guide = new ObjectiveGuide(s);
                foreach (QuestDef q in TestData.Db.Quests)
                    foreach (QuestObjective o in q.Objectives)
                    {
                        if (o.Id == "obj_m01_survive_train") continue; // any dockhand; the scene tests cover it
                        if (z.Id == "z00a_museum_ruin" ? o.Zone != z.Id : o.Zone == "z00a_museum_ruin") continue; // no way out, and no way back
                        GuidePoint p = guide.To(o.Id);
                        if (p == null) { lost.Add(z.Id + " " + o.Id); continue; }
                        if (p.GoalZone != z.Id) Assert.NotNull(p.Via);
                        if (o.Zone != null) Assert.Equal(o.Zone, p.GoalZone);
                    }
            }
            Assert.True(lost.Count == 0, string.Join(", ", lost));
        }

        [Fact]
        public void TheRoadIntoTownIsShownAfterMarshAndThenMrsRook()
        {
            var s = In("z01_rail_cut", At("z01_rail_cut", "z01_rail_cut", 246, 46));
            Finish(s, "quest_m00_after_hours");
            s.Quests.TryStart("quest_m01_dead_mans_letter");
            s.Quests.CompleteObjective("obj_m01_take_train");
            s.Quests.CompleteObjective("obj_m01_survive_train");
            s.Quests.CompleteObjective("obj_m01_find_marsh");
            var guide = new ObjectiveGuide(s);
            GuidePoint p = guide.Main();
            Assert.Equal("Road into town", p.Via);
            Assert.Null(p.Blocked);
            Assert.Equal(258, p.Position.X, 3);
            Assert.True(s.World.TryEnterZone("z00_marrow_harbor"));
            p = guide.Main();
            Assert.Equal("obj_m01_speak_rook", p.ObjectiveId);
            Assert.Null(p.Via);
            Assert.Equal(42, p.Position.X, 3);
        }

        [Fact]
        public void BetweenTwoQuestsItLeadsToWhoeverHasTheNext()
        {
            var s = In("z00_marrow_harbor");
            Finish(s, "quest_m01_dead_mans_letter");
            GuidePoint p = new ObjectiveGuide(s).Main();
            Assert.Null(p.ObjectiveId);
            Assert.Contains("Ingersoll", p.Text);
            Assert.Equal(78, p.Position.X, 3);
        }

        [Fact]
        public void AClosedRoadSaysWhatOpensIt()
        {
            var s = In("z00_marrow_harbor");
            GuidePoint p = new ObjectiveGuide(s).To("obj_m02_light_haven");
            Assert.Equal("Wharf stair down to the Saltworks", p.Via);
            Assert.Contains("A Dead Man's Letter", p.Blocked);
            Finish(s, "quest_m01_dead_mans_letter");
            Assert.Null(new ObjectiveGuide(s).To("obj_m02_light_haven").Blocked);
            Assert.Contains("begin \"The Dark Lamp\"", s.World.WhyClosed("z02_saltworks", "z02b_lighthouse"));
        }

        [Fact]
        public void StairsComeFirstWhenTheGoalIsOnAnotherFloor()
        {
            var s = In("z04_st_brine");
            var guide = new ObjectiveGuide(s);
            GuidePoint p = guide.To("obj_m04_lantern_deacon");
            Assert.Equal("Down the stairs", p.Via);
            Assert.Contains("sexton", p.Blocked);
            s.Quests.SetFlag("flag_has_sexton_key");
            Assert.Null(guide.To("obj_m04_lantern_deacon").Blocked);
            s.Player.SetPosition(At("z04_st_brine", "z04u_undercroft", 54, 58));
            p = guide.To("obj_m04_lantern_deacon");
            Assert.Null(p.Via);
            Assert.Equal(454, p.Position.Z, 3);
            Assert.Equal("Up the stairs", guide.To("obj_m04_light_chapel").Via);
            // The top of the lighthouse is on the same map as its foot.
            s = In("z02b_lighthouse");
            Assert.Equal("Up the stairs", new ObjectiveGuide(s).To("obj_s01_find_keeper").Via);
        }

        [Fact]
        public void RevealMarksExactlyTheCellsWithinSight()
        {
            GameDatabase db = TestData.Db;
            foreach (ZoneDef zone in db.Zones)
                for (int n = 0; n < zone.Submaps.Count; n++)
                {
                    var map = new ZoneMap(db, zone, n);
                    foreach ((int c, int r) in new[] { (0, 0), (map.Width / 2, map.Height / 2), (map.Width - 1, map.Height - 1), (map.Width / 3, 0) })
                    {
                        var seen = new ExploredMap();
                        Position3 at = map.Center(c, r);
                        seen.Reveal(map, at);
                        for (int y = 0; y < map.Height; y++)
                            for (int x = 0; x < map.Width; x++)
                                Assert.Equal(ZoneMap.Distance(map.Center(x, y), at) <= ExploredMap.RevealRadius, seen.IsSeen(map, x, y));
                    }
                }
        }

        [Fact]
        public void SeenGroundIsKeptInTheSave()
        {
            var s = In("z01_rail_cut");
            ZoneDef zone = TestData.Db.Zones.Get("z01_rail_cut");
            var map = new ZoneMap(TestData.Db, zone);
            s.World.Explored.Reveal(map, s.Player.Position);
            (int c, int r) = map.CellAt(s.Player.Position);
            Assert.True(s.World.Explored.IsSeen(map, c + 3, r));
            Assert.False(s.World.Explored.IsSeen(map, c + 7, r));
            var again = new ExploredMap();
            again.Read(s.World.Explored.Write());
            Assert.True(again.IsSeen(map, c + 3, r));
            Assert.False(again.IsSeen(map, c + 7, r));
            again.Read(null);
            Assert.False(again.IsSeen(map, c, r));
        }

        private static void Finish(GameSession s, string quest)
        {
            if (quest == "quest_m01_dead_mans_letter") Finish(s, "quest_m00_after_hours");
            s.Quests.TryStart(quest);
            foreach (QuestObjective o in TestData.Db.Quests.Get(quest).Objectives) s.Quests.CompleteObjective(o.Id);
            s.Quests.TryTurnIn(quest);
            Assert.Equal(QuestState.Complete, s.Quests.GetState(quest));
        }
    }
}
