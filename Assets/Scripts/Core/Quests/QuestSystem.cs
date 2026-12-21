using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Dialogue;
using DrownedStar.Core.Events;
using DrownedStar.Core.Items;
using DrownedStar.Core.Progression;
using DrownedStar.Core.Save;
using DrownedStar.Core.World;

namespace DrownedStar.Core.Quests
{
    /// <summary>Quest states (quests.json <c>states</c>).</summary>
    public enum QuestState
    {
        /// <summary><c>not_started</c></summary>
        NotStarted,
        /// <summary><c>active</c></summary>
        Active,
        /// <summary><c>ready</c> (objectives done, not yet turned in)</summary>
        Ready,
        /// <summary><c>complete</c> (turned in; rewards granted)</summary>
        Complete,
    }

    /// <summary>Data ids of <see cref="QuestState"/>.</summary>
    public static class QuestStates
    {
        private static readonly string[] Ids = { "not_started", "active", "ready", "complete" };

        /// <summary>Data id of a state.</summary>
        public static string ToId(this QuestState s) => Ids[(int)s];

        /// <summary>Parses a state id.</summary>
        /// <exception cref="ArgumentException">Unknown id.</exception>
        public static QuestState Parse(string id)
        {
            int i = Array.IndexOf(Ids, id);
            if (i < 0) throw new ArgumentException("Unknown quest state '" + id + "'.", nameof(id));
            return (QuestState)i;
        }
    }

    /// <summary>
    /// Tracks quest states, objectives and world flags; grants rewards; answers dialogue conditions.
    /// Publishes <c>OnQuestUpdated</c>.
    /// </summary>
    public interface IQuestSystem
    {
        /// <summary>State of a quest.</summary>
        QuestState GetState(string questId);
        /// <summary>Completed objective ids for a quest.</summary>
        IReadOnlyCollection<string> CompletedObjectives(string questId);
        /// <summary>True when a world flag is set.</summary>
        bool HasFlag(string flagId);
        /// <summary>Sets a world flag (dialogue choices, scripted events).</summary>
        void SetFlag(string flagId);
        /// <summary>Starts a quest if its requirements are met.</summary>
        bool TryStart(string questId);
        /// <summary>Marks an objective done (may move the quest to Ready).</summary>
        void CompleteObjective(string objectiveId);
        /// <summary>Turns in a Ready quest and grants rewards.</summary>
        bool TryTurnIn(string questId);
        /// <summary>True when a not-started quest's prerequisites are met (DN28).</summary>
        bool CanStart(string questId);
        /// <summary>True when the objective is done.</summary>
        bool IsObjectiveComplete(string objectiveId);
        /// <summary>True when the objective is the open step of its active quest: not done and every earlier required step done.</summary>
        bool IsObjectiveAvailable(string objectiveId);
    }

