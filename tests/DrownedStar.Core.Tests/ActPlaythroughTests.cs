using System.Linq;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Save;
using Xunit;
using Xunit.Abstractions;

namespace DrownedStar.Core.Tests
{
    /// <summary>Headless Act I playthrough per class: quests + dialogue + world, combat simulated as kill events.</summary>
    public class ActPlaythroughTests
    {
        private readonly ITestOutputHelper _out;

        public ActPlaythroughTests(ITestOutputHelper output) { _out = output; }

        private const string M01 = "quest_m01_dead_mans_letter";
        private const string M02 = "quest_m02_salt_and_silence";
        private const string M03 = "quest_m03_the_hollow_fields";
        private const string M04 = "quest_m04_the_drowned_church";
        private const string M05 = "quest_m05_the_tide_bishop";
        private const string S01 = "quest_s01_the_dark_lamp";
        private const string S02 = "quest_s02_what_the_water_kept";
        private const string S03 = "quest_s03_a_song_for_ada";
        private const string S04 = "quest_s04_the_parish_register";

        /// <summary>Plays the whole act. <paramref name="saveReloadAt"/> &gt; 0 round-trips every system through a save at that step.</summary>
        internal static ActPlaythroughBot Play(string classId, ulong seed, int choicePolicy, ITestOutputHelper output = null, int saveReloadAt = 0)
        {
            var bot = new ActPlaythroughBot(classId, seed, choicePolicy);
            int step = 0;
            void Checkpoint()
            {
                if (++step == saveReloadAt) bot = Reload(bot);
            }

            // ---- New game: intro, z01 Gallows Cut ------------------------------------------------------------
            bot.World.StartNewGame();
            Assert.Equal("z00a_museum_ruin", bot.World.CurrentZone);
            bot.Talk("intro_museum");
            bot.AssertState("quest_m00_after_hours", QuestState.Active);
            bot.Talk("npc_amos_tilley");
            bot.Quests.SetFlag("flag_armed");                // GameSession does it when the weapon is picked up
            bot.ClearZone("z00a_museum_ruin");
            bot.KillBoss("enemy_elite_unclassified");
            bot.Reach("z00a_upper");
            bot.ReadAllLore("z00a_museum_ruin");
            bot.Quests.SetFlag("flag_awakened");             // the artifact
            bot.World.PlaceIn("z00m_museum");
            bot.Talk("intro_awakening");
            bot.Talk("npc_constance_wainwright");
            bot.AssertState("quest_m00_after_hours", QuestState.Complete);
            Assert.True(bot.World.HasWaypoint("wp_museum"));
            bot.AssertState(M01, QuestState.NotStarted);
            bot.Talk("npc_constance_wainwright");            // the letter
            bot.AssertState(M01, QuestState.Active);
            bot.World.ReadLore("lore_whitcombes_letter");
            bot.Enter("z01_rail_cut");
            bot.Talk("intro_arrival");
            bot.ClearZone("z01_rail_cut");
            Assert.True(bot.Quests.IsObjectiveComplete("obj_m01_survive_train"));
            bot.Reach("z01_q01");
            bot.Reach("z01_q02");
            bot.Talk("npc_hollis_marsh");
            Assert.True(bot.Quests.HasFlag("flag_has_surgery_key"));
            bot.ReadAllLore("z01_rail_cut");
            Checkpoint();

            // ---- the Tide Marsh ----------------------------------------------------------------------------------
            bot.Enter("z01b_tide_marsh");
            bot.ClearZone("z01b_tide_marsh");
            bot.Reach("z01b_q01");
            Assert.True(bot.Quests.IsObjectiveComplete("obj_m01_follow_lanterns"));
            bot.Talk("npc_enoch_gage");
            Assert.True(bot.Quests.HasFlag("flag_woke_gage"));
            bot.ReadAllLore("z01b_tide_marsh");

            // ---- Marrow Harbor ---------------------------------------------------------------------------------
            bot.Enter("z00_marrow_harbor");
            Assert.True(bot.Quests.HasFlag("flag_hub_unlocked"));
            bot.Talk("npc_delphine_rook");                   // speak_rook -> m01 ready -> auto turn-in
            bot.AssertState(M01, QuestState.Complete);
            Assert.Contains("stash", bot.World.UnlockedFeatures);
            bot.Talk("npc_ozias_pell");                      // first meeting
            Assert.False(bot.Dialogue.CanTalkTo("npc_ada_thessaly"), "Ada's offer needs m03 active");
            bot.Talk("npc_ruth_ingersoll");
            bot.AssertState(M02, QuestState.Active);
            bot.Talk("npc_dutch_calloway");
            bot.AssertState(S01, QuestState.Active);
            bot.Talk("npc_tom_greeley");
            bot.AssertState(S02, QuestState.Active);
            bot.ReadAllLore("z00_marrow_harbor");
            bot.SpendPoints();
            Checkpoint();

            // ---- z02 Saltworks -----------------------------------------------------------------------------------
            bot.Enter("z02_saltworks");
            Assert.True(bot.World.LightHaven("haven_harbourmaster_office"));
            Assert.True(bot.Quests.HasFlag("flag_saltworks_haven_lit"));
            bot.ClearZone("z02_saltworks");
            bot.Reach("z02_q02");
            bot.PickUp("qitem_casebook");
            bot.Reach("z02_q01");
            bot.Trigger("nell_encounter", "encounters_act1");
            if (!bot.Quests.HasFlag("flag_nell_named")) bot.Kill("enemy_named_nell_greeley", 5, Entities.MonsterRarity.Unique);
            bot.PickUp("qitem_nells_ring");
            bot.ReadAllLore("z02_saltworks");
            bot.AssertState(M02, QuestState.Ready);
            bot.AssertState(S02, QuestState.Ready);
            Checkpoint();

            // ---- z02b Grey Rock Light (optional, s01) ---------------------------------------------------------------
            bot.Enter("z02b_lighthouse");
            bot.ClearZone("z02b_lighthouse");
            bot.KillBoss("enemy_elite_wreck_captain");
            bot.Reach("z02b_q01");
            bot.Talk("npc_abijah_lowe");
            Assert.True(bot.Quests.HasFlag("flag_lamp_clean") ^ bot.Quests.HasFlag("flag_lamp_hue"));
            Assert.Equal(1, bot.Quests.PassivePointsEarned); // the Keeper's Prism point lands with the story beat
            bot.AssertState(S01, QuestState.Ready);
            bot.ReadAllLore("z02b_lighthouse");
            bot.TravelTo("wp_marrow_harbor");
            Checkpoint();

            // ---- Hub: turn-ins ----------------------------------------------------------------------------------------
            bot.Talk("npc_ruth_ingersoll");
            bot.AssertState(M02, QuestState.Complete);
            bot.AssertState(M03, QuestState.Active);      // auto-start on m02 complete (no offer dialogue)
            bot.Talk("npc_dutch_calloway");
            bot.AssertState(S01, QuestState.Complete);
            bot.Talk("npc_tom_greeley");
            bot.AssertState(S02, QuestState.Complete);
            Assert.True(bot.Quests.HasFlag("flag_tom_walked") ^ bot.Quests.HasFlag("flag_tom_stayed"));
            bot.Talk("npc_ada_thessaly");
            bot.AssertState(S03, QuestState.Active);
            bot.Talk("npc_delphine_rook");                   // "You lit one."
            Checkpoint();

            // ---- z03 Hollow Fields ------------------------------------------------------------------------------------
            bot.Enter("z03_hollow_fields");
            bot.Talk("npc_adelaide_voss");
            Assert.True(bot.Quests.IsObjectiveComplete("obj_m03_find_voss"));
            Assert.True(bot.World.LightHaven("haven_merrimack_camp"));
            bot.ClearZone("z03_hollow_fields");
            bot.PickUp("qitem_spectroscope_plates");
            bot.Reach("z03_q02");
            bot.PickUp("qitem_music_box");
            bot.AssertState(S03, QuestState.Ready);
            bot.Trigger("miniboss_intro", "encounters_act1");
            bot.KillBoss("enemy_mini_orchard_father");
            bot.Trigger("miniboss_death", "encounters_act1");
            bot.PickUp("qitem_thessaly_shard");
            bot.ReadAllLore("z03_hollow_fields");
            bot.AssertState(M03, QuestState.Ready);
            bot.Talk("npc_adelaide_voss");                   // turn-in; the passive-point beat
            bot.AssertState(M03, QuestState.Complete);
            Assert.Equal(2, bot.Quests.PassivePointsEarned);
            bot.TravelTo("wp_marrow_harbor");
            Checkpoint();

            // ---- Hub ------------------------------------------------------------------------------------------------
            bot.Talk("npc_ada_thessaly");
            bot.AssertState(S03, QuestState.Complete);
            Assert.True(bot.Quests.HasFlag("flag_ada_told_truth") ^ bot.Quests.HasFlag("flag_ada_told_kindly"));
            bot.Talk("npc_ruth_ingersoll");                  // m04 offer (needs the shard flag)
            bot.AssertState(M04, QuestState.Active);
            bot.Talk("npc_miriam_coffin");
            Assert.True(bot.Quests.IsObjectiveComplete("obj_m04_speak_miriam"));
            bot.Talk("npc_miriam_coffin");                   // now offers s04
            bot.AssertState(S04, QuestState.Active);
            Checkpoint();

            // ---- z04 St. Brendan ------------------------------------------------------------------------------------
            bot.Enter("z04_st_brine");
            Assert.True(bot.World.LightHaven("haven_lady_chapel"));
            bot.Reach("z04_q01");
            bot.Trigger("eben_encounter", "encounters_act1");
            if (!bot.Quests.HasFlag("flag_has_sexton_key")) bot.PickUp("qitem_sexton_key");
            Assert.True(bot.Quests.IsObjectiveComplete("obj_m04_sexton_key"));
            bot.ClearZone("z04_st_brine");
            bot.Reach("z04_q02");
            bot.PickUp("qitem_parish_register");
            bot.AssertState(S04, QuestState.Ready);
            bot.Reach("z04u_undercroft");
            bot.Trigger("elite_intro", "encounters_act1");
            bot.KillBoss("enemy_elite_lantern_deacon");
            bot.Trigger("elite_death", "encounters_act1");
            bot.Reach("z04_q03");
            bot.ReadAllLore("z04_st_brine");
            bot.AssertState(M04, QuestState.Ready);
            bot.TravelTo("wp_marrow_harbor");
            bot.Talk("npc_ruth_ingersoll");
            bot.AssertState(M04, QuestState.Complete);
            bot.AssertState(M05, QuestState.Active);
            bot.Talk("npc_miriam_coffin");
            bot.AssertState(S04, QuestState.Complete);
            Checkpoint();

            // ---- z05 Star-Cistern -----------------------------------------------------------------------------------
            bot.TravelTo("wp_cistern_stair");
            bot.Enter("z05_cistern");
            bot.Talk("npc_edmund_whitcombe");                // the phonograph (optional objective)
            Assert.True(bot.Quests.IsObjectiveComplete("obj_m05_cylinder"));
            bot.ClearZone("z05_cistern");
            bot.ReadAllLore("z05_cistern");
            bot.Trigger("boss_prefight", "boss_tide_bishop");
            int levelBeforeBoss = bot.Prog.Level;
            double exact = levelBeforeBoss + (bot.Prog.TotalXp - bot.Xp.TotalXpForLevel(levelBeforeBoss)) / (double)bot.Xp.XpToNext(levelBeforeBoss);
            bot.LevelLog.Add("boss " + exact.ToString("F2"));
            bot.KillBoss("enemy_boss_tide_bishop");
            bot.Trigger("boss_death", "boss_tide_bishop");
            bot.AssertState(M05, QuestState.Complete);
            bot.Trigger("act1_ending", "ending_act1");
            Assert.True(bot.Quests.HasFlag("flag_act1_complete"));
            bot.TravelTo("wp_marrow_harbor");

            output?.WriteLine(classId + ": levels at the end of each area " + string.Join(", ", bot.LevelLog) + "; level before boss " + levelBeforeBoss + ", after " + bot.Prog.Level + ", kills " + bot.Kills +
                              ", xp " + bot.Prog.TotalXp + ", $" + bot.Dollars + ", lore sanity " + bot.SanityCharged +
                              ", points " + bot.Tree.PointsTotal + ", keystones " + string.Join(",", bot.Tree.AllocatedKeystones));
            Assert.InRange(levelBeforeBoss, 13, 15);
            return bot;
        }

