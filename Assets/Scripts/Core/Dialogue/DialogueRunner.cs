using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Rng;

namespace DrownedStar.Core.Dialogue
{
    /// <summary>
    /// Plays dialogue scenes (Assets/Data/dialogue) following ACT1_STORY §0:
    /// <list type="bullet">
    /// <item>A <b>block</b> is a run of consecutive lines with the same (<c>quest</c>, <c>state</c>, <c>trigger</c>) key.
    /// The other condition keys (<c>class</c>, <c>flag</c>, <c>flag_not</c>, <c>objective</c>, <c>sanity_state</c>, <c>zone</c>,
    /// <c>enemy</c>, <c>first_meeting</c>) filter single lines inside a block.</item>
    /// <item>Talking picks an <b>entry</b> (first line of a block, or a line after an <c>end</c> line, never a <c>next</c>/choice
    /// target) whose conditions match. Priority: <c>ready</c> (turn-in) &gt; <c>not_started</c> (offer) &gt; <c>active</c> &gt;
    /// <c>complete</c> &gt; unconditioned; then more condition keys; then file order.</item>
    /// <item>Lines play in order (skipping lines whose filters fail) until <c>end</c>, a line of another block, or the end
    /// of the file; <c>next</c> and choices jump. <c>sets_flags</c> apply when a line is shown.</item>
    /// <item><c>state: not_started</c> matches only while the quest can start (prerequisites met).
    /// <c>objective</c> naming a step of the line's own quest matches while that step is open
    /// (<see cref="IDialogueContext.IsObjectiveAvailable"/>); naming another quest's step it matches once that step is done.</item>
    /// <item>Trigger groups with an <c>end</c> line or choices play as a sequence; others are bark pools: one random matching
    /// line, avoiding an immediate repeat.</item>
    /// </list>
    /// The current line id is the VO lookup key. Not thread-safe; one conversation at a time.
    /// </summary>
    public sealed class DialogueRunner
    {
        private const int MaxStepsPerConversation = 1000;

        private readonly GameDatabase _db;
        private readonly IDialogueContext _ctx;
        private readonly IEventBus _bus;
        private readonly IRandom _rng;
        private readonly Dictionary<string, SceneIndex> _scenes = new Dictionary<string, SceneIndex>(StringComparer.Ordinal);
        private readonly Dictionary<string, string> _lastPoolPick = new Dictionary<string, string>(StringComparer.Ordinal);
        private readonly List<string> _played = new List<string>();
        private SceneIndex _scene;
        private int _index;
        private bool _poolLine;
        private string _trigger;
        private string _enemy;
        private string _startScene;

        private sealed class SceneIndex
        {
            public DialogueScene Scene;
            public readonly Dictionary<string, int> IndexOf = new Dictionary<string, int>(StringComparer.Ordinal);
            public readonly HashSet<string> Targets = new HashSet<string>(StringComparer.Ordinal);
            public readonly List<int> Entries = new List<int>();
        }

        /// <summary>Creates a runner.</summary>
        /// <param name="db">Loaded data.</param>
        /// <param name="context">Game state view.</param>
        /// <param name="bus">Event bus for <see cref="OnDialogueLineShown"/>/<see cref="OnDialogueEnded"/>, or null.</param>
        /// <param name="rng">Random stream for bark pools, or null (pools then cycle in file order).</param>
        public DialogueRunner(GameDatabase db, IDialogueContext context, IEventBus bus = null, IRandom rng = null)
        {
            _db = db ?? throw new ArgumentNullException(nameof(db));
            _ctx = context ?? throw new ArgumentNullException(nameof(context));
            _bus = bus;
            _rng = rng;
            foreach (DialogueScene s in db.DialogueScenes) _scenes[s.Id] = BuildIndex(s);
        }

        private static SceneIndex BuildIndex(DialogueScene s)
        {
            var si = new SceneIndex { Scene = s };
            for (int i = 0; i < s.Lines.Count; i++)
            {
                DialogueLine l = s.Lines[i];
                si.IndexOf[l.Id] = i;
                if (l.Next != null) si.Targets.Add(l.Next);
                foreach (DialogueChoice c in l.Choices) si.Targets.Add(c.Next);
            }
            for (int i = 0; i < s.Lines.Count; i++)
            {
                DialogueLine l = s.Lines[i];
                if (si.Targets.Contains(l.Id)) continue;
                if (i == 0 || s.Lines[i - 1].End || !SameBlock(s.Lines[i - 1], l)) si.Entries.Add(i);
            }
            return si;
        }

        /// <summary>True while a conversation is running.</summary>
        public bool IsActive { get; private set; }

        /// <summary>Raised when a conversation ends (after the context was told).</summary>
        public event Action<ConversationResult> Ended;