    /// <summary>
    /// Default <see cref="IQuestSystem"/> over quests.json and the dialogue scenes.
    /// <para><b>Objectives</b> complete from their quests.json <c>type</c>/<c>target</c> bindings (<see cref="ObjectiveBindings"/>: kills, reached zones/submaps/markers, quest-item
    /// pickups, lore reads, havens, flags) and from finished conversations whose lines name the objective. Facts are
    /// remembered for the whole game, so a step done before its quest starts counts at once (no soft-locks).</para>
    /// <para><b>Starting:</b> a quest whose giver's scene (or, failing that, another scene) has a <c>not_started</c> block
    /// starts when that block is finished there; quests with no such block start automatically when their prerequisites
    /// are met (m03, m05). <b>Turn-in:</b> finishing a <c>ready</c> block turns the quest in; quests with no <c>ready</c>
    /// lines turn in automatically when ready (m01, m05). <c>TurnIn</c>-kind objectives ("Return to ...") complete at turn-in.</para>
    /// <para><b>Rewards</b> (D72 XP %, passive points, dollars, items, unlocks) are published as <see cref="OnQuestRewarded"/>;
    /// XP is added to the <see cref="CharacterProgression"/> when given. A passive point whose story flag
    /// (<c>reward_passive_point_x</c> → <c>flag_passive_point_x</c>) is set before turn-in is granted at that moment.</para>
    /// Listens on the bus to <see cref="OnEntityKilled"/>, <see cref="OnItemPickedUp"/> (quest items) and the world events.
    /// Dispose to unsubscribe.
    /// </summary>
    public sealed class QuestSystem : IQuestSystem, ISaveable, IDisposable
    {
        private readonly GameDatabase _db;
        private readonly IEventBus _bus;
        private readonly XpRules _xp;
        private readonly IReadOnlyDictionary<string, ObjectiveBinding> _bindings;
        private readonly IReadOnlyDictionary<string, string[]> _factFlags;
        private readonly Dictionary<string, QuestState> _states = new Dictionary<string, QuestState>(StringComparer.Ordinal);
        private readonly Dictionary<string, HashSet<string>> _done = new Dictionary<string, HashSet<string>>(StringComparer.Ordinal);
        private readonly List<string> _flagOrder = new List<string>();
        private readonly HashSet<string> _flags = new HashSet<string>(StringComparer.Ordinal);
        private readonly HashSet<string> _facts = new HashSet<string>(StringComparer.Ordinal);
        private readonly List<string> _factOrder = new List<string>();
        private readonly Dictionary<string, int> _kills = new Dictionary<string, int>(StringComparer.Ordinal);
        private readonly HashSet<string> _trackedEnemies = new HashSet<string>(StringComparer.Ordinal);
        private readonly Dictionary<string, string> _startScene = new Dictionary<string, string>(StringComparer.Ordinal);
        private readonly Dictionary<string, HashSet<string>> _turnInScenes = new Dictionary<string, HashSet<string>>(StringComparer.Ordinal);
        private readonly Dictionary<string, string> _grantFlagToQuest = new Dictionary<string, string>(StringComparer.Ordinal);
        private readonly List<IDisposable> _subs = new List<IDisposable>();
        private bool _evaluating;
        private bool _evaluateAgain;

        /// <summary>Creates the system with every quest not started.</summary>
        /// <param name="db">Loaded data.</param>
        /// <param name="bus">Event bus (subscribed to kills, pickups and world events; publishes quest events), or null.</param>
        /// <param name="progression">The character's progression for reward XP and quest-XP level, or null (XP reported only).</param>
        /// <param name="bindings">Objective bindings, or null for the data's (<see cref="ObjectiveBindings.FromDatabase"/>).</param>
        /// <param name="factFlags">Flags set by facts, or null for the data's (<see cref="ObjectiveBindings.FactFlagsFromDatabase"/>).</param>
        /// <exception cref="InvalidOperationException">An objective has no binding.</exception>
        public QuestSystem(GameDatabase db, IEventBus bus = null, CharacterProgression progression = null,
            IReadOnlyDictionary<string, ObjectiveBinding> bindings = null, IReadOnlyDictionary<string, string[]> factFlags = null)
        {
            _db = db ?? throw new ArgumentNullException(nameof(db));
            _bus = bus;
            Progression = progression;
            _xp = new XpRules(db);
            _bindings = bindings ?? ObjectiveBindings.FromDatabase(db);
            _factFlags = factFlags ?? ObjectiveBindings.FactFlagsFromDatabase(db);
            foreach (QuestDef q in db.Quests)
            {
                _done[q.Id] = new HashSet<string>(StringComparer.Ordinal);
                foreach (QuestObjective o in q.Objectives)
                {
                    if (!_bindings.TryGetValue(o.Id, out ObjectiveBinding b))
                        throw new InvalidOperationException("Objective '" + o.Id + "' (" + q.Id + ") has no ObjectiveBinding.");
                    for (ObjectiveBinding x = b; x != null; x = x.Alternative)
                        if (x.Kind == ObjectiveKind.Kill) foreach (string e in x.Targets) _trackedEnemies.Add(e);
                }
                string grant = q.Rewards.PassivePointGrant;
                if (grant != null && grant.StartsWith("reward_", StringComparison.Ordinal))
                {
                    string flag = "flag_" + grant.Substring("reward_".Length);
                    if (db.QuestFlags.Contains(flag)) _grantFlagToQuest[flag] = q.Id;
                }
            }
            IndexDialogue();
            if (bus != null)
            {
                _subs.Add(bus.Subscribe<OnEntityKilled>(e => { if (!e.IsHallucination && e.EnemyId != null) NotifyKilled(e.EnemyId); }));
                _subs.Add(bus.Subscribe<OnItemPickedUp>(e => { if (e.Item != null && e.Item.Kind == ItemKind.QuestItem) NotifyPickedUp(e.Item.DefinitionId); }));
                _subs.Add(bus.Subscribe<OnZoneEntered>(e => NotifyReached(e.ZoneId)));
                _subs.Add(bus.Subscribe<OnLocationReached>(e => NotifyReached(e.LocationId)));
                _subs.Add(bus.Subscribe<OnHavenLit>(e => NotifyHavenLit(e.HavenId)));
                _subs.Add(bus.Subscribe<OnLoreRead>(e => NotifyLoreRead(e.LoreId)));
            }
        }

