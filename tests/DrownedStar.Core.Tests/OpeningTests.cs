using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Items;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Save;
using DrownedStar.Core.Session;
using DrownedStar.Core.Skills;
using DrownedStar.Core.World;
using Xunit;

namespace DrownedStar.Core.Tests
{
    /// <summary>The ruined museum: empty hands, a plain weapon, the artifact, and magic only after it.</summary>
    public class OpeningTests
    {
        private static GameDatabase Db => TestData.Db;

        private static GameSession New(string cls)
        {
            var s = new GameSession(Db, cls, 1, 11, new SimpleAiWorld());
            s.BeginUnarmed();
            s.World.StartNewGame();
            s.Quests.TryStart(GameSession.OpeningQuest);
            return s;
        }

        private static void Arm(GameSession s)
        {
            ItemInstance weapon = null;
            using (s.Bus.Subscribe<OnItemDropped>(e => weapon = e.Item))
            {
                Assert.False(s.IsFirstWeaponWaiting);
                s.Quests.CompleteObjective("obj_m00_watchman");
                Assert.True(s.IsFirstWeaponWaiting);
                s.DropFirstWeapon(default);
            }
            Assert.True(s.Items.TryPickUp(weapon, s.Bus, s.Player));
        }

        [Theory]
        [InlineData("occult_scholar", "rite_basic_stab")]
        [InlineData("gunfighter", "rite_basic_shot")]
        [InlineData("zealot", "rite_basic_punch")]
        public void NoMagicBeforeTheArtifactAndAllOfItAfter(string cls, string attack)
        {
            GameSession s = New(cls);
            Assert.False(s.HasMagic);
            Assert.Null(s.Skills.MainHand);
            Assert.Null(s.Items.Equipment.Get(EquipmentSlot.OffHand));
            Assert.Equal("rite_basic_punch", s.Skills.Panel.RiteAt(0).Id);
            for (int i = 1; i < RitePanel.SlotCount; i++) Assert.Null(s.Skills.Panel.RiteAt(i));
            Assert.NotNull(s.Items.Equipment.Get(EquipmentSlot.Body));

            Arm(s);
            Assert.NotNull(s.Skills.MainHand);
            Assert.True(s.Quests.HasFlag("flag_armed"));
            Assert.False(s.IsFirstWeaponWaiting);
            Assert.Equal(attack, s.Skills.Panel.RiteAt(0).Id);
            Assert.Null(s.Skills.Panel.RiteItemAt(0));
            Assert.Equal(RitePanelResult.NoRite, s.Skills.Panel.CanSetGlyph(0, 0, Db.Glyphs.First().Id));
            Assert.NotEqual(RitePanelResult.Ok, s.Skills.Panel.CanSetRite(1, attack));

            double sanity = s.Player.Sanity.Current;
            s.Player.SanitySystem.Lose(30, "test");
            Assert.Equal(sanity, s.Player.Sanity.Current, 6);
            Assert.False(s.UseClassAction().Success);
            s.Progression.AddXp(60);
            Assert.Equal(2, s.Player.Level);
            Assert.Equal(0, s.Constellation.PointsTotal);
            double will = s.Player.Will.Current;
            Assert.Equal(SkillUseResult.Ok, s.Skills.TryActivate(0, default).Result);
            Assert.Equal(will, s.Player.Will.Current, 6);

            bool told = false;
            s.Awakened += () => told = true;
            s.Quests.SetFlag("flag_awakened");
            Assert.True(told && s.HasMagic);
            Assert.Equal(Db.Classes.Get(cls).StartingRite, s.Skills.Panel.RiteAt(Db.Rites.Get(Db.Classes.Get(cls).StartingRite).DefaultSlot.Value - 1).Id);
            Assert.Equal(cls == "occult_scholar", s.Items.Equipment.Get(EquipmentSlot.OffHand) != null);
            Assert.True(s.Constellation.PointsTotal > 0);
            s.Player.SanitySystem.Lose(30, "test");
            Assert.True(s.Player.Sanity.Current < sanity);
        }

        [Fact]
        public void NothingMagicalDropsBeforeTheArtifact()
        {
            GameSession s = New("zealot");
            var kinds = new HashSet<ItemKind>();
            s.Bus.Subscribe<OnItemDropped>(e => kinds.Add(e.Item.Kind));
            for (int i = 0; i < 400; i++) s.OpenContainer("c" + i, "chest_reliquary", 2, default);
            Assert.Contains(ItemKind.Equipment, kinds);
            Assert.DoesNotContain(ItemKind.Rite, kinds);
            Assert.DoesNotContain(ItemKind.Glyph, kinds);
            s.Quests.SetFlag("flag_awakened");
            for (int i = 400; i < 800; i++) s.OpenContainer("c" + i, "chest_reliquary", 2, default);
            Assert.Contains(ItemKind.Rite, kinds);
        }

