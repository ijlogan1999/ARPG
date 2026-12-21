using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Events;

namespace DrownedStar.Core.Quests
{
    /// <summary>
    /// Everything a turned-in quest grants, already filtered by choice flags (quests.json <c>rewards</c>).
    /// XP and passive points are applied by the <see cref="QuestSystem"/>; the rest is for other layers:
    /// items (Items layer generates them from the definitions), dollars, tonic charges, permanent mods, reagents.
    /// Unlocks (waypoints, <c>stash</c>) are applied by <c>WorldState</c>.
    /// </summary>
    public sealed class QuestRewardGrant
    {
        /// <summary>Quest id.</summary>
        public string QuestId { get; internal set; }
        /// <summary>XP granted (already added to the character's progression when one was supplied).</summary>
        public long Xp { get; internal set; }
        /// <summary>Passive points granted at turn-in (0 if they were granted earlier by the story flag).</summary>
        public int PassivePoints { get; internal set; }
        /// <summary>Dollars (D52) to add to the wallet.</summary>
        public double Dollars { get; internal set; }
        /// <summary>Item rewards whose <c>requires_flag</c> is met; the Items layer generates them.</summary>
        public List<QuestRewardsItem> Items { get; } = new List<QuestRewardsItem>();
        /// <summary>Tonic charges refilled (0 if none).</summary>
        public int TonicCharges { get; internal set; }
        /// <summary>Permanent stat mods (apply with source <c>quest:&lt;id&gt;</c>).</summary>
        public List<StatMod> PermanentMods { get; } = new List<StatMod>();
        /// <summary>Random reagents to grant (0 if none).</summary>
        public int ReagentsRandom { get; internal set; }
        /// <summary>Waypoint ids and feature ids (<c>stash</c>) unlocked.</summary>
        public List<string> Unlocks { get; } = new List<string>();
    }

    /// <summary>A quest was turned in. Carries the rewards for the Items/Gameplay/World layers.</summary>
    public readonly struct OnQuestRewarded : IGameEvent
    {
        /// <summary>The rewards.</summary>
        public readonly QuestRewardGrant Grant;

        /// <summary>Creates the event.</summary>
        public OnQuestRewarded(QuestRewardGrant grant) { Grant = grant; }
    }

    /// <summary>A world flag was set for the first time.</summary>
    public readonly struct OnWorldFlagSet : IGameEvent
    {
        /// <summary>Flag id.</summary>
        public readonly string FlagId;

        /// <summary>Creates the event.</summary>
        public OnWorldFlagSet(string flagId) { FlagId = flagId; }
    }

    /// <summary>Passive points were granted by a quest (CANON: 2 in Act I). The Constellation budget grows by <see cref="Points"/>.</summary>
    public readonly struct OnPassivePointsGranted : IGameEvent
    {
        /// <summary>Quest that granted them.</summary>
        public readonly string QuestId;
        /// <summary>Points granted.</summary>
        public readonly int Points;

        /// <summary>Creates the event.</summary>
        public OnPassivePointsGranted(string questId, int points) { QuestId = questId; Points = points; }
    }
}
