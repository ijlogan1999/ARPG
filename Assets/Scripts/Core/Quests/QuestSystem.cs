using System.Collections.Generic;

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

    /// <summary>
    /// Tracks quest states, objectives and world flags; grants rewards; answers dialogue conditions.
    /// Publishes <c>OnQuestUpdated</c>.
    /// </summary>
    // TODO(swarm): Gameplay/UI Programmer (Lead assigns) — implement QuestSystem over quests.json, driven by events
    // (OnEntityKilled, OnItemPickedUp, dialogue sets_flags), with save/load through ISaveable.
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
    }
}
