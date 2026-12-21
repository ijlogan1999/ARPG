using System;
using System.Collections.Generic;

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
    /// What completes one objective, plus flags set when it completes. quests.json objectives carry only id/text/optional,
    /// so these bindings live in code (<see cref="ObjectiveBindings.Act1"/>) until the data gains trigger fields.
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

    /// <summary>Objective bindings for the Act I quests (design/lore/ACT1_STORY.md, zones.json quest markers).</summary>
    public static class ObjectiveBindings
    {
        private static ObjectiveBinding B(ObjectiveKind k, string target, string[] flags = null, ObjectiveBinding alt = null) =>
            new ObjectiveBinding(k, new[] { target }, 1, flags, alt);

        private static string[] F(params string[] f) => f;

        /// <summary>Act I bindings by objective id. A test checks every quests.json objective is bound and every target resolves.</summary>
        public static IReadOnlyDictionary<string, ObjectiveBinding> Act1 { get; } = new Dictionary<string, ObjectiveBinding>(StringComparer.Ordinal)
        {
            // quest_m01_dead_mans_letter
            ["obj_m01_survive_train"] = new ObjectiveBinding(ObjectiveKind.Kill, new[] { "enemy_tidebound_dockhand" }, 3), // the tutorial carriage pack z01_p01 (3–5)
            ["obj_m01_find_marsh"] = new ObjectiveBinding(ObjectiveKind.Talk, new[] { "npc_hollis_marsh" }, 1, F("flag_marsh_dead", "flag_has_surgery_key")),
            ["obj_m01_reach_town"] = B(ObjectiveKind.Reach, "z00_marrow_harbor", F("flag_hub_unlocked")),
            ["obj_m01_speak_rook"] = B(ObjectiveKind.Talk, "npc_delphine_rook"),
            // quest_m02_salt_and_silence
            ["obj_m02_reach_saltworks"] = B(ObjectiveKind.Reach, "z02_saltworks"),
            ["obj_m02_light_haven"] = B(ObjectiveKind.LightHaven, "haven_harbourmaster_office", F("flag_saltworks_haven_lit")),
            ["obj_m02_cold_house"] = B(ObjectiveKind.Reach, "z02_q02"),
            ["obj_m02_casebook"] = B(ObjectiveKind.PickUp, "qitem_casebook", F("flag_has_casebook")),
            ["obj_m02_return"] = B(ObjectiveKind.TurnIn, "npc_ruth_ingersoll"),
            // quest_m03_the_hollow_fields
            ["obj_m03_reach_farm"] = B(ObjectiveKind.Reach, "z03_hollow_fields"),
            ["obj_m03_find_voss"] = B(ObjectiveKind.Talk, "npc_adelaide_voss"),
            ["obj_m03_plates"] = B(ObjectiveKind.PickUp, "qitem_spectroscope_plates"),
            ["obj_m03_orchard_father"] = B(ObjectiveKind.Kill, "enemy_mini_orchard_father", F("flag_orchard_father_dead")),
            ["obj_m03_shard"] = B(ObjectiveKind.PickUp, "qitem_thessaly_shard", F("flag_has_thessaly_shard")),
            ["obj_m03_return"] = B(ObjectiveKind.TurnIn, "npc_adelaide_voss"),
            // quest_m04_the_drowned_church
            ["obj_m04_speak_miriam"] = B(ObjectiveKind.Talk, "npc_miriam_coffin"),
            ["obj_m04_reach_church"] = B(ObjectiveKind.Reach, "z04_st_brine"),
            ["obj_m04_light_chapel"] = B(ObjectiveKind.LightHaven, "haven_lady_chapel", F("flag_church_haven_lit")),
            ["obj_m04_sexton_key"] = B(ObjectiveKind.PickUp, "qitem_sexton_key", F("flag_has_sexton_key"), B(ObjectiveKind.Flag, "flag_has_sexton_key")),
            ["obj_m04_undercroft"] = B(ObjectiveKind.Reach, "z04u_undercroft"),
            ["obj_m04_lantern_deacon"] = B(ObjectiveKind.Kill, "enemy_elite_lantern_deacon", F("flag_lantern_deacon_dead")),
            ["obj_m04_sermon_book"] = B(ObjectiveKind.ReadLore, "lore_crane_sermon_book", F("flag_read_sermon_book")),
            // quest_m05_the_tide_bishop
            ["obj_m05_descend"] = B(ObjectiveKind.Reach, "z05_cistern"),
            ["obj_m05_cylinder"] = B(ObjectiveKind.Talk, "npc_edmund_whitcombe", null, B(ObjectiveKind.ReadLore, "lore_whitcombe_cylinder")),
            ["obj_m05_crane"] = B(ObjectiveKind.Kill, "enemy_boss_tide_bishop", F("flag_crane_dead")),
            ["obj_m05_fragment"] = B(ObjectiveKind.Kill, "enemy_boss_tide_bishop", F("flag_fragment_silenced"), B(ObjectiveKind.Flag, "flag_fragment_silenced")),
            // quest_s01_the_dark_lamp
            ["obj_s01_cross_causeway"] = B(ObjectiveKind.Reach, "z02b_lighthouse"),
            ["obj_s01_climb_tower"] = B(ObjectiveKind.Reach, "z02b_q01"),
            ["obj_s01_find_keeper"] = B(ObjectiveKind.Talk, "npc_abijah_lowe", F("flag_abijah_met")),
            ["obj_s01_decide_lamp"] = new ObjectiveBinding(ObjectiveKind.Flag, new[] { "flag_lamp_clean", "flag_lamp_hue" }),
            ["obj_s01_return"] = B(ObjectiveKind.TurnIn, "npc_dutch_calloway"),
            // quest_s02_what_the_water_kept
            ["obj_s02_find_nell"] = B(ObjectiveKind.Reach, "z02_q01"),
            ["obj_s02_ring"] = B(ObjectiveKind.PickUp, "qitem_nells_ring"),
            ["obj_s02_return"] = B(ObjectiveKind.TurnIn, "npc_tom_greeley"),
            // quest_s03_a_song_for_ada
            ["obj_s03_farmhouse"] = B(ObjectiveKind.Reach, "z03_q02"),
            ["obj_s03_music_box"] = B(ObjectiveKind.PickUp, "qitem_music_box"),
            ["obj_s03_return"] = B(ObjectiveKind.TurnIn, "npc_ada_thessaly"),
            // quest_s04_the_parish_register
            ["obj_s04_vestry"] = B(ObjectiveKind.Reach, "z04_q02"),
            ["obj_s04_register"] = B(ObjectiveKind.PickUp, "qitem_parish_register", F("flag_register_recovered")),
            ["obj_s04_return"] = B(ObjectiveKind.TurnIn, "npc_miriam_coffin"),
        };

        /// <summary>
        /// World flags set by a fact whatever the quest state (fact syntax as in <see cref="QuestSystem.HasFact"/>):
        /// the three player-lit havens set their <c>flag_*_haven_lit</c> flags (no dialogue line sets them).
        /// </summary>
        public static IReadOnlyDictionary<string, string[]> Act1FactFlags { get; } = new Dictionary<string, string[]>(StringComparer.Ordinal)
        {
            ["haven:haven_harbourmaster_office"] = F("flag_saltworks_haven_lit"),
            ["haven:haven_merrimack_camp"] = F("flag_hollow_haven_lit"),
            ["haven:haven_lady_chapel"] = F("flag_church_haven_lit"),
        };
    }
}
