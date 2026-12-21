using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;

namespace DrownedStar.Core.Quests
{
    /// <summary>How a quest objective is completed.</summary>
    public enum ObjectiveKind
    {
        /// <summary>Kill <see cref="ObjectiveBinding.Count"/> enemies whose id is in the targets (counted across the whole game, so early kills are never lost).</summary>
        Kill,
        /// <summary>Reach a zone, a submap or a quest marker (any target id).</summary>
        Reach,
        /// <summary>Pick up a quest item (quests.json quest_items).</summary>
        PickUp,
        /// <summary>Finish a conversation whose lines carry this objective in <c>conditions.objective</c>, or <see cref="QuestSystem.NotifyTalkedTo"/> one of the target NPCs.</summary>
        Talk,
        /// <summary>Any of the target world flags is set.</summary>
        Flag,
        /// <summary>Read a lore pickup (lore_pickups.json).</summary>
        ReadLore,
        /// <summary>Relight a safe haven (zones.json havens).</summary>
        LightHaven,
        /// <summary>Completed by turning the quest in (the "Return to ..." step). Not needed for <see cref="QuestState.Ready"/>.</summary>
        TurnIn,
    }

    /// <summary>
    /// What completes one objective, plus flags set when it completes. Built from quests.json objective
    /// <c>type</c> / <c>target</c> / <c>count</c> / <c>flags_on_complete</c> / <c>alternative</c> by <see cref="ObjectiveBindings.FromDatabase"/>.
    /// </summary>
    public sealed class ObjectiveBinding
    {
        /// <summary>Creates a binding.</summary>
        public ObjectiveBinding(ObjectiveKind kind, string[] targets, int count = 1, string[] flagsOnComplete = null, ObjectiveBinding alternative = null)
        {
            Kind = kind;
            Targets = targets ?? new string[0];
            Count = Math.Max(1, count);
            FlagsOnComplete = flagsOnComplete ?? new string[0];
            Alternative = alternative;
        }

        /// <summary>Completion rule.</summary>
        public ObjectiveKind Kind { get; }

        /// <summary>Ids the rule looks at (enemy, zone/submap/marker, quest item, npc, flag, lore or haven ids).</summary>
        public IReadOnlyList<string> Targets { get; }

        /// <summary>Kills needed (Kill only; 1 otherwise).</summary>
        public int Count { get; }

        /// <summary>World flags set when the objective completes (quest <c>flags_set</c> that no dialogue line sets).</summary>
        public IReadOnlyList<string> FlagsOnComplete { get; }

        /// <summary>A second rule that also completes the objective (e.g. key picked up OR key handed over in dialogue), or null. Only the primary rule's <see cref="FlagsOnComplete"/> are set.</summary>
        public ObjectiveBinding Alternative { get; }
    }

    /// <summary>Builds objective bindings and fact flags from the data (quests.json objectives, zones.json havens).</summary>
    public static class ObjectiveBindings
    {
        /// <summary>Parses a quests.json objective <c>type</c> id.</summary>
        /// <exception cref="ArgumentException">Unknown type.</exception>
        public static ObjectiveKind ParseKind(string type)
        {
            switch (type)
            {
                case "kill": return ObjectiveKind.Kill;
                case "reach": return ObjectiveKind.Reach;
                case "pick_up": return ObjectiveKind.PickUp;
                case "talk": return ObjectiveKind.Talk;
                case "flag": return ObjectiveKind.Flag;
                case "read_lore": return ObjectiveKind.ReadLore;
                case "light_haven": return ObjectiveKind.LightHaven;
                case "turn_in": return ObjectiveKind.TurnIn;
                default: throw new ArgumentException("unknown objective type '" + type + "'", nameof(type));
            }
        }

        /// <summary>The binding of one quests.json objective.</summary>
        public static ObjectiveBinding FromData(QuestObjective o)
        {
            if (o == null) throw new ArgumentNullException(nameof(o));
            ObjectiveBinding alt = o.Alternative == null ? null
                : new ObjectiveBinding(ParseKind(o.Alternative.Type), new[] { o.Alternative.Target }, o.Alternative.Count ?? 1);
            string[] flags = o.FlagsOnComplete != null ? o.FlagsOnComplete.ToArray() : null;
            return new ObjectiveBinding(ParseKind(o.Type), new[] { o.Target }, o.Count, flags, alt);
        }

        /// <summary>Bindings of every objective in quests.json, by objective id.</summary>
        public static IReadOnlyDictionary<string, ObjectiveBinding> FromDatabase(GameDatabase db)
        {
            if (db == null) throw new ArgumentNullException(nameof(db));
            var map = new Dictionary<string, ObjectiveBinding>(StringComparer.Ordinal);
            foreach (QuestDef q in db.Quests)
                foreach (QuestObjective o in q.Objectives) map[o.Id] = FromData(o);
            return map;
        }

        /// <summary>
        /// World flags set by a fact whatever the quest state (fact syntax as in <see cref="QuestSystem.HasFact"/>):
        /// relighting a haven sets its zones.json <c>flags_on_lit</c> (fact <c>haven:&lt;id&gt;</c>).
        /// </summary>
        public static IReadOnlyDictionary<string, string[]> FactFlagsFromDatabase(GameDatabase db)
        {
            if (db == null) throw new ArgumentNullException(nameof(db));
            var map = new Dictionary<string, string[]>(StringComparer.Ordinal);
            foreach (ZoneDef z in db.Zones)
                foreach (ZoneHaven h in z.Havens)
                    if (h.FlagsOnLit != null && h.FlagsOnLit.Count > 0) map["haven:" + h.Id] = h.FlagsOnLit.ToArray();
            return map;
        }
    }
}