        private void IndexDialogue()
        {
            var notStartedScenes = new Dictionary<string, List<string>>(StringComparer.Ordinal);
            foreach (DialogueScene s in _db.DialogueScenes)
                foreach (DialogueLine l in s.Lines)
                {
                    DialogueConditions c = l.Conditions;
                    if (c.Quest == null || c.Trigger != null) continue;
                    if (c.State == "not_started")
                    {
                        if (!notStartedScenes.TryGetValue(c.Quest, out var list)) notStartedScenes[c.Quest] = list = new List<string>();
                        if (!list.Contains(s.Id)) list.Add(s.Id);
                    }
                    else if (c.State == "ready")
                    {
                        if (!_turnInScenes.TryGetValue(c.Quest, out var set)) _turnInScenes[c.Quest] = set = new HashSet<string>(StringComparer.Ordinal);
                        set.Add(s.Id);
                    }
                }
            foreach (QuestDef q in _db.Quests)
            {
                if (!notStartedScenes.TryGetValue(q.Id, out var scenes)) continue;
                if (q.Giver != null && scenes.Contains(q.Giver)) { _startScene[q.Id] = q.Giver; continue; }
                // No offer in the giver's own scene: use a non-NPC scene (e.g. intro_arrival), never another NPC's hint line.
                foreach (string s in scenes)
                    if (!_db.Npcs.Contains(s)) { _startScene[q.Id] = s; break; }
            }
        }

        /// <summary>The character's progression (reward XP), or null.</summary>
        public CharacterProgression Progression { get; set; }

        /// <summary>Raised after any state change or objective completion (same data as <see cref="OnQuestUpdated"/>).</summary>
        public event Action<OnQuestUpdated> QuestUpdated;

        /// <summary>Raised after a quest is turned in.</summary>
        public event Action<QuestRewardGrant> QuestRewarded;

        // ------------------------------------------------------------------ queries

        /// <inheritdoc/>
        public QuestState GetState(string questId)
        {
            Quest(questId);
            return _states.TryGetValue(questId, out QuestState s) ? s : QuestState.NotStarted;
        }

        /// <inheritdoc/>
        public IReadOnlyCollection<string> CompletedObjectives(string questId)
        {
            Quest(questId);
            return _done[questId];
        }

        /// <summary>The quest definition.</summary>
        /// <exception cref="KeyNotFoundException">Unknown quest id.</exception>
        public QuestDef Quest(string questId) => _db.Quests.Get(questId);

        /// <summary>Scene whose <c>not_started</c> block starts the quest, or null when it starts automatically.</summary>
        public string StartSceneOf(string questId) { Quest(questId); return _startScene.TryGetValue(questId, out string s) ? s : null; }

        /// <summary>True when the quest turns in automatically once ready (no <c>ready</c> dialogue).</summary>
        public bool TurnsInAutomatically(string questId) { Quest(questId); return !_turnInScenes.ContainsKey(questId); }

        /// <inheritdoc/>
        public bool HasFlag(string flagId) => flagId != null && _flags.Contains(flagId);

        /// <summary>Flags set, in the order they were set.</summary>
        public IReadOnlyList<string> Flags => _flagOrder;

        /// <summary>True once a conversation in this scene was finished (first_meeting).</summary>
        public bool HasMet(string sceneId) => _facts.Contains("met:" + sceneId);

