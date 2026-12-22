using System;
using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.Data;
using DrownedStar.Core.Dialogue;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Progression;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Rng;
using DrownedStar.Core.World;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class DialogueRunnerTests
    {
        private static GameDatabase Db => TestData.Db;
        private static readonly string[] Classes = { "occult_scholar", "gunfighter", "zealot" };

        /// <summary>A scriptable context: whatever the test puts in it is true.</summary>
        private sealed class FakeContext : IDialogueContext
        {
            public string ClassId { get; set; }
            public SanityState SanityState { get; set; }
            public string CurrentZone { get; set; }
            public readonly Dictionary<string, QuestState> States = new Dictionary<string, QuestState>();
            public readonly HashSet<string> Flags = new HashSet<string>();
            public readonly HashSet<string> ObjectivesDone = new HashSet<string>();
            public readonly HashSet<string> ObjectivesOpen = new HashSet<string>();
            public readonly HashSet<string> Met = new HashSet<string>();
            public readonly List<ConversationResult> Results = new List<ConversationResult>();
            public QuestState GetQuestState(string q) => States.TryGetValue(q, out var s) ? s : QuestState.NotStarted;
            public bool CanStartQuest(string q) => true;
            public bool HasFlag(string f) => Flags.Contains(f);
            public bool IsObjectiveComplete(string o) => ObjectivesDone.Contains(o);
            public bool IsObjectiveAvailable(string o) => ObjectivesOpen.Contains(o);
            public bool HasMet(string s) => Met.Contains(s);
            public void SetFlag(string f) => Flags.Add(f);
            public void OnConversationFinished(ConversationResult r) => Results.Add(r);
        }

        private static FakeContext ContextFor(DialogueLine entry, string classId, IEnumerable<string> extraFlags)
        {
            DialogueConditions c = entry.Conditions;
            var ctx = new FakeContext { ClassId = classId, CurrentZone = c.Zone };
            if (c.Quest != null) ctx.States[c.Quest] = c.State != null ? QuestStates.Parse(c.State) : QuestState.Active;
            if (c.Objective != null) { ctx.ObjectivesOpen.Add(c.Objective); ctx.ObjectivesDone.Add(c.Objective); }
            if (c.SanityState != null) ctx.SanityState = (SanityState)Array.IndexOf(new[] { "lucid", "unsettled", "fractured", "mad", "breakdown" }, c.SanityState);
            foreach (string f in extraFlags) ctx.Flags.Add(f);
            if (c.Flag != null) ctx.Flags.Add(c.Flag);
            if (c.FlagNot != null) ctx.Flags.Remove(c.FlagNot);
            if (c.FirstMeeting == false) ctx.Met.Add(Db.GetSceneOfLine(entry.Id).Id);
            return ctx;
        }

        private static IEnumerable<string> StartLines(DialogueScene s)
        {
            var targets = new HashSet<string>(s.Lines.Where(l => l.Next != null).Select(l => l.Next).Concat(s.Lines.SelectMany(l => l.Choices.Select(c => c.Next))));
            for (int i = 0; i < s.Lines.Count; i++)
            {
                DialogueLine l = s.Lines[i];
                if (targets.Contains(l.Id)) continue;
                bool blockStart = i == 0 || s.Lines[i - 1].End || !SameKey(s.Lines[i - 1], l);
                if (blockStart || l.Conditions.Trigger != null || l.Conditions.Class != null) yield return l.Id;
            }
        }

        private static bool SameKey(DialogueLine a, DialogueLine b) =>
            a.Conditions.Quest == b.Conditions.Quest && a.Conditions.State == b.Conditions.State && a.Conditions.Trigger == b.Conditions.Trigger;

        /// <summary>Runs one conversation from <paramref name="entry"/> following <paramref name="path"/> choices; returns the shown lines and the choice counts met.</summary>
        private static (List<string> lines, List<int> choiceCounts) Run(DialogueLine entry, string classId, IEnumerable<string> flags, IReadOnlyList<int> path)
        {
            FakeContext ctx = ContextFor(entry, classId, flags);
            var runner = new DialogueRunner(Db, ctx);
            runner.StartAt(entry.Id, entry.Conditions.Enemy);
            var lines = new List<string>();
            var counts = new List<int>();
            int steps = 0, pi = 0;
            while (runner.IsActive)
            {
                Assert.True(++steps < 300, "no end after 300 lines from " + entry.Id);
                DialogueLine cur = runner.CurrentLine;
                Assert.NotNull(cur);
                Assert.False(string.IsNullOrWhiteSpace(runner.Text), cur.Id + " has no text");
                Assert.NotNull(runner.SpeakerName);
                lines.Add(cur.Id);
                if (cur.Choices.Count > 0)
                {
                    counts.Add(cur.Choices.Count);
                    runner.Choose(pi < path.Count ? path[pi] : 0);
                    pi++;
                }
                else runner.Advance();
            }
            ConversationResult r = Assert.Single(ctx.Results);
            Assert.True(r.Finished);
            Assert.Equal(lines, r.PlayedLineIds);
            return (lines, counts);
        }

        private static IEnumerable<List<string>> FlagCombos(DialogueScene s, DialogueLine entry)
        {
            var flags = s.Lines.Where(l => SameKey(l, entry)).SelectMany(l => new[] { l.Conditions.Flag, l.Conditions.FlagNot })
                .Where(f => f != null && f != entry.Conditions.Flag && f != entry.Conditions.FlagNot).Distinct().ToList();
            Assert.True(flags.Count <= 6, "too many flag branches in " + s.Id);
            for (int mask = 0; mask < 1 << flags.Count; mask++)
                yield return flags.Where((f, i) => (mask & (1 << i)) != 0).ToList();
        }

        [Fact]
        public void EveryLineOfEveryScenePlaysFromSomeEntryWithNoDeadEnds()
        {
            var reached = new HashSet<string>();
            int runs = 0;
            foreach (DialogueScene s in Db.DialogueScenes)
                foreach (string entryId in StartLines(s))
                {
                    DialogueLine entry = Db.DialogueLines.Get(entryId);
                    foreach (string cls in Classes)
                    {
                        if (entry.Conditions.Class != null && entry.Conditions.Class != cls) continue;
                        foreach (List<string> flags in FlagCombos(s, entry))
                        {
                            // Depth-first over every choice path.
                            var stack = new Stack<List<int>>();
                            stack.Push(new List<int>());
                            while (stack.Count > 0)
                            {
                                List<int> path = stack.Pop();
                                (List<string> lines, List<int> counts) = Run(entry, cls, flags, path);
                                runs++;
                                foreach (string id in lines)
                                {
                                    reached.Add(id);
                                    string lineClass = Db.DialogueLines.Get(id).Conditions.Class;
                                    Assert.True(lineClass == null || lineClass == cls || id == entryId, id + " (" + lineClass + ") played for " + cls);
                                }
                                for (int d = path.Count; d < counts.Count; d++)
                                    for (int c = 1; c < counts[d]; c++)
                                    {
                                        var p = new List<int>(path);
                                        while (p.Count < d) p.Add(0);
                                        p.Add(c);
                                        stack.Push(p);
                                    }
                            }
                        }
                    }
                }
            Assert.True(runs > 100);
            var unreached = Db.DialogueLines.Select(l => l.Id).Where(id => !reached.Contains(id)).ToList();
            Assert.True(unreached.Count == 0, "lines never played: " + string.Join(", ", unreached));
        }

        [Fact]
        public void EveryTalkSceneHasAMatchingEntryForEachOfItsQuestStates()
        {
            // For each (quest, state) block in an NPC scene, a context in that state finds an entry for every class.
            foreach (DialogueScene s in Db.DialogueScenes.Where(x => Db.Npcs.Contains(x.Id)))
                foreach (DialogueLine l in s.Lines.Where(l => l.Conditions.Trigger == null && l.Conditions.Class == null))
                {
                    if (!StartLines(s).Contains(l.Id)) continue;
                    foreach (string cls in Classes)
                    {
                        FakeContext ctx = ContextFor(l, cls, Array.Empty<string>());
                        var runner = new DialogueRunner(Db, ctx);
                        Assert.NotNull(runner.FindEntry(s.Id));
                    }
                }
        }

        // ------------------------------------------------------------------ with the real quest system

        private sealed class Rig
        {
            public readonly EventBus Bus = new EventBus();
            public readonly QuestSystem Q;
            public readonly WorldState W;
            public readonly DialogueRunner D;
            public readonly QuestDialogueContext Ctx;
            public SanityState Sanity = SanityState.Lucid;

            public Rig(string cls = "gunfighter", IRandom rng = null)
            {
                Q = new QuestSystem(Db, Bus, new CharacterProgression(new XpRules(Db), Bus));
                W = new WorldState(Db, Q, Bus);
                Ctx = new QuestDialogueContext(Q, W, cls, () => Sanity);
                D = new DialogueRunner(Db, Ctx, Bus, rng);
            }

            public List<string> Play(string scene, int choice = 0)
            {
                Assert.True(D.TryStartScene(scene), scene);
                var lines = new List<string>();
                while (D.IsActive)
                {
                    lines.Add(D.CurrentLineId);
                    if (D.Choices.Count > 0) D.Choose(choice); else D.Advance();
                }
                return lines;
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
        public void TheMuseumStartsTheStoryAndTheCuratorSendsThePlayerOn()
        {
            foreach (string cls in Classes)
            {
                var r = new Rig(cls);
                Assert.Equal(4, r.Play("intro_museum").Count);
                Assert.Equal(QuestState.Active, r.Q.GetState("quest_m00_after_hours"));
                Assert.Equal(5, r.Play("npc_amos_tilley").Count);
                Assert.True(r.Q.HasFlag("flag_watchman_spoke"));
                Assert.Single(r.Play("npc_amos_tilley"));
                r.Q.SetFlag("flag_armed");
                r.Q.NotifyReached("z00a_upper");
                r.Q.SetFlag("flag_awakened");
                List<string> awake = r.Play("intro_awakening");
                Assert.Equal(2, awake.Count);
                Assert.All(awake, id => Assert.Equal(cls, Db.DialogueLines.Get(id).Conditions.Class));
                Assert.Equal(Db.Classes.Get(cls).Name, r.D.SpeakerDisplayName("player"));
                Assert.Equal(4, r.Play("npc_constance_wainwright").Count);
                Assert.Equal(QuestState.Complete, r.Q.GetState("quest_m00_after_hours"));
                Assert.Equal(QuestState.NotStarted, r.Q.GetState("quest_m01_dead_mans_letter"));
                Assert.Equal(8, r.Play("npc_constance_wainwright").Count);
                Assert.Equal(QuestState.Active, r.Q.GetState("quest_m01_dead_mans_letter"));
                Assert.True(r.Q.HasFlag("flag_has_letter"));
                r.W.PlaceIn("z01_rail_cut");
                Assert.Equal(2, r.Play("intro_arrival").Count);
                Assert.Equal(2, r.Play("npc_amos_tilley").Count); // alive, and none the wiser
                foreach (string npc in new[] { "npc_silas_penhallow", "npc_winifred_oakes" }) r.Play(npc);
                Assert.True(r.D.CanTalkTo("npc_winifred_oakes"));
            }
        }

        [Fact]
        public void CurrentLineExposesVoKeySpeakerAndText()
        {
            var r = new Rig("zealot");
            Assert.True(r.D.TryStartScene("intro_museum"));
            Assert.Equal("line_intro_museum_001", r.D.CurrentLineId);
            Assert.Equal("narrator", r.D.SpeakerId);
            Assert.Equal("", r.D.SpeakerName);
            Assert.Equal(Db.DialogueLines.Get("line_intro_museum_001").Text, r.D.Text);
            Assert.Throws<InvalidOperationException>(() => r.D.TryStartScene("npc_delphine_rook"));
            r.D.Cancel();
            Assert.False(r.D.IsActive);
            Assert.Equal(QuestState.NotStarted, r.Q.GetState("quest_m00_after_hours")); // cancelled: no start
            r.Force("quest_m00_after_hours");
            Assert.True(r.D.TryStartScene("npc_constance_wainwright"));
            r.D.Advance();
            Assert.Equal("npc_edmund_whitcombe", r.D.SpeakerId);
            Assert.Equal(Db.Npcs.Get("npc_edmund_whitcombe").Name, r.D.SpeakerName);
        }

        [Fact]
        public void ChoicesSetFlagsAndBadInputThrows()
        {
            var r = new Rig();
            r.Force("quest_m01_dead_mans_letter");
            r.Force("quest_m02_salt_and_silence");
            Assert.True(r.Q.TryStart("quest_s01_the_dark_lamp"));
            r.Q.NotifyReached("z02b_lighthouse");
            r.Q.NotifyReached("z02b_q01");
            Assert.True(r.D.TryTalkTo("npc_abijah_lowe"));
            while (r.D.Choices.Count == 0) r.D.Advance();
            Assert.Throws<InvalidOperationException>(() => r.D.Advance());
            Assert.Throws<ArgumentOutOfRangeException>(() => r.D.Choose(5));
            r.D.Choose(1);
            Assert.Equal("line_lowe_007", r.D.CurrentLineId);
            Assert.True(r.Q.HasFlag("flag_lamp_hue"));
            while (r.D.IsActive) r.D.Advance();
            Assert.True(r.Q.HasFlag("flag_abijah_met"));
            Assert.Equal(QuestState.Ready, r.Q.GetState("quest_s01_the_dark_lamp"));
            List<string> turnIn = r.Play("npc_dutch_calloway");
            Assert.Equal(new[] { "line_dutch_011", "line_dutch_012", "line_dutch_013" }, turnIn);
            Assert.Equal(QuestState.Complete, r.Q.GetState("quest_s01_the_dark_lamp"));
            Assert.Equal(new[] { "line_dutch_014" }, r.Play("npc_dutch_calloway"));
        }

        [Fact]
        public void OffersWaitForPrerequisitesAndTurnInsWinPriority()
        {
            var r = new Rig();
            r.Force("quest_m01_dead_mans_letter");
            Assert.False(r.D.CanTalkTo("npc_ada_thessaly"));
            Assert.False(r.D.CanTalkTo("npc_miriam_coffin"));
            r.Force("quest_m02_salt_and_silence");
            r.Force("quest_m03_the_hollow_fields");
            Assert.True(r.Q.HasFlag("flag_has_thessaly_shard"));
            Assert.Equal("line_ingersoll_017", r.D.FindEntry("npc_ruth_ingersoll").Id);
            r.Play("npc_ruth_ingersoll");
            Assert.Equal(QuestState.Active, r.Q.GetState("quest_m04_the_drowned_church"));
            Assert.Equal("line_miriam_001", r.D.FindEntry("npc_miriam_coffin").Id);
            r.Play("npc_miriam_coffin");
            Assert.True(r.Q.IsObjectiveComplete("obj_m04_speak_miriam"));
            Assert.Equal("line_miriam_010", r.D.FindEntry("npc_miriam_coffin").Id); // the s04 offer beats the idle line
            r.Play("npc_miriam_coffin");
            Assert.Equal(QuestState.Active, r.Q.GetState("quest_s04_the_parish_register"));
            Assert.Equal("line_miriam_009", r.D.FindEntry("npc_miriam_coffin").Id);
            r.Q.NotifyReached("z04_q02");
            r.Q.NotifyPickedUp("qitem_parish_register");
            Assert.Equal("line_miriam_013", r.D.FindEntry("npc_miriam_coffin").Id); // turn-in beats m04 idle
        }

        [Fact]
        public void FirstMeetingPlaysOnce()
        {
            var r = new Rig();
            r.Force("quest_m01_dead_mans_letter");
            Assert.Equal(new[] { "line_pell_001", "line_pell_002" }, r.Play("npc_ozias_pell"));
            Assert.False(r.D.CanTalkTo("npc_ozias_pell"));
            r.Q.SetFlag("flag_lamp_clean");
            Assert.Equal(new[] { "line_pell_011" }, r.Play("npc_ozias_pell"));
        }

        [Fact]
        public void PellsHintDoesNotStartTheDarkLamp()
        {
            var r = new Rig();
            r.Force("quest_m01_dead_mans_letter");
            r.Play("npc_ozias_pell");
            Assert.True(r.Q.TryStart("quest_m02_salt_and_silence"));
            r.Q.SetFlag("flag_has_casebook");
            Assert.Equal(new[] { "line_pell_012" }, r.Play("npc_ozias_pell"));
            Assert.Equal(QuestState.NotStarted, r.Q.GetState("quest_s01_the_dark_lamp"));
        }

        [Fact]
        public void BarkPoolsFilterByClassAndSanityAndAvoidRepeats()
        {
            var r = new Rig("occult_scholar", new Pcg32(3, 3));
            r.Sanity = SanityState.Mad;
            string last = null;
            var seen = new HashSet<string>();
            for (int i = 0; i < 20; i++)
            {
                Assert.True(r.D.TryPlayTrigger("low_sanity"));
                DialogueLine l = r.D.CurrentLine;
                Assert.Equal("occult_scholar", l.Conditions.Class);
                Assert.Equal("mad", l.Conditions.SanityState);
                Assert.NotEqual(last, l.Id);
                last = l.Id;
                seen.Add(l.Id);
                r.D.Advance();
                Assert.False(r.D.IsActive, "a bark is one line");
            }
            Assert.Equal(Db.DialogueLines.Count(l => l.Conditions.Trigger == "low_sanity" && l.Conditions.Class == "occult_scholar" && l.Conditions.SanityState == "mad"), seen.Count);
            r.Sanity = SanityState.Lucid;
            Assert.False(r.D.TryPlayTrigger("low_sanity"));
        }

        [Fact]
        public void BossPrefightIsASequenceWithClassLines()
        {
            foreach (string cls in Classes)
            {
                var r = new Rig(cls);
                foreach (string q in new[] { "quest_m01_dead_mans_letter", "quest_m02_salt_and_silence", "quest_m03_the_hollow_fields", "quest_m04_the_drowned_church" }) r.Force(q);
                Assert.Equal(QuestState.Active, r.Q.GetState("quest_m05_the_tide_bishop"));
                Assert.True(r.D.TryPlayTrigger("boss_prefight", "boss_tide_bishop"));
                var lines = new List<string>();
                while (r.D.IsActive) { lines.Add(r.D.CurrentLineId); r.D.Advance(); }
                Assert.Equal("line_crane_001", lines[0]);
                Assert.Equal("line_crane_008", lines[lines.Count - 1]);
                Assert.Contains(lines, id => Db.DialogueLines.Get(id).Conditions.Class == cls);
                Assert.DoesNotContain(lines, id => Db.DialogueLines.Get(id).Conditions.Class is string c && c != cls);
            }
        }

        [Fact]
        public void BossDeathPlaysTheClassLineThenTheFlagSettingNarratorLine()
        {
            foreach (string cls in Classes)
            {
                var r = new Rig(cls);
                foreach (string q in new[] { "quest_m01_dead_mans_letter", "quest_m02_salt_and_silence", "quest_m03_the_hollow_fields", "quest_m04_the_drowned_church" }) r.Force(q);
                Assert.True(r.D.TryPlayTrigger("boss_death", "boss_tide_bishop"));
                var lines = new List<string>();
                while (r.D.IsActive) { lines.Add(r.D.CurrentLineId); r.D.Advance(); }
                Assert.Equal(2, lines.Count);
                Assert.Equal(cls, Db.DialogueLines.Get(lines[0]).Conditions.Class);
                Assert.Equal("line_crane_030", lines[1]);
                Assert.True(r.Ctx.HasFlag("flag_crane_dead"));
                Assert.True(r.Ctx.HasFlag("flag_fragment_silenced"));
            }
        }

        [Fact]
        public void EnemyBarksNeedTheEnemy()
        {
            var r = new Rig();
            Assert.False(r.D.TryPlayTrigger("enemy_bark", null, "enemy_gill_gutter"));
            Assert.True(r.D.TryPlayTrigger("enemy_bark", null, "enemy_hearer"));
            Assert.Equal("enemy_hearer", r.D.SpeakerId);
        }
    }
}