        private static ActPlaythroughBot Reload(ActPlaythroughBot bot)
        {
            var save = new SaveGame();
            save.Character.ClassId = bot.ClassId;
            save.Character.TotalXp = bot.Prog.TotalXp;
            bot.Quests.WriteTo(save);
            bot.World.WriteTo(save);
            bot.Tree.WriteTo(save);
            SaveGame loaded = SaveSerializer.Deserialize(SaveSerializer.Serialize(save));
            var fresh = new ActPlaythroughBot(bot.ClassId, 99, bot.ChoicePolicy);
            fresh.Prog.Restore(loaded.Character.TotalXp);
            fresh.Quests.ReadFrom(loaded);
            fresh.World.ReadFrom(loaded);
            fresh.Tree.ReadFrom(loaded);
            Assert.Equal(bot.Tree.Allocated.OrderBy(x => x), fresh.Tree.Allocated.OrderBy(x => x));
            Assert.Equal(bot.Quests.Flags.OrderBy(x => x), fresh.Quests.Flags.OrderBy(x => x));
            return fresh;
        }

        private static void AssertActComplete(ActPlaythroughBot bot)
        {
            foreach (var q in bot.Db.Quests)
            {
                bot.AssertState(q.Id, QuestState.Complete);
                foreach (var o in q.Objectives.Where(o => !o.Optional))
                    Assert.True(bot.Quests.IsObjectiveComplete(o.Id), "blocked objective " + o.Id);
            }
            Assert.Equal(15, bot.Prog.Level);
            Assert.Equal(2, bot.Quests.PassivePointsEarned);
            Assert.Equal(16, bot.Tree.PointsTotal);
            Assert.Equal(0, bot.Tree.PointsAvailable);
            Assert.Contains(bot.Keystone, bot.Tree.AllocatedKeystones);
            Assert.Equal(10, bot.Rewards.Count);
            Assert.Equal(5 * 5, bot.SanityCharged);           // five forbidden texts at the 'minor' cost (DN24)
            Assert.Contains("flag_act1_complete", bot.Quests.Flags);
        }

