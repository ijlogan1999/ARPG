using System;
using System.Collections.Generic;
using UnityEngine;

namespace DrownedStar.Game.Animation
{
    /// <summary>Every animation clip by set and name, built by the art pipeline from the manifests.</summary>
    public sealed class ClipLibrary : ScriptableObject
    {
        /// <summary>Clips that any humanoid can play.</summary>
        public const string Shared = "";
        /// <summary>Shambling movement of the drowned.</summary>
        public const string Drowned = "drowned";

        /// <summary>Attacks with a short step, for long skirts.</summary>
        public const string Skirt = "skirt";

        /// <summary>Attacks with a long shaft in both hands.</summary>
        public const string Pole = "pole";
        /// <summary>Attacks with a fork in the right hand and a load in the left.</summary>
        public const string Fork = "fork";
        /// <summary>Clips for the scarecrow: the blade in his right hand stays clear of the hat.</summary>
        public const string Sickle = "sickle";
        /// <summary>Clips for somebody whose roots stand in the ground: the hips do not move.</summary>
        public const string Rooted = "rooted";
        /// <summary>Clips for the bishop, who strikes with the crook of his staff.</summary>
        public const string Staff = "staff";
        /// <summary>Clips for the bishop changed: no staff any more, a hand of feelers that trails behind every movement.</summary>
        public const string Claw = "claw";

        /// <summary>Sets whose clips are files of their own, A_set_name.</summary>
        public static readonly string[] Holds = { Skirt, Pole, Fork, Sickle, Rooted, Staff, Claw };

        private const int Stances = 3;

        // People with a name stand as they are: the old one stooped, the landlady with folded hands.
        private static readonly Dictionary<string, int> Own = new Dictionary<string, int>
        {
            ["npc_ozias_pell"] = 3, ["npc_ruth_ingersoll"] = 1, ["npc_silas_penhallow"] = 4, ["npc_adelaide_voss"] = 3, ["npc_townsfolk_female"] = 1, ["npc_constance_wainwright"] = 4,
            ["npc_delphine_rook"] = 5, ["npc_amos_tilley"] = 5, ["npc_dutch_calloway"] = 2, ["npc_winifred_oakes"] = 3, ["npc_townsfolk_male"] = 6, ["npc_ada_thessaly"] = 1,
            ["npc_miriam_coffin"] = 4, ["npc_abijah_lowe"] = 5, ["npc_tom_greeley"] = 7, ["npc_eben_coffin"] = 8, ["npc_hollis_marsh"] = 9
        };

        // What those sit on who do not stand: a thing of the catalog and how high it is made.
        private static readonly Dictionary<string, (string, float)> Seats = new Dictionary<string, (string, float)>
        {
            ["npc_tom_greeley"] = ("set_crate", 0.75f), ["npc_hollis_marsh"] = ("set_crate", 0.75f), ["npc_eben_coffin"] = ("set_pew", 1)
        };

        /// <summary>The seat of somebody who sits, or null.</summary>
        public static (string Prop, float Height)? SeatOf(string id) => id != null && Seats.TryGetValue(id, out (string, float) seat) ? seat : ((string, float)?)null;

        /// <summary>The way somebody of the town stands; always the same for the same person.</summary>
        public static string PeopleSet(string id)
        {
            if (id != null && Own.TryGetValue(id, out int own)) return "people_" + own;
            int sum = 0;
            foreach (char c in id ?? "") sum = (sum * 31 + c) & 0xffff;
            return "people_" + (1 + sum % Stances);
        }

