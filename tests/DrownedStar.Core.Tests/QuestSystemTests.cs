using System;
using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Items;
using DrownedStar.Core.Progression;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Save;
using DrownedStar.Core.World;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class QuestSystemTests
    {
        private static GameDatabase Db => TestData.Db;

        private sealed class Rig
        {
            public readonly EventBus Bus = new EventBus();
            public readonly CharacterProgression Prog;
            public readonly QuestSystem Q;
            public readonly List<OnQuestUpdated> Updates = new List<OnQuestUpdated>();
            public readonly List<QuestRewardGrant> Grants = new List<QuestRewardGrant>();

            public Rig()
            {
                Prog = new CharacterProgression(new XpRules(Db), Bus);
                Q = new QuestSystem(Db, Bus, Prog);
                Bus.Subscribe<OnQuestUpdated>(Updates.Add);
                Bus.Subscribe<OnQuestRewarded>(e => Grants.Add(e.Grant));
            }

            public void Kill(string enemy, int n = 1) { for (int i = 0; i < n; i++) Bus.Publish(new OnEntityKilled(null, null, MonsterRarity.Normal, enemy)); }
            public void PickUp(string q) => Bus.Publish(new OnItemPickedUp(new ItemInstance { Kind = ItemKind.QuestItem, DefinitionId = q }, null));
            public void Reach(string id) => Bus.Publish(new OnLocationReached(id));
            public void Zone(string id) => Bus.Publish(new OnZoneEntered(id, null, true));
        }

        private static IReadOnlyDictionary<string, ObjectiveBinding> Bindings => ObjectiveBindings.FromDatabase(Db);

        [Fact]
        public void EveryObjectiveHasAResolvableDataBinding()
        {
            var locations = new HashSet<string>();
            foreach (ZoneDef z in Db.Zones)
            {
                locations.Add(z.Id);
                foreach (var s in z.Submaps) locations.Add(s.Id);
                foreach (var m in z.QuestMarkers) locations.Add(m.Id);
            }
            var havens = Db.Zones.SelectMany(z => z.Havens).Select(h => h.Id).ToHashSet();
            foreach (QuestDef q in Db.Quests)
                foreach (QuestObjective o in q.Objectives)
                {
                    Assert.True(Bindings.TryGetValue(o.Id, out ObjectiveBinding b), "unbound " + o.Id);
                    for (; b != null; b = b.Alternative)
                    {
                        foreach (string f in b.FlagsOnComplete) Assert.True(Db.QuestFlags.Contains(f), o.Id + " flag " + f);
                        foreach (string t in b.Targets)
                        {
                            bool ok = b.Kind switch
                            {
                                ObjectiveKind.Kill => Db.Enemies.Contains(t),
                                ObjectiveKind.Reach => locations.Contains(t),
                                ObjectiveKind.PickUp => Db.QuestItems.Contains(t),
                                ObjectiveKind.Talk => Db.Npcs.Contains(t),
                                ObjectiveKind.TurnIn => Db.Npcs.Contains(t),
                                ObjectiveKind.Flag => Db.QuestFlags.Contains(t),
                                ObjectiveKind.ReadLore => Db.LorePickups.Contains(t),
                                ObjectiveKind.LightHaven => havens.Contains(t),
                                _ => false,
                            };
                            Assert.True(ok, o.Id + ": " + b.Kind + " target '" + t + "' does not resolve");
                        }
                    }
                }
            Assert.Equal(Db.Quests.Sum(q => q.Objectives.Count), Bindings.Count);
            var factFlags = ObjectiveBindings.FactFlagsFromDatabase(Db);
            Assert.Equal(3, factFlags.Count);
            foreach (var kv in factFlags) Assert.All(kv.Value, f => Assert.True(Db.QuestFlags.Contains(f), f));
            Assert.Equal(new[] { "flag_saltworks_haven_lit" }, factFlags["haven:haven_harbourmaster_office"]);
            ObjectiveBinding kill = Bindings["obj_m01_survive_train"];
            Assert.Equal(ObjectiveKind.Kill, kill.Kind);
            Assert.Equal(3, kill.Count);
            ObjectiveBinding lamp = Bindings["obj_s01_decide_lamp"];
            Assert.Equal(ObjectiveKind.Flag, lamp.Alternative.Kind);
            Assert.Equal("flag_lamp_hue", lamp.Alternative.Targets[0]);
            Assert.Throws<ArgumentException>(() => ObjectiveBindings.ParseKind("dance"));
        }

        [Fact]
        public void TalkObjectivesMatchTheDialogueThatCompletesThem()
        {
            // Every Talk objective is named by at least one line of its quest in the NPC's scene, so a conversation can finish it.
            foreach (var kv in Bindings.Where(kv => kv.Value.Kind == ObjectiveKind.Talk))
            {
                string quest = Db.GetObjective(kv.Key).quest.Id;
                DialogueScene scene = Db.DialogueScenes.Get(kv.Value.Targets[0]);
                Assert.Contains(scene.Lines, l => l.Conditions.Objective == kv.Key && l.Conditions.Quest == quest);
            }
        }

        [Fact]
        public void StartAndTurnInRulesComeFromTheDialogue()
        {
            var q = new QuestSystem(Db);
            Assert.Equal("intro_museum", q.StartSceneOf("quest_m00_after_hours"));
            Assert.Equal("npc_constance_wainwright", q.StartSceneOf("quest_m01_dead_mans_letter"));
            Assert.Equal("npc_ruth_ingersoll", q.StartSceneOf("quest_m02_salt_and_silence"));
            Assert.Null(q.StartSceneOf("quest_m03_the_hollow_fields"));
            Assert.Equal("npc_ruth_ingersoll", q.StartSceneOf("quest_m04_the_drowned_church"));
            Assert.Null(q.StartSceneOf("quest_m05_the_tide_bishop"));
            Assert.Equal("npc_dutch_calloway", q.StartSceneOf("quest_s01_the_dark_lamp")); // not Pell's hint line
            Assert.Equal("npc_tom_greeley", q.StartSceneOf("quest_s02_what_the_water_kept"));
            Assert.Equal("npc_ada_thessaly", q.StartSceneOf("quest_s03_a_song_for_ada"));
            Assert.Equal("npc_miriam_coffin", q.StartSceneOf("quest_s04_the_parish_register"));
            Assert.True(q.TurnsInAutomatically("quest_m01_dead_mans_letter"));
            Assert.True(q.TurnsInAutomatically("quest_m05_the_tide_bishop"));
            foreach (string id in new[] { "quest_m02_salt_and_silence", "quest_m03_the_hollow_fields", "quest_m04_the_drowned_church", "quest_s01_the_dark_lamp", "quest_s02_what_the_water_kept", "quest_s03_a_song_for_ada", "quest_s04_the_parish_register" })
                Assert.False(q.TurnsInAutomatically(id), id);
        }

        [Fact]
        public void PrerequisitesFollowDn28()
        {
            var r = new Rig();
            Assert.False(r.Q.CanStart("quest_m01_dead_mans_letter"));
            Force(r, "quest_m00_after_hours");
            Assert.True(r.Q.CanStart("quest_m01_dead_mans_letter"));
            Assert.False(r.Q.TryStart("quest_m02_salt_and_silence"));
            Assert.False(r.Q.CanStart("quest_s01_the_dark_lamp"));
            Force(r, "quest_m01_dead_mans_letter");
            Assert.True(r.Q.TryStart("quest_m02_salt_and_silence"));
            Assert.True(r.Q.CanStart("quest_s01_the_dark_lamp"));
            Assert.True(r.Q.CanStart("quest_s02_what_the_water_kept"));
            Assert.False(r.Q.CanStart("quest_s03_a_song_for_ada"));
            Assert.False(r.Q.CanStart("quest_s04_the_parish_register"));
            Assert.False(r.Q.TryStart("quest_m02_salt_and_silence"), "already active");
        }

        /// <summary>Completes a quest by brute force (objectives in order, then turn-in).</summary>
        private static void Force(Rig r, string questId)
        {
            if (questId == "quest_m01_dead_mans_letter" && !r.Q.CanStart(questId)) Force(r, "quest_m00_after_hours");
            if (r.Q.GetState(questId) == QuestState.NotStarted) Assert.True(r.Q.TryStart(questId), questId);
            foreach (QuestObjective o in Db.Quests.Get(questId).Objectives) r.Q.CompleteObjective(o.Id);
            if (r.Q.GetState(questId) == QuestState.Ready) Assert.True(r.Q.TryTurnIn(questId));
            Assert.Equal(QuestState.Complete, r.Q.GetState(questId));
        }

        [Fact]
        public void M01CompletesFromEventsAndTurnsInAutomatically()
        {
            var r = new Rig();
            const string q = "quest_m01_dead_mans_letter";
            Force(r, "quest_m00_after_hours");
            r.Grants.Clear();
            Assert.True(r.Q.TryStart(q));
            r.Zone("z01_rail_cut");
            r.Kill("enemy_tidebound_dockhand", 2);
            Assert.Equal((2, 3), r.Q.ObjectiveProgress("obj_m01_survive_train"));
            Assert.False(r.Q.IsObjectiveComplete("obj_m01_survive_train"));
            r.Bus.Publish(new OnEntityKilled(null, null, MonsterRarity.Normal, "enemy_tidebound_dockhand", isHallucination: true));
            Assert.False(r.Q.IsObjectiveComplete("obj_m01_survive_train"), "hallucinations don't count");
            r.Kill("enemy_tidebound_dockhand");
            Assert.True(r.Q.IsObjectiveComplete("obj_m01_survive_train"));
            Assert.True(r.Q.IsObjectiveAvailable("obj_m01_find_marsh"));
            Assert.False(r.Q.IsObjectiveAvailable("obj_m01_speak_rook"), "earlier steps open");
            r.Q.NotifyTalkedTo("npc_hollis_marsh");
            Assert.True(r.Q.HasFlag("flag_marsh_dead"));
            Assert.True(r.Q.HasFlag("flag_has_surgery_key"));
            r.Zone("z00_marrow_harbor");
            Assert.True(r.Q.HasFlag("flag_hub_unlocked"));
            Assert.Equal(QuestState.Active, r.Q.GetState(q));
            r.Q.NotifyTalkedTo("npc_delphine_rook");
            Assert.Equal(QuestState.Complete, r.Q.GetState(q));
            Assert.True(r.Q.HasFlag("quest_m01_complete"));
            QuestRewardGrant g = Assert.Single(r.Grants);
            Assert.Equal(q, g.QuestId);
            Assert.Equal(8, g.Xp); // 15 % of 50 (level 1), D72
            Assert.Equal(8, r.Prog.TotalXp);
            Assert.Equal(1, g.TonicCharges);
            Assert.Equal(new[] { "stash" }, g.Unlocks);
            Assert.Equal("generated_item", Assert.Single(g.Items).Kind);
            Assert.Contains(r.Updates, u => u.QuestId == q && u.NewState == QuestState.Ready);
            Assert.Contains(r.Updates, u => u.QuestId == q && u.OldState == QuestState.Ready && u.NewState == QuestState.Complete);
        }

        [Fact]
        public void FactsBeforeTheQuestStartsStillCount()
        {
            var r = new Rig();
            Force(r, "quest_m01_dead_mans_letter");
            r.Zone("z02_saltworks");
            r.PickUp("qitem_casebook");
            Bus(r).Publish(new OnHavenLit("haven_harbourmaster_office"));
            Assert.True(r.Q.HasFlag("flag_saltworks_haven_lit"), "haven flags are world facts");
            Assert.Empty(r.Q.CompletedObjectives("quest_m02_salt_and_silence"));
            Assert.True(r.Q.TryStart("quest_m02_salt_and_silence"));
            var done = r.Q.CompletedObjectives("quest_m02_salt_and_silence");
            Assert.Contains("obj_m02_reach_saltworks", done);
            Assert.Contains("obj_m02_casebook", done);
            Assert.Contains("obj_m02_light_haven", done);
            Assert.True(r.Q.HasFlag("flag_has_casebook"));
        }

        private static EventBus Bus(Rig r) => r.Bus;

        [Fact]
        public void M02ReadyThenTurnInAutoStartsM03()
        {
            var r = new Rig();
            Force(r, "quest_m01_dead_mans_letter");
            const string q = "quest_m02_salt_and_silence";
            Assert.True(r.Q.TryStart(q));
            r.Zone("z02_saltworks");
            r.Bus.Publish(new OnHavenLit("haven_harbourmaster_office"));
            r.Reach("z02_q02");
            Assert.Equal(QuestState.Active, r.Q.GetState(q));
            r.PickUp("qitem_casebook");
            Assert.Equal(QuestState.Ready, r.Q.GetState(q));
            Assert.False(r.Q.IsObjectiveComplete("obj_m02_return"));
            Assert.Equal(QuestState.NotStarted, r.Q.GetState("quest_m03_the_hollow_fields"));
            Assert.True(r.Q.TryTurnIn(q));
            Assert.True(r.Q.IsObjectiveComplete("obj_m02_return"));
            Assert.Equal(QuestState.Active, r.Q.GetState("quest_m03_the_hollow_fields"));
            QuestRewardGrant g = r.Grants.Last();
            Assert.Equal(2, g.Items.Count);
            Assert.Equal(new[] { "wp_saltworks_stair" }, g.Unlocks);
            Assert.False(r.Q.TryTurnIn(q), "twice");
        }

        [Fact]
        public void M03ToM05Chain()
        {
            var r = new Rig();
            Force(r, "quest_m01_dead_mans_letter");
            Force(r, "quest_m02_salt_and_silence");
            const string m03 = "quest_m03_the_hollow_fields";
            Assert.Equal(QuestState.Active, r.Q.GetState(m03));
            r.Zone("z03_hollow_fields");
            r.Q.NotifyTalkedTo("npc_adelaide_voss");
            r.PickUp("qitem_spectroscope_plates");
            r.Kill("enemy_mini_orchard_father");
            Assert.True(r.Q.HasFlag("flag_orchard_father_dead"));
            r.PickUp("qitem_thessaly_shard");
            Assert.Equal(QuestState.Ready, r.Q.GetState(m03));
            Assert.Equal(0, r.Q.PassivePointsEarned);
            r.Q.SetFlag("flag_passive_point_voss");        // line_voss_013: the point lands with the story beat
            Assert.Equal(1, r.Q.PassivePointsEarned);
            Assert.True(r.Q.TryTurnIn(m03));
            Assert.Equal(0, r.Grants.Last().PassivePoints);  // not granted twice
            Assert.Equal(1, r.Q.PassivePointsEarned);

            const string m04 = "quest_m04_the_drowned_church";
            Assert.True(r.Q.TryStart(m04));
            r.Q.NotifyTalkedTo("npc_miriam_coffin");
            r.Zone("z04_st_brine");
            r.Bus.Publish(new OnHavenLit("haven_lady_chapel"));
            r.Q.SetFlag("flag_has_sexton_key");             // line_enc_011 (Eben named)
            Assert.True(r.Q.IsObjectiveComplete("obj_m04_sexton_key"));
            r.Reach("z04u_undercroft");
            r.Kill("enemy_elite_lantern_deacon");
            r.Bus.Publish(new OnLoreRead("lore_crane_sermon_book", 5, true));
            Assert.True(r.Q.HasFlag("flag_read_sermon_book"));
            Assert.True(r.Q.HasFact("pickup:qitem_sermon_book"));
            Assert.Equal(QuestState.Ready, r.Q.GetState(m04));
            Assert.True(r.Q.TryTurnIn(m04));

            const string m05 = "quest_m05_the_tide_bishop";
            Assert.Equal(QuestState.Active, r.Q.GetState(m05));
            r.Zone("z05_cistern");
            Assert.True(r.Q.IsObjectiveAvailable("obj_m05_cylinder"));
            r.Kill("enemy_boss_tide_bishop");
            Assert.Equal(QuestState.Complete, r.Q.GetState(m05)); // optional cylinder skipped; auto turn-in
            Assert.True(r.Q.HasFlag("flag_crane_dead"));
            Assert.True(r.Q.HasFlag("flag_fragment_silenced"));
            Assert.True(r.Q.HasFlag("quest_m05_complete"));
            Assert.False(r.Q.IsObjectiveComplete("obj_m05_cylinder"));
        }

        [Fact]
        public void SideQuestsGrantChoiceDependentRewards()
        {
            foreach (bool clean in new[] { true, false })
            {
                var r = new Rig();
                Force(r, "quest_m01_dead_mans_letter");
                Assert.True(r.Q.TryStart("quest_m02_salt_and_silence"));
                const string s01 = "quest_s01_the_dark_lamp";
                Assert.True(r.Q.TryStart(s01));
                r.Zone("z02b_lighthouse");
                r.Reach("z02b_q01");
                r.Q.NotifyTalkedTo("npc_abijah_lowe");
                Assert.Equal(QuestState.Active, r.Q.GetState(s01));
                r.Q.SetFlag(clean ? "flag_lamp_clean" : "flag_lamp_hue");
                Assert.Equal(QuestState.Ready, r.Q.GetState(s01));
                Assert.True(r.Q.TryTurnIn(s01));
                QuestRewardGrant g = r.Grants.Last();
                Assert.Equal(clean ? 150 : 75, g.Dollars);
                Assert.Equal(1, g.PassivePoints);
                Assert.Equal("uniq_keepers_prism", Assert.Single(g.Items).Unique);
                Assert.Equal(1, r.Q.PassivePointsEarned);
            }

            foreach (bool walked in new[] { true, false })
            {
                var r = new Rig();
                Force(r, "quest_m01_dead_mans_letter");
                Assert.True(r.Q.TryStart("quest_m02_salt_and_silence"));
                const string s02 = "quest_s02_what_the_water_kept";
                Assert.True(r.Q.TryStart(s02));
                r.Reach("z02_q01");
                r.PickUp("qitem_nells_ring");
                Assert.Equal(QuestState.Ready, r.Q.GetState(s02));
                r.Q.SetFlag(walked ? "flag_tom_walked" : "flag_tom_stayed");
                Assert.True(r.Q.TryTurnIn(s02));
                QuestRewardsItem item = Assert.Single(r.Grants.Last().Items);
                if (walked) Assert.Equal("base_trench_knife", item.Base);
                else Assert.Equal("uniq_the_ring_that_came_back", item.Unique);
            }
        }

        [Fact]
        public void S03AndS04()
        {
            var r = new Rig();
            Force(r, "quest_m01_dead_mans_letter");
            Force(r, "quest_m02_salt_and_silence");
            Assert.True(r.Q.TryStart("quest_s03_a_song_for_ada"));
            r.Reach("z03_q02");
            r.PickUp("qitem_music_box");
            Assert.True(r.Q.TryTurnIn("quest_s03_a_song_for_ada"));
            Assert.Single(r.Grants.Last().Items);
            Force(r, "quest_m03_the_hollow_fields");
            Assert.True(r.Q.TryStart("quest_m04_the_drowned_church"));
            Assert.True(r.Q.TryStart("quest_s04_the_parish_register"));
            r.Reach("z04_q02");
            r.PickUp("qitem_parish_register");
            Assert.True(r.Q.HasFlag("flag_register_recovered"));
            Assert.True(r.Q.TryTurnIn("quest_s04_the_parish_register"));
            QuestRewardGrant g = r.Grants.Last();
            Assert.Equal(3, g.ReagentsRandom);
            Assert.Equal("sanity_resistance_pct", Assert.Single(g.PermanentMods).Stat);
            Assert.Equal(new XpRules(Db).QuestXp(r.Prog.Level, mainQuest: false), g.Xp); // side quest 10 % (D72)
        }

        [Fact]
        public void InvalidOperationsAreRejected()
        {
            var r = new Rig();
            Assert.Throws<KeyNotFoundException>(() => r.Q.SetFlag("flag_nope"));
            Assert.Throws<KeyNotFoundException>(() => r.Q.GetState("quest_nope"));
            Assert.Throws<KeyNotFoundException>(() => r.Q.CompleteObjective("obj_nope"));
            Assert.False(r.Q.TryTurnIn("quest_m01_dead_mans_letter"));
            r.Q.CompleteObjective("obj_m01_survive_train"); // quest not active: ignored
            Assert.Empty(r.Q.CompletedObjectives("quest_m01_dead_mans_letter"));
            Assert.Throws<InvalidOperationException>(() => new QuestSystem(Db, null, null, new Dictionary<string, ObjectiveBinding>()));
        }

        [Fact]
        public void SaveRoundTrip()
        {
            var r = new Rig();
            Force(r, "quest_m01_dead_mans_letter");
            Assert.True(r.Q.TryStart("quest_m02_salt_and_silence"));
            Assert.True(r.Q.TryStart("quest_s01_the_dark_lamp"));
            r.Zone("z02_saltworks");
            r.Kill("enemy_mini_orchard_father");
            r.Q.SetFlag("flag_lamp_hue");
            r.Q.ApplyConversation(new Dialogue.ConversationResult("npc_ozias_pell", null, new[] { "line_pell_001" }, true));
            var save = new SaveGame();
            r.Q.WriteTo(save);
            SaveGame loaded = SaveSerializer.Deserialize(SaveSerializer.Serialize(save));

            var q2 = new QuestSystem(Db);
            q2.ReadFrom(loaded);
            foreach (QuestDef q in Db.Quests)
            {
                Assert.Equal(r.Q.GetState(q.Id), q2.GetState(q.Id));
                Assert.Equal(r.Q.CompletedObjectives(q.Id).OrderBy(x => x), q2.CompletedObjectives(q.Id).OrderBy(x => x));
            }
            Assert.Equal(r.Q.Flags, q2.Flags);
            Assert.True(q2.HasMet("npc_ozias_pell"));
            Assert.Equal(1, q2.KillCount("enemy_mini_orchard_father"));
            Assert.True(q2.HasFact("reach:z02_saltworks"));

            loaded.World.Flags.Add("flag_bogus");
            Assert.Throws<InvalidOperationException>(() => q2.ReadFrom(loaded));
        }
    }
}
