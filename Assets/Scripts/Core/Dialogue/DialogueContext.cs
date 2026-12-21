using System;
using System.Collections.Generic;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Quests;
using DrownedStar.Core.World;

namespace DrownedStar.Core.Dialogue
{
    /// <summary>
    /// What a <see cref="DialogueRunner"/> needs to know about the game to pick and filter lines
    /// (ACT1_STORY §0 conditions), and where it reports flags and finished conversations.
    /// </summary>
    public interface IDialogueContext
    {
        /// <summary>Player class id (for <c>conditions.class</c>).</summary>
        string ClassId { get; }
        /// <summary>Player sanity state (for <c>conditions.sanity_state</c>).</summary>
        SanityState SanityState { get; }
        /// <summary>Zone the player is in, or null (for <c>conditions.zone</c>).</summary>
        string CurrentZone { get; }
        /// <summary>State of a quest.</summary>
        QuestState GetQuestState(string questId);
        /// <summary>True when a not-started quest's prerequisites are met (an offer can play).</summary>
        bool CanStartQuest(string questId);
        /// <summary>True when a world flag is set.</summary>
        bool HasFlag(string flagId);
        /// <summary>True when the objective is done.</summary>
        bool IsObjectiveComplete(string objectiveId);
        /// <summary>True when the objective is the open step of its active quest (not done, every earlier required step done).</summary>
        bool IsObjectiveAvailable(string objectiveId);
        /// <summary>True once a conversation with this scene/NPC has been finished (for <c>conditions.first_meeting</c>).</summary>
        bool HasMet(string sceneId);
        /// <summary>Sets a world flag (<c>sets_flags</c>, applied when the line is shown).</summary>
        void SetFlag(string flagId);
        /// <summary>Called once when a conversation ends (finished or cancelled).</summary>
        void OnConversationFinished(ConversationResult result);
    }

    /// <summary>What happened in one conversation.</summary>
    public sealed class ConversationResult
    {
        /// <summary>Creates a result.</summary>
        public ConversationResult(string sceneId, string trigger, IReadOnlyList<string> playedLineIds, bool finished)
        {
            SceneId = sceneId;
            Trigger = trigger;
            PlayedLineIds = playedLineIds;
            Finished = finished;
        }

        /// <summary>Scene of the entry line (equals the NPC id for NPC scenes).</summary>
        public string SceneId { get; }
        /// <summary>Trigger that started it, or null for a talk-to.</summary>
        public string Trigger { get; }
        /// <summary>Line ids shown, in order.</summary>
        public IReadOnlyList<string> PlayedLineIds { get; }
        /// <summary>True when the conversation reached its end; false when cancelled.</summary>
        public bool Finished { get; }
    }

    /// <summary>A dialogue line was shown (subtitle, VO lookup by <see cref="LineId"/>).</summary>
    public readonly struct OnDialogueLineShown : IGameEvent
    {
        /// <summary>Line id (VO key).</summary>
        public readonly string LineId;
        /// <summary>Scene id.</summary>
        public readonly string SceneId;

        /// <summary>Creates the event.</summary>
        public OnDialogueLineShown(string lineId, string sceneId) { LineId = lineId; SceneId = sceneId; }
    }

    /// <summary>A conversation ended.</summary>
    public readonly struct OnDialogueEnded : IGameEvent
    {
        /// <summary>The result.</summary>
        public readonly ConversationResult Result;

        /// <summary>Creates the event.</summary>
        public OnDialogueEnded(ConversationResult result) { Result = result; }
    }

    /// <summary>
    /// The game's <see cref="IDialogueContext"/>: quest state and flags from the <see cref="QuestSystem"/>, zone from the
    /// <see cref="WorldState"/>, sanity from a callback. Finished conversations go to <see cref="QuestSystem.ApplyConversation"/>
    /// (quest offers, turn-ins, talk objectives).
    /// </summary>
    public sealed class QuestDialogueContext : IDialogueContext
    {
        private readonly QuestSystem _quests;
        private readonly WorldState _world;
        private readonly Func<SanityState> _sanity;

        /// <summary>Creates the context.</summary>
        /// <param name="quests">Quest system.</param>
        /// <param name="world">World state, or null (zone conditions then never match).</param>
        /// <param name="classId">Player class id.</param>
        /// <param name="sanity">Current sanity state, or null for always Lucid.</param>
        public QuestDialogueContext(QuestSystem quests, WorldState world, string classId, Func<SanityState> sanity = null)
        {
            _quests = quests ?? throw new ArgumentNullException(nameof(quests));
            _world = world;
            ClassId = classId;
            _sanity = sanity;
        }

        /// <inheritdoc/>
        public string ClassId { get; set; }
        /// <inheritdoc/>
        public SanityState SanityState => _sanity == null ? SanityState.Lucid : _sanity();
        /// <inheritdoc/>
        public string CurrentZone => _world?.CurrentZone;
        /// <inheritdoc/>
        public QuestState GetQuestState(string questId) => _quests.GetState(questId);
        /// <inheritdoc/>
        public bool CanStartQuest(string questId) => _quests.CanStart(questId);
        /// <inheritdoc/>
        public bool HasFlag(string flagId) => _quests.HasFlag(flagId);
        /// <inheritdoc/>
        public bool IsObjectiveComplete(string objectiveId) => _quests.IsObjectiveComplete(objectiveId);
        /// <inheritdoc/>
        public bool IsObjectiveAvailable(string objectiveId) => _quests.IsObjectiveAvailable(objectiveId);
        /// <inheritdoc/>
        public bool HasMet(string sceneId) => _quests.HasMet(sceneId);
        /// <inheritdoc/>
        public void SetFlag(string flagId) => _quests.SetFlag(flagId);
        /// <inheritdoc/>
        public void OnConversationFinished(ConversationResult result) => _quests.ApplyConversation(result);
    }
}