        /// <summary>Where an enemy looks for its clips, first set first.</summary>
        public static string[] EnemySets(string id, string animSet)
        {
            if (animSet == "own") return new[] { id };
            var sets = new List<string>();
            if (id == "enemy_named_nell_greeley" || id == "enemy_brine_spitter") sets.Add(Skirt);
            if (id == "enemy_elite_wreck_captain" || id == "enemy_tidebound_dockhand") sets.Add(Pole);
            if (id == "enemy_mini_orchard_father") sets.Add(Fork);
            if (id == "enemy_boss_tide_bishop") sets.Add(Staff);
            if (id == "enemy_boss_tide_bishop_p2" || id == "enemy_boss_tide_bishop_p3") sets.Add(Claw);
            if (id == "enemy_hue_scarecrow") sets.Add(Sickle);
            if (id == "enemy_mini_orchard_father_p2") sets.Add(Rooted);
            if (animSet == "drowned") sets.Add(Drowned);
            sets.Add(Shared);
            return sets.ToArray();
        }

        // Two ways each, so that a room full of dead does not look stamped. Long robes go down on their knees and stay a robe.
        private static readonly Dictionary<string, string[]> Falls = new Dictionary<string, string[]>
        {
            ["enemy_boss_tide_bishop"] = new[] { "death_front", "death_front" }, ["enemy_boss_tide_bishop_p2"] = new[] { "death_front", "death_front" }, ["enemy_boss_tide_bishop_p3"] = new[] { "death_front", "death_front" },
            ["enemy_named_nell_greeley"] = new[] { "death_front", "death_front" }, ["enemy_hearer"] = new[] { "death_kneel", "death_front" },
            ["enemy_mini_orchard_father"] = new[] { "death_front", "death_front" }, ["enemy_mini_orchard_father_p2"] = new[] { "death_front", "death_front" }, ["enemy_hue_scarecrow"] = new[] { "death_front", "death_front" },
            ["enemy_grey_husk"] = new[] { "death_side", "death_front" }, ["enemy_gill_gutter"] = new[] { "death_back", "death_side" }, ["enemy_drowned_diver"] = new[] { "death_side", "death_side" },
            ["enemy_brine_spitter"] = new[] { "death_front", "death_front" }, ["enemy_tidebound_dockhand"] = new[] { "death_side", "death_front" }, ["enemy_congregation_gunman"] = new[] { "death_front", "death_side" }, ["enemy_elite_lantern_deacon"] = new[] { "death_front", "death_front" }, ["enemy_unseen_usher"] = new[] { "death_side", "death_front" }
        };

        /// <summary>How somebody falls. What stands out from the back (staff, branches, beam) must not end up under the body.</summary>
        public static string Death(string id, float chance)
        {
            if (id != null && Falls.TryGetValue(id, out string[] own)) return own[chance < 0.5f ? 0 : 1];
            return chance < 0.5f ? "death_back" : "death_front";
        }

        [Serializable]
        public struct Entry
        {
            /// <summary>Class id, creature id, <see cref="Drowned"/> or <see cref="Shared"/>.</summary>
            public string set;
            public string name;
            public AnimationClip clip;
            /// <summary>Ground speed the feet match (m/s), 0 for clips that stay in place.</summary>
            public float speed;
            public bool loop;
        }

        [SerializeField] private List<Entry> entries = new List<Entry>();
        [SerializeField] private float baseHumanScale = 1;
        private Dictionary<(string, string), Entry> _byName;

        /// <summary>Human scale of the rig the clips were made on; bigger bodies cover more ground per step.</summary>
        public float BaseHumanScale => baseHumanScale;
        public IReadOnlyList<Entry> Entries => entries;

        /// <summary>Fills the library (art pipeline).</summary>
        public void Set(List<Entry> list, float humanScale)
        {
            entries = list;
            baseHumanScale = humanScale;
            _byName = null;
        }

        /// <summary>Finds a clip in the first of the sets that has it.</summary>
        public bool TryFind(IReadOnlyList<string> sets, string name, out Entry entry)
        {
            if (_byName == null)
            {
                _byName = new Dictionary<(string, string), Entry>();
                foreach (Entry e in entries) _byName[(e.set, e.name)] = e;
            }
            foreach (string set in sets) if (_byName.TryGetValue((set, name), out entry)) return true;
            entry = default;
            return false;
        }
    }
}