        /// <summary>True when a fact (<c>reach:</c>, <c>pickup:</c>, <c>lore:</c>, <c>haven:</c>, <c>talk:</c>, <c>met:</c>, <c>points:</c>) is recorded.</summary>
        public bool HasFact(string fact) => _facts.Contains(fact);

        /// <summary>Kills of an enemy id counted so far (only enemies some objective counts).</summary>
        public int KillCount(string enemyId) => _kills.TryGetValue(enemyId, out int n) ? n : 0;

        /// <summary>Passive points granted by quests so far (CANON: 2 in Act I).</summary>
        public int PassivePointsEarned
        {
            get
            {
                int n = 0;
                foreach (QuestDef q in _db.Quests) if (_facts.Contains("points:" + q.Id)) n += q.Rewards.PassivePoints;
                return n;
            }
        }

        /// <summary>Quests in a state, in file order.</summary>
        public List<QuestDef> QuestsIn(QuestState state)
        {
            var list = new List<QuestDef>();
            foreach (QuestDef q in _db.Quests) if (GetState(q.Id) == state) list.Add(q);
            return list;
        }

        /// <inheritdoc/>
        public bool CanStart(string questId)
        {
            QuestDef q = Quest(questId);
            if (GetState(questId) != QuestState.NotStarted) return false;
            foreach (string r in q.RequiresComplete) if (GetState(r) != QuestState.Complete) return false;
            if (q.RequiresActive.Count == 0) return true;
            foreach (string r in q.RequiresActive) if (GetState(r) != QuestState.NotStarted) return true;
            return false;
        }

        /// <inheritdoc/>
        public bool IsObjectiveComplete(string objectiveId)
        {
            QuestDef q = _db.GetObjective(objectiveId).quest;
            return _done[q.Id].Contains(objectiveId);
        }

        /// <inheritdoc/>
        public bool IsObjectiveAvailable(string objectiveId)
        {
            QuestDef q = _db.GetObjective(objectiveId).quest;
            if (GetState(q.Id) != QuestState.Active && GetState(q.Id) != QuestState.Ready) return false;
            HashSet<string> done = _done[q.Id];
            if (done.Contains(objectiveId)) return false;
            foreach (QuestObjective o in q.Objectives)
            {
                if (o.Id == objectiveId) return true;
                if (!o.Optional && !done.Contains(o.Id)) return false;
            }
            return false;
        }

        /// <summary>Binding of an objective.</summary>
        public ObjectiveBinding BindingOf(string objectiveId)
        {
            _db.GetObjective(objectiveId);
            return _bindings[objectiveId];
        }

        /// <summary>Counter progress for UI (kills so far / needed; 0 or 1 of 1 for other kinds).</summary>
        public (int current, int required) ObjectiveProgress(string objectiveId)
        {
            ObjectiveBinding b = BindingOf(objectiveId);
            if (IsObjectiveComplete(objectiveId)) return (b.Count, b.Count);
            if (b.Kind != ObjectiveKind.Kill) return (0, 1);
            int n = 0;
            foreach (string e in b.Targets) n += KillCount(e);
            return (Math.Min(n, b.Count), b.Count);
        }

        // ------------------------------------------------------------------ facts in

        /// <summary>An enemy died (hallucinations excluded by the caller). Usually arrives via <see cref="OnEntityKilled"/>.</summary>
        public void NotifyKilled(string enemyId)
        {
            if (enemyId == null || !_trackedEnemies.Contains(enemyId)) return;
            _kills[enemyId] = KillCount(enemyId) + 1;
            Evaluate();
        }

        /// <summary>A quest item was picked up. Usually arrives via <see cref="OnItemPickedUp"/>.</summary>
        public void NotifyPickedUp(string questItemId) => AddFact("pickup:" + questItemId);

        /// <summary>A zone, submap or quest marker was reached. Usually arrives via world events.</summary>
        public void NotifyReached(string locationId) => AddFact("reach:" + locationId);

        /// <summary>A haven was lit. Usually arrives via <see cref="OnHavenLit"/>.</summary>
        public void NotifyHavenLit(string havenId) => AddFact("haven:" + havenId);

        /// <summary>A lore pickup was read (also counts as picking up its quest item). Usually arrives via <see cref="OnLoreRead"/>.</summary>
        public void NotifyLoreRead(string loreId)
        {
            if (_db.LorePickups.TryGet(loreId, out LorePickupDef l) && l.QuestItem != null) RecordFact("pickup:" + l.QuestItem);
            AddFact("lore:" + loreId);
        }

