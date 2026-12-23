using System;
using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Save;
using DrownedStar.Core.World;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class WorldStateTests
    {
        private static GameDatabase Db => TestData.Db;

        private sealed class Rig
        {
            public readonly EventBus Bus = new EventBus();
            public readonly QuestSystem Q;
            public readonly WorldState W;
            public readonly List<(double amount, string reason)> SanityLost = new List<(double, string)>();

            public Rig()
            {
                Q = new QuestSystem(Db, Bus);
                W = new WorldState(Db, Q, Bus, (a, r) => SanityLost.Add((a, r)));
            }

            public void Force(string quest)
            {
                if (quest == "quest_m01_dead_mans_letter" && !Q.CanStart(quest)) Force("quest_m00_after_hours");
                if (Q.GetState(quest) == QuestState.NotStarted) Assert.True(Q.TryStart(quest));
                foreach (var o in Db.Quests.Get(quest).Objectives) Q.CompleteObjective(o.Id);
                if (Q.GetState(quest) == QuestState.Ready) Q.TryTurnIn(quest);
            }
        }

        [Fact]
        public void NewGameStartsInTheMuseumAndTheHubOpensOnTheRoad()
        {
            var r = new Rig();
            var entered = new List<OnZoneEntered>();
            r.Bus.Subscribe<OnZoneEntered>(entered.Add);
            Assert.Null(r.W.CurrentZone);
            r.W.StartNewGame();
            Assert.Equal("z00a_museum_ruin", r.W.CurrentZone);
            Assert.Empty(r.W.OpenExits());
            r.W.PlaceIn("z00m_museum");
            Assert.False(r.W.IsExitOpen("z00m_museum", "z00a_museum_ruin"), "the ruin is gone");
            Assert.False(r.W.TryEnterZone("z01_rail_cut"), "no train without the letter");
            r.Q.SetFlag("flag_has_letter");
            Assert.True(r.W.TryEnterZone("z01_rail_cut"));
            Assert.False(r.W.IsExitOpen("z01_rail_cut", "z00m_museum"), "the train does not go back");
            Assert.Throws<InvalidOperationException>(() => r.W.StartNewGame());
            Assert.False(r.W.IsInTown);
            Assert.Equal(new[] { "z01b_tide_marsh" }, r.W.OpenExits());
            Assert.True(r.W.TryEnterZone("z01b_tide_marsh"));
            Assert.Equal(new[] { "z00_marrow_harbor" }, r.W.OpenExits());
            Assert.True(r.W.TryEnterZone("z00_marrow_harbor"));
            Assert.True(r.W.IsInTown);
            Assert.True(r.W.IsHavenLit("haven_lamplight_hotel"));
            Assert.Equal(5, entered.Count);
            Assert.True(entered[4].FirstVisit);
            Assert.Equal("z01b_tide_marsh", entered[4].FromZoneId);
            Assert.Equal("zone_entry", r.W.Checkpoint.Kind);
        }

        [Fact]
        public void HubExitsFollowQuestFlags()
        {
            var r = new Rig();
            r.W.StartNewGame();
            r.W.PlaceIn("z00_marrow_harbor");
            Assert.False(r.W.TryEnterZone("z02_saltworks"));
            Assert.False(r.W.TryEnterZone("z05_cistern"), "no exit from the hub");
            r.Force("quest_m01_dead_mans_letter");
            Assert.Equal(new[] { "z02_saltworks" }, r.W.OpenExits());
            r.Force("quest_m02_salt_and_silence");
            Assert.True(r.W.IsExitOpen("z00_marrow_harbor", "z03_hollow_fields"));
            Assert.False(r.W.IsExitOpen("z00_marrow_harbor", "z04_st_brine"));
            r.Force("quest_m03_the_hollow_fields");
            Assert.True(r.W.IsExitOpen("z00_marrow_harbor", "z04_st_brine"));
            Assert.True(r.W.IsExitOpen("z04_st_brine", "z05_cistern"));
        }

        [Fact]
        public void LighthouseOpensWhileTheDarkLampIsActiveOrDone()
        {
            var r = new Rig();
            r.Force("quest_m01_dead_mans_letter");
            Assert.True(r.Q.TryStart("quest_m02_salt_and_silence"));
            Assert.False(r.W.IsExitOpen("z02_saltworks", "z02b_lighthouse"));
            Assert.True(r.Q.TryStart("quest_s01_the_dark_lamp"));
            Assert.True(r.W.IsExitOpen("z02_saltworks", "z02b_lighthouse"));
            r.Force("quest_s01_the_dark_lamp");
            Assert.True(r.W.IsExitOpen("z02_saltworks", "z02b_lighthouse"), "stays open for farming");
        }

        [Fact]
        public void WaypointsHavensAndCheckpoints()
        {
            var r = new Rig();
            r.W.StartNewGame();
            r.W.PlaceIn("z01_rail_cut");
            Assert.False(r.W.TryTravelToWaypoint("wp_gallows_cut"));
            Assert.True(r.W.DiscoverWaypoint("wp_gallows_cut"));
            Assert.False(r.W.DiscoverWaypoint("wp_gallows_cut"));
            Assert.Equal("waypoint", r.W.Checkpoint.Kind);
            Assert.Throws<KeyNotFoundException>(() => r.W.DiscoverWaypoint("wp_nope"));
            Assert.True(r.W.TryEnterZone("z01b_tide_marsh"));
            Assert.True(r.W.TryEnterZone("z00_marrow_harbor"));
            Assert.True(r.W.TryTravelToWaypoint("wp_gallows_cut"));
            Assert.Equal("z01_rail_cut", r.W.CurrentZone);
            Assert.Equal("wp_gallows_cut", r.W.Checkpoint.Id);

            Assert.True(r.W.LightHaven("haven_harbourmaster_office"));
            Assert.False(r.W.LightHaven("haven_harbourmaster_office"));
            Assert.True(r.Q.HasFlag("flag_saltworks_haven_lit"));
            Assert.Throws<KeyNotFoundException>(() => r.W.LightHaven("haven_nope"));
        }

        [Fact]
        public void ForbiddenReadingCostsSanityOnce()
        {
            var r = new Rig();
            var reads = new List<OnLoreRead>();
            r.Bus.Subscribe<OnLoreRead>(reads.Add);
            Assert.Equal(5, r.W.ReadLore("lore_hearers_hymnal"));
            Assert.Equal(0, r.W.ReadLore("lore_hearers_hymnal"));
            Assert.Equal(0, r.W.ReadLore("lore_rook_ledger"));
            Assert.Equal(new[] { (5.0, "forbidden_reading") }, r.SanityLost);
            Assert.Equal(3, reads.Count);
            Assert.True(reads[0].FirstRead);
            Assert.False(reads[1].FirstRead);
            Assert.True(r.W.HasRead("lore_hearers_hymnal"));
            Assert.Throws<KeyNotFoundException>(() => r.W.ReadLore("lore_nope"));
            // Every forbidden text uses the DN24 minor cost.
            Assert.All(Db.LorePickups.Where(l => l.SanityCost > 0), l => Assert.Equal(5, l.SanityCost));
        }

        [Fact]
        public void LocationsUnseenPointsAndDefeatedEncounters()
        {
            var r = new Rig();
            Assert.True(r.W.ReachLocation("z04u_undercroft"));
            Assert.False(r.W.ReachLocation("z04u_undercroft"));
            Assert.True(r.W.ReachLocation("z02_q01"));
            Assert.Throws<KeyNotFoundException>(() => r.W.ReachLocation("nowhere"));
            Assert.Equal(4, r.W.OpenUnseenPoints("z04_st_brine").Count);
            Assert.True(r.W.ClearUnseenPoint("z04_unseen_01"));
            Assert.False(r.W.ClearUnseenPoint("z04_unseen_01"));
            Assert.Equal(3, r.W.OpenUnseenPoints("z04_st_brine").Count);
            Assert.Throws<KeyNotFoundException>(() => r.W.ClearUnseenPoint("z99"));
            r.Bus.Publish(new OnEntityKilled(null, null, MonsterRarity.Unique, "enemy_elite_lantern_deacon"));
            r.Bus.Publish(new OnEntityKilled(null, null, MonsterRarity.Normal, "enemy_grey_husk"));
            Assert.Equal(new[] { "enemy_elite_lantern_deacon" }, r.W.Defeated);
            Assert.True(r.W.MarkOpened("z02_c01"));
            Assert.True(r.W.IsOpened("z02_c01"));
        }

        [Fact]
        public void QuestRewardUnlocksReachTheWorld()
        {
            var r = new Rig();
            r.W.StartNewGame();
            r.Force("quest_m01_dead_mans_letter");
            Assert.True(r.W.IsUnlocked("stash"));
            r.Force("quest_m02_salt_and_silence");
            Assert.True(r.W.HasWaypoint("wp_saltworks_stair"));
        }

        [Fact]
        public void EveryExitUnlockParses()
        {
            // The constructor throws on an unparseable unlock; also check every non-hub exit target is reachable somehow.
            var r = new Rig();
            Assert.NotNull(r.W);
            var targets = Db.Zones.SelectMany(z => z.Exits.Select(e => e.To)).ToHashSet();
            foreach (ZoneDef z in Db.Zones)
                if (z.Id != r.W.StartZone && z.Id != "z00m_museum") Assert.Contains(z.Id, targets);
        }

        [Fact]
        public void SaveRoundTrip()
        {
            var r = new Rig();
            r.W.StartNewGame();
            r.W.PlaceIn("z01_rail_cut");
            r.W.DiscoverWaypoint("wp_gallows_cut");
            Assert.True(r.W.TryEnterZone("z01b_tide_marsh"));
            Assert.True(r.W.TryEnterZone("z00_marrow_harbor"));
            r.Force("quest_m01_dead_mans_letter");
            r.W.LightHaven("haven_harbourmaster_office");
            r.W.ReadLore("lore_lowe_journal");
            r.W.ReachLocation("z02_q02");
            r.W.ClearUnseenPoint("z02_unseen_01");
            r.W.MarkOpened("z02_c01");
            r.Bus.Publish(new OnEntityKilled(null, null, MonsterRarity.Unique, "enemy_elite_wreck_captain"));
            var save = new SaveGame();
            r.W.WriteTo(save);
            r.Q.WriteTo(save);
            SaveGame loaded = SaveSerializer.Deserialize(SaveSerializer.Serialize(save));

            var r2 = new Rig();
            r2.Q.ReadFrom(loaded);
            r2.W.ReadFrom(loaded);
            Assert.Equal(r.W.CurrentZone, r2.W.CurrentZone);
            Assert.Equal(r.W.Checkpoint.Kind, r2.W.Checkpoint.Kind);
            Assert.Equal(r.W.Checkpoint.Id, r2.W.Checkpoint.Id);
            Assert.Equal(r.W.ZonesVisited, r2.W.ZonesVisited);
            Assert.Equal(r.W.Waypoints, r2.W.Waypoints);
            Assert.Equal(r.W.HavensLit, r2.W.HavensLit);
            Assert.Equal(r.W.LoreRead, r2.W.LoreRead);
            Assert.Equal(r.W.LocationsReached, r2.W.LocationsReached);
            Assert.Equal(r.W.UnseenPointsCleared, r2.W.UnseenPointsCleared);
            Assert.Equal(r.W.Defeated, r2.W.Defeated);
            Assert.Equal(r.W.UnlockedFeatures, r2.W.UnlockedFeatures);
            Assert.True(r2.W.IsOpened("z02_c01"));
            Assert.True(r2.W.IsInTown);
            Assert.Equal(0, r2.W.ReadLore("lore_lowe_journal"));   // already read: no second sanity cost
            Assert.Empty(r2.SanityLost);
            Assert.Equal(new[] { "z02_saltworks" }, r2.W.OpenExits());

            loaded.World.WaypointsUnlocked.Add("wp_bogus");
            Assert.Throws<InvalidOperationException>(() => r2.W.ReadFrom(loaded));
        }
    }
}