        /// <summary>The line on screen, or null.</summary>
        public DialogueLine CurrentLine => IsActive ? _scene.Scene.Lines[_index] : null;

        /// <summary>Current line id (VO lookup key), or null.</summary>
        public string CurrentLineId => CurrentLine?.Id;

        /// <summary>Scene of the current line, or null.</summary>
        public string CurrentSceneId => IsActive ? _scene.Scene.Id : null;

        /// <summary>Speaker id of the current line (npc id, enemy id, <c>player</c>, <c>narrator</c> or <c>whisper</c>), or null.</summary>
        public string SpeakerId => CurrentLine?.Speaker;

        /// <summary>Display name of the current speaker (NPC/enemy name, the class name for <c>player</c>, empty for narrator/whisper).</summary>
        public string SpeakerName => CurrentLine == null ? null : SpeakerDisplayName(CurrentLine.Speaker);

        /// <summary>Subtitle text of the current line, or null.</summary>
        public string Text => CurrentLine?.Text;

        /// <summary>Choices on the current line (empty when the player just advances).</summary>
        public IReadOnlyList<DialogueChoice> Choices => CurrentLine != null ? (IReadOnlyList<DialogueChoice>)CurrentLine.Choices : Array.Empty<DialogueChoice>();

        /// <summary>Line ids shown so far in this conversation.</summary>
        public IReadOnlyList<string> PlayedLines => _played;

        /// <summary>Display name for a speaker id.</summary>
        public string SpeakerDisplayName(string speaker)
        {
            if (speaker == null) return null;
            if (_db.Npcs.TryGet(speaker, out NpcDef npc)) return npc.Name;
            if (_db.Enemies.TryGet(speaker, out EnemyDef e)) return e.Name;
            if (speaker == "player") return _db.Classes.TryGet(_ctx.ClassId ?? "", out ClassDef c) ? c.Name : "";
            return "";
        }

        // ------------------------------------------------------------------ starting

        /// <summary>The entry line a talk-to would start with now, or null when the scene has nothing to say.</summary>
        public DialogueLine FindEntry(string sceneId)
        {
            if (sceneId == null || !_scenes.TryGetValue(sceneId, out SceneIndex si)) return null;
            int best = -1, bestRank = int.MaxValue, bestKeys = -1;
            foreach (int i in si.Entries)
            {
                DialogueLine l = si.Scene.Lines[i];
                if (l.Conditions.Trigger != null || !Matches(l, si.Scene.Id, null)) continue;
                int rank = StateRank(l.Conditions.State);
                int keys = KeyCount(l.Conditions);
                if (rank < bestRank || (rank == bestRank && keys > bestKeys))
                {
                    best = i; bestRank = rank; bestKeys = keys;
                }
            }
            return best < 0 ? null : si.Scene.Lines[best];
        }

        /// <summary>True when talking to the NPC (scene id = npc id) would start a conversation.</summary>
        public bool CanTalkTo(string npcOrSceneId) => FindEntry(npcOrSceneId) != null;

        /// <summary>Starts a talk-to conversation with an NPC (the scene id equals the npc id).</summary>
        public bool TryTalkTo(string npcId) => TryStartScene(npcId);

        /// <summary>Starts a talk-to conversation in a scene (NPC scenes, <c>intro_arrival</c>, the phonograph). Returns false if nothing matches.</summary>
        /// <exception cref="InvalidOperationException">A conversation is already running.</exception>
        public bool TryStartScene(string sceneId)
        {
            EnsureIdle();
            DialogueLine entry = FindEntry(sceneId);
            if (entry == null) return false;
            Begin(_scenes[sceneId], _scenes[sceneId].IndexOf[entry.Id], null, null, false);
            return true;
        }

        /// <summary>
        /// Starts at a specific line, ignoring its conditions (cutscenes, debug tools, the QA bot). A trigger line outside a
        /// sequence plays alone, like a bark.
        /// </summary>
        /// <param name="lineId">Line to show first.</param>
        /// <param name="enemyId">Enemy speaking (for <c>conditions.enemy</c> on later lines), or null.</param>
        /// <exception cref="KeyNotFoundException">Unknown line id.</exception>
        /// <exception cref="InvalidOperationException">A conversation is already running.</exception>
        public void StartAt(string lineId, string enemyId = null)
        {
            EnsureIdle();
            DialogueScene s = _db.GetSceneOfLine(lineId);
            SceneIndex si = _scenes[s.Id];
            int i = si.IndexOf[lineId];
            string trigger = s.Lines[i].Conditions.Trigger;
            Begin(si, i, trigger, enemyId, trigger != null && !IsSequenceGroup(s, i));
        }