        /// <summary>The player talked to an NPC outside a scripted conversation: completes open Talk objectives naming it.</summary>
        public void NotifyTalkedTo(string npcId)
        {
            RecordFact("talk:" + npcId);
            foreach (QuestDef q in _db.Quests)
            {
                if (GetState(q.Id) != QuestState.Active) continue;
                foreach (QuestObjective o in q.Objectives)
                {
                    ObjectiveBinding b = _bindings[o.Id];
                    if (b.Kind == ObjectiveKind.Talk && Contains(b.Targets, npcId) && IsObjectiveAvailable(o.Id)) CompleteObjective(o.Id);
                }
            }
        }

        /// <summary>
        /// Applies a finished conversation: completes objectives its lines name (own quest), turns in quests whose
        /// <c>ready</c> block played in a turn-in scene, starts quests whose <c>not_started</c> block played in their start scene.
        /// Called by <see cref="QuestDialogueContext"/>.
        /// </summary>
        public void ApplyConversation(ConversationResult result)
        {
            if (result == null) throw new ArgumentNullException(nameof(result));
            if (!result.Finished) return;
            RecordFact("met:" + result.SceneId);
            var objectives = new List<string>();
            var turnIns = new List<string>();
            var starts = new List<string>();
            foreach (string id in result.PlayedLineIds)
            {
                DialogueConditions c = _db.DialogueLines.Get(id).Conditions;
                if (c.Quest == null) continue;
                if (c.Objective != null && _db.GetObjective(c.Objective).quest.Id == c.Quest && !objectives.Contains(c.Objective)) objectives.Add(c.Objective);
                if (c.State == "ready" && _turnInScenes.TryGetValue(c.Quest, out var scenes) && scenes.Contains(result.SceneId) && !turnIns.Contains(c.Quest)) turnIns.Add(c.Quest);
                if (c.State == "not_started" && StartSceneOf(c.Quest) == result.SceneId && !starts.Contains(c.Quest)) starts.Add(c.Quest);
            }
            foreach (string o in objectives) CompleteObjective(o);
            foreach (string q in turnIns) TryTurnIn(q);
            foreach (string q in starts) TryStart(q);
        }

        // ------------------------------------------------------------------ commands

        /// <inheritdoc/>
        /// <exception cref="KeyNotFoundException">Unknown flag id (quests.json flags).</exception>
        public void SetFlag(string flagId)
        {
            if (!_db.QuestFlags.Contains(flagId)) throw new KeyNotFoundException("Unknown world flag '" + flagId + "' (quests.json flags).");
            if (!_flags.Add(flagId)) return;
            _flagOrder.Add(flagId);
            _bus?.Publish(new OnWorldFlagSet(flagId));
            if (_grantFlagToQuest.TryGetValue(flagId, out string q) && GetState(q) != QuestState.NotStarted) GrantPassivePoints(q);
            Evaluate();
        }

        /// <inheritdoc/>
        public bool TryStart(string questId)
        {
            if (!CanStart(questId)) return false;
            SetState(questId, QuestState.Active, null);
            Evaluate();
            CheckReady(questId);
            return true;
        }

        /// <inheritdoc/>
        public void CompleteObjective(string objectiveId)
        {
            QuestDef q = _db.GetObjective(objectiveId).quest;
            QuestState s = GetState(q.Id);
            if (s != QuestState.Active && s != QuestState.Ready) return;
            if (!_done[q.Id].Add(objectiveId)) return;
            Publish(new OnQuestUpdated(q.Id, s, s, objectiveId));
            foreach (string f in _bindings[objectiveId].FlagsOnComplete) SetFlag(f);
            CheckReady(q.Id);
        }

