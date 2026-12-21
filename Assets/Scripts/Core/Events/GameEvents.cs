using DrownedStar.Core.Combat;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;

namespace DrownedStar.Core.Events
{
    /// <summary>A hit or DoT tick was resolved against a target (after mitigation). Published by the DamagePipeline.</summary>
    public readonly struct OnDamageDealt : IGameEvent
    {
        /// <summary>The full result (source, target, per-type damage, crit, ward/life/sanity lost).</summary>
        public readonly DamageResult Result;

        /// <summary>Creates the event.</summary>
        public OnDamageDealt(DamageResult result) { Result = result; }
    }

    /// <summary>An entity died. Drives XP, loot, tonic charges, quests and kill conditions.</summary>
    public readonly struct OnEntityKilled : IGameEvent
    {
        /// <summary>Who died.</summary>
        public readonly IEntity Victim;
        /// <summary>Who gets credit (may be null for world hazards).</summary>
        public readonly IEntity Killer;
        /// <summary>Victim's monster rarity.</summary>
        public readonly MonsterRarity Rarity;
        /// <summary>Victim's enemy id (enemies.json), null for non-monsters.</summary>
        public readonly string EnemyId;
        /// <summary>Victim was a hallucination (no XP, loot, charges or on-kill triggers).</summary>
        public readonly bool IsHallucination;
        /// <summary>Victim was an Unseen enemy (better rewards).</summary>
        public readonly bool IsUnseen;

        /// <summary>Creates the event.</summary>
        public OnEntityKilled(IEntity victim, IEntity killer, MonsterRarity rarity, string enemyId, bool isHallucination = false, bool isUnseen = false)
        {
            Victim = victim; Killer = killer; Rarity = rarity; EnemyId = enemyId; IsHallucination = isHallucination; IsUnseen = isUnseen;
        }
    }

    /// <summary>An item was spawned on the ground.</summary>
    public readonly struct OnItemDropped : IGameEvent
    {
        /// <summary>The item.</summary>
        public readonly ItemInstance Item;
        /// <summary>Where it landed.</summary>
        public readonly Position3 Position;
        /// <summary>Loot table or source id that produced it (for debugging).</summary>
        public readonly string SourceId;

        /// <summary>Creates the event.</summary>
        public OnItemDropped(ItemInstance item, Position3 position, string sourceId) { Item = item; Position = position; SourceId = sourceId; }
    }

    /// <summary>An item moved from the ground into an inventory.</summary>
    public readonly struct OnItemPickedUp : IGameEvent
    {
        /// <summary>The item.</summary>
        public readonly ItemInstance Item;
        /// <summary>Who picked it up.</summary>
        public readonly IEntity Picker;

        /// <summary>Creates the event.</summary>
        public OnItemPickedUp(ItemInstance item, IEntity picker) { Item = item; Picker = picker; }
    }

    /// <summary>A character gained one or more levels.</summary>
    public readonly struct OnLevelUp : IGameEvent
    {
        /// <summary>Who levelled (may be null when raised by a headless progression object).</summary>
        public readonly IEntity Entity;
        /// <summary>Level before.</summary>
        public readonly int OldLevel;
        /// <summary>Level after.</summary>
        public readonly int NewLevel;
        /// <summary>Passive points granted by these levels.</summary>
        public readonly int PassivePointsGained;

        /// <summary>Creates the event.</summary>
        public OnLevelUp(IEntity entity, int oldLevel, int newLevel, int passivePointsGained)
        {
            Entity = entity; OldLevel = oldLevel; NewLevel = newLevel; PassivePointsGained = passivePointsGained;
        }
    }

    /// <summary>The player's sanity crossed into a different threshold (fires once per crossing, no hysteresis).</summary>
    public readonly struct OnSanityThresholdChanged : IGameEvent
    {
        /// <summary>Whose sanity.</summary>
        public readonly IEntity Entity;
        /// <summary>State before.</summary>
        public readonly SanityState Previous;
        /// <summary>State now.</summary>
        public readonly SanityState Current;
        /// <summary>Sanity value now.</summary>
        public readonly double Sanity;

        /// <summary>Creates the event.</summary>
        public OnSanityThresholdChanged(IEntity entity, SanityState previous, SanityState current, double sanity)
        {
            Entity = entity; Previous = previous; Current = current; Sanity = sanity;
        }
    }

    /// <summary>Sanity hit 0: the 3 s loss-of-control Breakdown begins.</summary>
    public readonly struct OnBreakdownStarted : IGameEvent
    {
        /// <summary>Who broke down.</summary>
        public readonly IEntity Entity;

        /// <summary>Creates the event.</summary>
        public OnBreakdownStarted(IEntity entity) { Entity = entity; }
    }

    /// <summary>Breakdown finished: sanity reset, Shattered and Numb applied.</summary>
    public readonly struct OnBreakdownEnded : IGameEvent
    {
        /// <summary>Who recovered.</summary>
        public readonly IEntity Entity;

        /// <summary>Creates the event.</summary>
        public OnBreakdownEnded(IEntity entity) { Entity = entity; }
    }

    /// <summary>A quest changed state or an objective progressed.</summary>
    public readonly struct OnQuestUpdated : IGameEvent
    {
        /// <summary>Quest id.</summary>
        public readonly string QuestId;
        /// <summary>State before.</summary>
        public readonly Quests.QuestState OldState;
        /// <summary>State now.</summary>
        public readonly Quests.QuestState NewState;
        /// <summary>Objective that changed, or null for a pure state change.</summary>
        public readonly string ObjectiveId;

        /// <summary>Creates the event.</summary>
        public OnQuestUpdated(string questId, Quests.QuestState oldState, Quests.QuestState newState, string objectiveId = null)
        {
            QuestId = questId; OldState = oldState; NewState = newState; ObjectiveId = objectiveId;
        }
    }

    /// <summary>An ailment landed on a target.</summary>
    public readonly struct OnAilmentApplied : IGameEvent
    {
        /// <summary>Who applied it (may be null).</summary>
        public readonly IDamageSource Source;
        /// <summary>Who has it.</summary>
        public readonly IDamageable Target;
        /// <summary>Which ailment.</summary>
        public readonly AilmentType Ailment;
        /// <summary>Duration in seconds.</summary>
        public readonly double DurationSeconds;
        /// <summary>Ailment-specific magnitude (DPS for bleed/burn, slow fraction for chill, % for shock, stacks for dread).</summary>
        public readonly double Magnitude;

        /// <summary>Creates the event.</summary>
        public OnAilmentApplied(IDamageSource source, IDamageable target, AilmentType ailment, double durationSeconds, double magnitude)
        {
            Source = source; Target = target; Ailment = ailment; DurationSeconds = durationSeconds; Magnitude = magnitude;
        }
    }
}