        /// <summary>
        /// Plays a trigger (<c>boss_prefight</c>, <c>greeting</c>, <c>low_sanity</c>, ...). Sequences (groups with an <c>end</c>
        /// or choices) start at their first matching line; pools show one random matching line.
        /// </summary>
        /// <param name="trigger">Trigger id (dialogue schema enum).</param>
        /// <param name="sceneId">Limit to one scene, or null for every scene.</param>
        /// <param name="enemyId">Enemy speaking, for <c>conditions.enemy</c>, or null.</param>
        /// <returns>False if no line matches.</returns>
        /// <exception cref="InvalidOperationException">A conversation is already running.</exception>
        public bool TryPlayTrigger(string trigger, string sceneId = null, string enemyId = null)
        {
            EnsureIdle();
            if (trigger == null) throw new ArgumentNullException(nameof(trigger));
            var candidates = new List<(SceneIndex si, int index)>();
            foreach (DialogueScene s in _db.DialogueScenes)
            {
                if (sceneId != null && s.Id != sceneId) continue;
                SceneIndex si = _scenes[s.Id];
                for (int i = 0; i < s.Lines.Count; i++)
                {
                    DialogueLine l = s.Lines[i];
                    if (enemyId != null && l.Speaker != enemyId && _db.Enemies.Contains(l.Speaker)) continue; // another enemy's line
                    if (l.Conditions.Trigger == trigger && !si.Targets.Contains(l.Id) && Matches(l, s.Id, enemyId)) candidates.Add((si, i));
                }
            }
            if (candidates.Count == 0) return false;

            (SceneIndex first, int firstIndex) = candidates[0];
            if (IsSequenceGroup(first.Scene, firstIndex))
            {
                Begin(first, firstIndex, trigger, enemyId, false);
                return true;
            }

            string poolKey = trigger + "|" + (sceneId ?? "") + "|" + (enemyId ?? "");
            _lastPoolPick.TryGetValue(poolKey, out string last);
            var pool = new List<(SceneIndex si, int index)>();
            foreach (var c in candidates) if (candidates.Count == 1 || c.si.Scene.Lines[c.index].Id != last) pool.Add(c);
            (SceneIndex pickScene, int pickIndex) pick;
            if (_rng != null) pick = pool[_rng.NextInt(0, pool.Count)];
            else
            {
                int at = 0;
                for (int i = 0; i < candidates.Count; i++) if (candidates[i].si.Scene.Lines[candidates[i].index].Id == last) at = (i + 1) % candidates.Count;
                pick = candidates[at];
            }
            _lastPoolPick[poolKey] = pick.pickScene.Scene.Lines[pick.pickIndex].Id;
            Begin(pick.pickScene, pick.pickIndex, trigger, enemyId, true);
            return true;
        }

        private static bool IsSequenceGroup(DialogueScene s, int start)
        {
            DialogueLine first = s.Lines[start];
            int a = start, b = start;
            while (a > 0 && SameBlock(s.Lines[a - 1], first)) a--;
            while (b + 1 < s.Lines.Count && SameBlock(s.Lines[b + 1], first)) b++;
            for (int i = a; i <= b; i++) if (s.Lines[i].End || s.Lines[i].Choices.Count > 0 || s.Lines[i].Next != null) return true;
            return false;
        }

        // ------------------------------------------------------------------ advancing

        /// <summary>Moves past a line without choices: follows <c>next</c>, plays the next matching line of the block, or ends.</summary>
        /// <exception cref="InvalidOperationException">No conversation, or the line has choices (use <see cref="Choose"/>).</exception>
        public void Advance()
        {
            if (!IsActive) throw new InvalidOperationException("No conversation is running.");
            DialogueLine cur = CurrentLine;
            if (cur.Choices.Count > 0) throw new InvalidOperationException("Line '" + cur.Id + "' has choices; call Choose.");
            if (_poolLine || cur.End) { Finish(true); return; }
            if (cur.Next != null) { Jump(cur.Next); return; }
            DialogueScene s = _scene.Scene;
            for (int i = _index + 1; i < s.Lines.Count; i++)
            {
                DialogueLine l = s.Lines[i];
                if (!SameBlock(cur, l)) break;
                if (Matches(l, _startScene, _enemy)) { Enter(_scene, i); return; }
            }
            Finish(true);
        }

        /// <summary>Picks a choice on the current line and shows the line it leads to.</summary>
        /// <exception cref="InvalidOperationException">No conversation running.</exception>
        /// <exception cref="ArgumentOutOfRangeException">Bad choice index.</exception>
        public void Choose(int choiceIndex)
        {
            if (!IsActive) throw new InvalidOperationException("No conversation is running.");
            List<DialogueChoice> choices = CurrentLine.Choices;
            if (choiceIndex < 0 || choiceIndex >= choices.Count)
                throw new ArgumentOutOfRangeException(nameof(choiceIndex), choiceIndex, "Line '" + CurrentLine.Id + "' has " + choices.Count + " choices.");
            Jump(choices[choiceIndex].Next);
        }