        [Theory]
        [InlineData(false, false)]
        [InlineData(true, false)]
        [InlineData(true, true)]
        public void SavingInTheOpeningKeepsItsState(bool armed, bool awake)
        {
            GameSession s = New("occult_scholar");
            if (armed) Arm(s); else s.Quests.CompleteObjective("obj_m00_watchman");
            if (awake) { s.Quests.SetFlag("flag_awakened"); s.World.PlaceIn(GameSession.MuseumZone); }
            SaveGame file = SaveSerializer.Deserialize(SaveSerializer.Serialize(s.Save()));
            var again = new GameSession(Db, "occult_scholar", 1, 3, new SimpleAiWorld());
            again.Load(file);
            Assert.Equal(awake, again.HasMagic);
            Assert.Equal(!armed, again.IsFirstWeaponWaiting);
            Assert.Equal(armed, again.Skills.MainHand != null);
            Assert.Equal(s.World.CurrentZone, again.World.CurrentZone);
            Assert.Equal(s.Skills.Panel.RiteAt(0).Id, again.Skills.Panel.RiteAt(0).Id);
            again.Quests.SetFlag("flag_awakened");
            Assert.True(again.HasMagic);
            Assert.True(again.Skills.Panel.SlotOf("rite_torn_page") >= 0);
        }

        [Fact]
        public void NobodyIsStuckForNotLookingAtTheBrokenStair()
        {
            GameSession s = New("zealot");
            Arm(s);
            s.World.ReachLocation("z00a_upper");
            Assert.True(s.Quests.IsObjectiveComplete("obj_m00_stair"));
            Assert.True(s.Quests.IsObjectiveComplete("obj_m00_upstairs"));

            // A save from before the stair was a step of its own.
            SaveGame file = SaveSerializer.Deserialize(SaveSerializer.Serialize(s.Save()));
            file.World.Quests[GameSession.OpeningQuest].CompletedObjectives.Remove("obj_m00_stair");
            var again = new GameSession(Db, "zealot", 1, 3, new SimpleAiWorld());
            again.Load(file);
            again.Quests.SetFlag("flag_awakened");
            Assert.True(again.Quests.IsObjectiveComplete("obj_m00_stair"));
        }

        [Fact]
        public void OlderCharactersHaveTheOpeningBehindThem()
        {
            // As a save from before the museum looks: no quest, no flags, no waystone of it.
            var s = new GameSession(Db, "gunfighter", 7, 5, new SimpleAiWorld());
            s.World.PlaceIn("z01_rail_cut");
            s.World.PlaceIn("z00_marrow_harbor");
            SaveGame file = SaveSerializer.Deserialize(SaveSerializer.Serialize(s.Save()));
            Assert.DoesNotContain(GameSession.OpeningQuest, file.World.Quests.Keys);
            for (int round = 0; round < 2; round++)
            {
                var again = new GameSession(Db, "gunfighter", 1, 3, new SimpleAiWorld());
                again.Load(file);
                Assert.True(again.HasMagic);
                Assert.Equal(7, again.Player.Level);
                Assert.Equal(s.Constellation.PointsTotal, again.Constellation.PointsTotal);
                Assert.Equal(QuestState.Complete, again.Quests.GetState(GameSession.OpeningQuest));
                Assert.NotNull(again.Skills.Panel.RiteItemAt(0));
                Assert.True(again.World.TryTravelToWaypoint("wp_museum"));
                Assert.True(again.World.IsExitOpen(GameSession.MuseumZone, "z01_rail_cut"));
                file = SaveSerializer.Deserialize(SaveSerializer.Serialize(again.Save()));
                Assert.Single(file.World.WaypointsUnlocked, w => w == "wp_museum");
            }
        }

        [Fact]
        public void OozeSlowsAndHurtsButNeverKillsAndStays()
        {
            GameSession s = New("zealot");
            s.PlaceOoze(new Position3(0, 0, 0), 2);
            double speed = s.Player.MoveSpeed;
            void Tick(double seconds) { for (double t = 0; t < seconds; t += 0.05) s.TickSystems(0.05); }
            Tick(1);
            Assert.InRange(s.Player.Life.Current, s.Player.Life.Max * 0.9, s.Player.Life.Max * 0.99);
            Assert.True(s.Player.MoveSpeed < speed);
            Tick(120);
            Assert.InRange(s.Player.Life.Current, 0.5, 5);
            Assert.True(s.Player.IsAlive);
            s.Respawn(true);
            Assert.Single(s.Hazards);
            s.Player.SetPosition(new Position3(9, 0, 0));
            Tick(0.1);
            double life = s.Player.Life.Current;
            Tick(1);
            Assert.True(s.Player.Life.Current >= life);
            s.ClearGround();
            Assert.Empty(s.Hazards);
        }

        [Fact]
        public void BothMuseumsAreTheSameBuilding()
        {
            ZoneDef ruin = Db.Zones.Get(GameSession.RuinZone), whole = Db.Zones.Get(GameSession.MuseumZone);
            for (int i = 0; i < 2; i++)
            {
                ZoneMap a = new ZoneMap(Db, ruin, i), b = new ZoneMap(Db, whole, i);
                Assert.Equal((a.Width, a.Height), (b.Width, b.Height));
                for (int r = 0; r < a.Height; r++)
                    for (int c = 0; c < a.Width; c++)
                        if (a.IsWalkable(c, r)) Assert.True(b.IsWalkable(c, r), i + " " + c + "," + r); // the whole one only opens the fallen passage
            }
        }
    }
}