        /// <inheritdoc/>
        public bool TryTurnIn(string questId)
        {
            QuestDef q = Quest(questId);
            if (GetState(questId) != QuestState.Ready) return false;
            foreach (QuestObjective o in q.Objectives)
                if (_bindings[o.Id].Kind == ObjectiveKind.TurnIn && _done[q.Id].Add(o.Id))
                    Publish(new OnQuestUpdated(q.Id, QuestState.Ready, QuestState.Ready, o.Id));
            SetState(questId, QuestState.Complete, null);
            foreach (string f in q.FlagsSet)
                if (f.StartsWith("quest_", StringComparison.Ordinal) && f.EndsWith("_complete", StringComparison.Ordinal)) SetFlag(f);
            QuestRewardGrant grant = GrantRewards(q);
            _bus?.Publish(new OnQuestRewarded(grant));
            QuestRewarded?.Invoke(grant);
            RefreshAutoStarts();
            return true;
        }

        /// <summary>Starts every quest with no offer dialogue whose prerequisites are met (m03 after m02, m05 after m04).</summary>
        public void RefreshAutoStarts()
        {
            foreach (QuestDef q in _db.Quests)
                if (!_startScene.ContainsKey(q.Id) && CanStart(q.Id)) TryStart(q.Id);
        }

        // ------------------------------------------------------------------ internals

        private static bool Contains(IReadOnlyList<string> list, string id)
        {
            for (int i = 0; i < list.Count; i++) if (list[i] == id) return true;
            return false;
        }

        private bool RecordFact(string fact)
        {
            if (!_facts.Add(fact)) return false;
            _factOrder.Add(fact);
            return true;
        }

        private void AddFact(string fact)
        {
            if (RecordFact(fact) && _factFlags.TryGetValue(fact, out string[] flags))
                foreach (string f in flags) SetFlag(f);
            Evaluate();
        }

        private bool Satisfied(ObjectiveBinding b)
        {
            for (; b != null; b = b.Alternative)
            {
                switch (b.Kind)
                {
                    case ObjectiveKind.Kill:
                        int n = 0;
                        foreach (string e in b.Targets) n += KillCount(e);
                        if (n >= b.Count) return true;
                        break;
                    case ObjectiveKind.Reach: if (AnyFact("reach:", b.Targets)) return true; break;
                    case ObjectiveKind.PickUp: if (AnyFact("pickup:", b.Targets)) return true; break;
                    case ObjectiveKind.ReadLore: if (AnyFact("lore:", b.Targets)) return true; break;
                    case ObjectiveKind.LightHaven: if (AnyFact("haven:", b.Targets)) return true; break;
                    case ObjectiveKind.Flag:
                        foreach (string f in b.Targets) if (_flags.Contains(f)) return true;
                        break;
                }
            }
            return false;
        }

        private bool AnyFact(string prefix, IReadOnlyList<string> targets)
        {
            for (int i = 0; i < targets.Count; i++) if (_facts.Contains(prefix + targets[i])) return true;
            return false;
        }

        /// <summary>Completes every open objective whose facts are satisfied (re-entrant safe).</summary>
        private void Evaluate()
        {
            if (_evaluating) { _evaluateAgain = true; return; }
            _evaluating = true;
            try
            {
                do
                {
                    _evaluateAgain = false;
                    foreach (QuestDef q in _db.Quests)
                    {
                        QuestState s = GetState(q.Id);
                        if (s != QuestState.Active && s != QuestState.Ready) continue;
                        foreach (QuestObjective o in q.Objectives)
                            if (!_done[q.Id].Contains(o.Id) && Satisfied(_bindings[o.Id])) CompleteObjective(o.Id);
                    }
                } while (_evaluateAgain);
            }
            finally { _evaluating = false; }
        }

        private void CheckReady(string questId)
        {
            if (GetState(questId) != QuestState.Active) return;
            QuestDef q = Quest(questId);
            foreach (QuestObjective o in q.Objectives)
                if (!o.Optional && _bindings[o.Id].Kind != ObjectiveKind.TurnIn && !_done[q.Id].Contains(o.Id)) return;
            SetState(questId, QuestState.Ready, null);
            if (TurnsInAutomatically(questId)) TryTurnIn(questId);
        }

        private void SetState(string questId, QuestState state, string objectiveId)
        {
            QuestState old = GetState(questId);
            if (old == state) return;
            _states[questId] = state;
            Publish(new OnQuestUpdated(questId, old, state, objectiveId));
        }

        private void Publish(OnQuestUpdated e)
        {
            _bus?.Publish(e);
            QuestUpdated?.Invoke(e);
        }