        /// <summary>Ends the conversation early (player walked away). Flags already shown stay set; nothing else is applied.</summary>
        public void Cancel()
        {
            if (IsActive) Finish(false);
        }

        // ------------------------------------------------------------------ internals

        private void EnsureIdle()
        {
            if (IsActive) throw new InvalidOperationException("A conversation is already running (line '" + CurrentLineId + "').");
        }

        private void Begin(SceneIndex si, int index, string trigger, string enemyId, bool pool)
        {
            _played.Clear();
            _trigger = trigger;
            _enemy = enemyId;
            _poolLine = pool;
            _startScene = si.Scene.Id;
            IsActive = true;
            Enter(si, index);
        }

        private void Jump(string lineId)
        {
            DialogueScene s = _db.GetSceneOfLine(lineId);
            SceneIndex si = _scenes[s.Id];
            Enter(si, si.IndexOf[lineId]);
        }

        private void Enter(SceneIndex si, int index)
        {
            if (_played.Count >= MaxStepsPerConversation)
                throw new InvalidOperationException("Dialogue loop: more than " + MaxStepsPerConversation + " lines in one conversation (scene '" + si.Scene.Id + "').");
            _scene = si;
            _index = index;
            DialogueLine l = si.Scene.Lines[index];
            _played.Add(l.Id);
            foreach (string f in l.SetsFlags) _ctx.SetFlag(f);
            _bus?.Publish(new OnDialogueLineShown(l.Id, si.Scene.Id));
        }

        private void Finish(bool finished)
        {
            var result = new ConversationResult(_startScene, _trigger, _played.ToArray(), finished);
            IsActive = false;
            _scene = null;
            _ctx.OnConversationFinished(result);
            _bus?.Publish(new OnDialogueEnded(result));
            Ended?.Invoke(result);
        }

        private static bool SameBlock(DialogueLine a, DialogueLine b)
        {
            DialogueConditions x = a.Conditions, y = b.Conditions;
            return x.Quest == y.Quest && x.State == y.State && x.Trigger == y.Trigger;
        }

        private static int StateRank(string state)
        {
            switch (state)
            {
                case "ready": return 0;
                case "not_started": return 1;
                case "active": return 2;
                case "complete": return 3;
                default: return 4;
            }
        }

        private static int KeyCount(DialogueConditions c)
        {
            int n = 0;
            if (c.Quest != null) n++;
            if (c.State != null) n++;
            if (c.Objective != null) n++;
            if (c.Class != null) n++;
            if (c.Flag != null) n++;
            if (c.FlagNot != null) n++;
            if (c.SanityState != null) n++;
            if (c.Zone != null) n++;
            if (c.Enemy != null) n++;
            if (c.FirstMeeting != null) n++;
            return n;
        }

        /// <summary>True when every condition of the line except <c>trigger</c> holds now.</summary>
        /// <param name="line">The line.</param>
        /// <param name="sceneId">Scene being played (for <c>first_meeting</c>).</param>
        /// <param name="enemyId">Enemy speaking, or null.</param>
        public bool Matches(DialogueLine line, string sceneId, string enemyId)
        {
            DialogueConditions c = line.Conditions;
            if (c.Quest != null)
            {
                QuestState state = _ctx.GetQuestState(c.Quest);
                if (c.State != null)
                {
                    QuestState want = QuestStates.Parse(c.State);
                    if (state != want) return false;
                    if (want == QuestState.NotStarted && !_ctx.CanStartQuest(c.Quest)) return false;
                }
                else if (state == QuestState.NotStarted) return false;
            }
            if (c.Objective != null)
            {
                string objQuest = _db.GetObjective(c.Objective).quest.Id;
                bool ok = objQuest == c.Quest ? _ctx.IsObjectiveAvailable(c.Objective) : _ctx.IsObjectiveComplete(c.Objective);
                if (!ok) return false;
            }
            if (c.Class != null && c.Class != _ctx.ClassId) return false;
            if (c.Flag != null && !_ctx.HasFlag(c.Flag)) return false;
            if (c.FlagNot != null && _ctx.HasFlag(c.FlagNot)) return false;
            if (c.SanityState != null && c.SanityState != _ctx.SanityState.ToId()) return false;
            if (c.Zone != null && c.Zone != _ctx.CurrentZone) return false;
            if (c.Enemy != null && c.Enemy != enemyId) return false;
            if (c.FirstMeeting != null && c.FirstMeeting.Value == _ctx.HasMet(sceneId)) return false;
            return true;
        }
    }
}