        [Theory]
        [InlineData("occult_scholar", 0)]
        [InlineData("gunfighter", 1)]
        [InlineData("zealot", 2)]
        public void ActOneCompletesForEachClass(string classId, int choicePolicy)
        {
            ActPlaythroughBot bot = Play(classId, 1234, choicePolicy, _out);
            AssertActComplete(bot);
        }

        [Theory]
        [InlineData("occult_scholar", 1)]
        [InlineData("gunfighter", 2)]
        [InlineData("zealot", 0)]
        public void ActOneCompletesWithOtherChoices(string classId, int choicePolicy)
        {
            ActPlaythroughBot bot = Play(classId, 777, choicePolicy, _out);
            AssertActComplete(bot);
        }

        [Theory]
        [InlineData(1)]
        [InlineData(3)]
        [InlineData(5)]
        [InlineData(7)]
        [InlineData(9)]
        public void ActOneSurvivesSaveAndReloadMidway(int reloadAt)
        {
            ActPlaythroughBot bot = Play("gunfighter", 42, 2, _out, reloadAt);
            foreach (var q in bot.Db.Quests) bot.AssertState(q.Id, QuestState.Complete);
            Assert.True(bot.Quests.HasFlag("flag_act1_complete"));
            Assert.Equal(16, bot.Tree.PointsTotal);
        }

        [Fact]
        public void ClassLinesPlayOnlyForTheirClass()
        {
            foreach (string c in new[] { "occult_scholar", "gunfighter", "zealot" })
            {
                ActPlaythroughBot bot = Play(c, 5, 0);
                foreach (string id in bot.LinesPlayed.Distinct())
                {
                    string cls = bot.Db.DialogueLines.Get(id).Conditions.Class;
                    Assert.True(cls == null || cls == c, id + " (" + cls + ") played for " + c);
                }
                Assert.Contains(bot.LinesPlayed, id => bot.Db.DialogueLines.Get(id).Conditions.Class == c);
            }
        }
    }
}