        private int GrantPassivePoints(string questId)
        {
            QuestDef q = Quest(questId);
            int pts = q.Rewards.PassivePoints;
            if (pts <= 0 || _facts.Contains("points:" + questId)) return 0;
            RecordFact("points:" + questId);
            _bus?.Publish(new OnPassivePointsGranted(questId, pts));
            return pts;
        }

        private QuestRewardGrant GrantRewards(QuestDef q)
        {
            QuestRewards r = q.Rewards;
            var g = new QuestRewardGrant { QuestId = q.Id };
            int level = Progression?.Level ?? 1;
            if (r.XpPctOfLevel > 0 && level < _xp.SystemCap)
            {
                g.Xp = (long)Math.Round(_xp.XpToNext(level) * r.XpPctOfLevel / 100.0, MidpointRounding.AwayFromZero);
                Progression?.AddXp(g.Xp);
            }
            g.PassivePoints = GrantPassivePoints(q.Id);
            foreach (QuestRewardsGold gold in r.Gold)
                if (gold.RequiresFlag == null || HasFlag(gold.RequiresFlag)) g.Dollars += gold.Amount;
            foreach (QuestRewardsItem item in r.Items)
                if (item.RequiresFlag == null || HasFlag(item.RequiresFlag)) g.Items.Add(item);
            g.TonicCharges = r.TonicCharges ?? 0;
            g.PermanentMods.AddRange(r.PermanentMods);
            g.ReagentsRandom = r.ReagentsRandom ?? 0;
            g.Unlocks.AddRange(r.Unlocks);
            return g;
        }

        // ------------------------------------------------------------------ save

        /// <inheritdoc/>
        public void WriteTo(SaveGame save)
        {
            if (save == null) throw new ArgumentNullException(nameof(save));
            WorldSave w = save.World;
            w.Quests = new Dictionary<string, QuestSave>();
            foreach (QuestDef q in _db.Quests)
            {
                QuestState s = GetState(q.Id);
                if (s == QuestState.NotStarted) continue;
                var qs = new QuestSave { State = s };
                foreach (QuestObjective o in q.Objectives) if (_done[q.Id].Contains(o.Id)) qs.CompletedObjectives.Add(o.Id);
                w.Quests[q.Id] = qs;
            }
            w.Flags = new List<string>(_flagOrder);
            w.QuestFacts = new List<string>(_factOrder);
            w.KillCounts = new Dictionary<string, int>(_kills);
        }

        /// <inheritdoc/>
        /// <exception cref="InvalidOperationException">The save names an unknown quest, objective or flag.</exception>
        public void ReadFrom(SaveGame save)
        {
            if (save == null) throw new ArgumentNullException(nameof(save));
            WorldSave w = save.World;
            _states.Clear();
            foreach (var set in _done.Values) set.Clear();
            _flags.Clear(); _flagOrder.Clear(); _facts.Clear(); _factOrder.Clear(); _kills.Clear();
            if (w.Quests != null)
                foreach (var kv in w.Quests)
                {
                    if (!_db.Quests.Contains(kv.Key)) throw new InvalidOperationException("Save has unknown quest '" + kv.Key + "'.");
                    _states[kv.Key] = kv.Value.State;
                    foreach (string o in kv.Value.CompletedObjectives ?? new List<string>())
                    {
                        if (!_db.Quests.Get(kv.Key).Objectives.Exists(x => x.Id == o))
                            throw new InvalidOperationException("Save has unknown objective '" + o + "' for quest '" + kv.Key + "'.");
                        _done[kv.Key].Add(o);
                    }
                }
            foreach (string f in w.Flags ?? new List<string>())
            {
                if (!_db.QuestFlags.Contains(f)) throw new InvalidOperationException("Save has unknown world flag '" + f + "'.");
                if (_flags.Add(f)) _flagOrder.Add(f);
            }
            foreach (string f in w.QuestFacts ?? new List<string>()) RecordFact(f);
            if (w.KillCounts != null) foreach (var kv in w.KillCounts) _kills[kv.Key] = kv.Value;
        }

        /// <summary>Unsubscribes from the bus.</summary>
        public void Dispose()
        {
            foreach (IDisposable s in _subs) s.Dispose();
            _subs.Clear();
        }
    }
}
