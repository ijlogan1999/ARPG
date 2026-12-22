using System.Collections.Generic;
using DrownedStar.Core.Items;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Rng;
using Newtonsoft.Json;

namespace DrownedStar.Core.Save
{
    /// <summary>
    /// One save slot: the character, the world/quest state and the shared stash. Plain data, serialized with
    /// <see cref="SaveSerializer"/>. Settings live in a separate <see cref="SettingsSave"/> file so they survive
    /// deleting characters. Bump <see cref="CurrentVersion"/> and add an <see cref="ISaveMigration"/> whenever
    /// the shape changes.
    /// </summary>
    public sealed class SaveGame
    {
        /// <summary>Version written by this build.</summary>
        public const int CurrentVersion = 1;

        /// <summary>Format version of this save.</summary>
        [JsonProperty("version")] public int Version { get; set; } = CurrentVersion;

        /// <summary>Wall-clock time of the save in ISO 8601 UTC, written by the Unity layer (Core never reads the clock).</summary>
        [JsonProperty("saved_at_utc")] public string SavedAtUtc { get; set; }

        /// <summary>Total play time in seconds.</summary>
        [JsonProperty("play_time_s")] public double PlayTimeSeconds { get; set; }

        /// <summary>The character.</summary>
        [JsonProperty("character")] public CharacterSave Character { get; set; } = new CharacterSave();

        /// <summary>World, zone and quest progress.</summary>
        [JsonProperty("world")] public WorldSave World { get; set; } = new WorldSave();

        /// <summary>Shared stash (town).</summary>
        [JsonProperty("stash")] public StashSave Stash { get; set; } = new StashSave();

        /// <summary>Gameplay RNG state so reloading does not reroll the same luck.</summary>
        [JsonProperty("rng")] public RandomState Rng { get; set; }

        /// <summary>False when the save carries no RNG state (older/hand-made saves): reseed instead of restoring.</summary>
        [JsonIgnore] public bool HasRngState => (Rng.Increment & 1UL) == 1UL;
    }

    /// <summary>Base attributes snapshot (Strength, Dexterity, Intellect).</summary>
    public sealed class AttributeSave
    {
        /// <summary>Strength.</summary>
        [JsonProperty("str")] public int Str { get; set; }
        /// <summary>Dexterity.</summary>
        [JsonProperty("dex")] public int Dex { get; set; }
        /// <summary>Intellect.</summary>
        [JsonProperty("int")] public int Int { get; set; }
    }

    /// <summary>The player character.</summary>
    public sealed class CharacterSave
    {
        /// <summary>Display name.</summary>
        [JsonProperty("name")] public string Name { get; set; } = "";

        /// <summary>Class id (classes.json).</summary>
        [JsonProperty("class")] public string ClassId { get; set; } = "";

        /// <summary>Level (recomputed from <see cref="TotalXp"/> on load; kept for the load screen).</summary>
        [JsonProperty("level")] public int Level { get; set; } = 1;

        /// <summary>Cumulative XP.</summary>
        [JsonProperty("xp")] public long TotalXp { get; set; }

        /// <summary>Base attributes at save time (derived from class + level; stored for validation and the load screen).</summary>
        [JsonProperty("attributes")] public AttributeSave Attributes { get; set; } = new AttributeSave();

        /// <summary>Current Life.</summary>
        [JsonProperty("life")] public double Life { get; set; }
        /// <summary>Current Will.</summary>
        [JsonProperty("will")] public double Will { get; set; }
        /// <summary>Current Ward.</summary>
        [JsonProperty("ward")] public double Ward { get; set; }
        /// <summary>Current sanity (0–100).</summary>
        [JsonProperty("sanity")] public double Sanity { get; set; } = 100;
        /// <summary>Evasion entropy counter (MECHANICS 2.3; saved).</summary>
        [JsonProperty("evasion_entropy")] public double EvasionEntropy { get; set; }
        /// <summary>Breakdowns suffered (statistics).</summary>
        [JsonProperty("breakdowns")] public int BreakdownCount { get; set; }
        /// <summary>Dollars.</summary>
        [JsonProperty("gold")] public long Gold { get; set; }

        /// <summary>Allocated Constellation nodes (including the class start).</summary>
        [JsonProperty("allocated_nodes")] public List<string> AllocatedNodes { get; set; } = new List<string>();

        /// <summary>The 6 Rite slots, each with a Rite and up to 3 Glyphs.</summary>
        [JsonProperty("rite_slots")] public List<RiteSlotSave> RiteSlots { get; set; } = new List<RiteSlotSave>();

        /// <summary>Equipped items by slot id (main_hand, ring_l, ...).</summary>
        [JsonProperty("equipment")] public Dictionary<string, ItemInstance> Equipment { get; set; } = new Dictionary<string, ItemInstance>();

        /// <summary>The 12 × 5 inventory.</summary>
        [JsonProperty("inventory")] public List<GridPlacement> Inventory { get; set; } = new List<GridPlacement>();

        /// <summary>The 2 tonic slots (null = empty).</summary>
        [JsonProperty("tonics")] public List<ItemInstance> Tonics { get; set; } = new List<ItemInstance>();

        /// <summary>Quest rewards still to be chosen.</summary>
        [JsonProperty("pending_rewards")] public List<PendingRewardSave> PendingRewards { get; set; } = new List<PendingRewardSave>();
    }

    /// <summary>A quest reward the player has not chosen yet.</summary>
    public sealed class PendingRewardSave
    {
        /// <summary>Quest that gave it.</summary>
        [JsonProperty("quest")] public string QuestId { get; set; }

        /// <summary>How many options may still be taken.</summary>
        [JsonProperty("pick")] public int Pick { get; set; } = 1;

        /// <summary>The items on offer.</summary>
        [JsonProperty("options")] public List<ItemInstance> Options { get; set; } = new List<ItemInstance>();

        /// <summary>A copy with its own list.</summary>
        public PendingRewardSave Clone() => new PendingRewardSave { QuestId = QuestId, Pick = Pick, Options = new List<ItemInstance>(Options) };
    }

    /// <summary>One Rite panel slot.</summary>
    public sealed class RiteSlotSave
    {
        /// <summary>Slot index 0..5 (LMB, RMB, Q, E, R, F by default).</summary>
        [JsonProperty("slot")] public int Slot { get; set; }

        /// <summary>The socketed Rite item, or null.</summary>
        [JsonProperty("rite")] public ItemInstance Rite { get; set; }

        /// <summary>Up to 3 socketed Glyph items (null entries = empty sockets).</summary>
        [JsonProperty("glyphs")] public List<ItemInstance> Glyphs { get; set; } = new List<ItemInstance>();
    }

    /// <summary>Progress of one quest.</summary>
    public sealed class QuestSave
    {
        /// <summary>State.</summary>
        [JsonProperty("state")] public QuestState State { get; set; }

        /// <summary>Completed objective ids.</summary>
        [JsonProperty("objectives")] public List<string> CompletedObjectives { get; set; } = new List<string>();
    }

    /// <summary>Where the player respawns (MECHANICS 9).</summary>
    public sealed class CheckpointSave
    {
        /// <summary>Zone id.</summary>
        [JsonProperty("zone")] public string ZoneId { get; set; }

        /// <summary>Kind: zone_entry, waypoint, haven or boss_door.</summary>
        [JsonProperty("kind")] public string Kind { get; set; }

        /// <summary>Id of the waypoint/haven/entrance, when it has one.</summary>
        [JsonProperty("id")] public string Id { get; set; }
    }

    /// <summary>World and story progress.</summary>
    public sealed class WorldSave
    {
        /// <summary>Zone the player is in.</summary>
        [JsonProperty("zone")] public string CurrentZone { get; set; }

        /// <summary>Respawn point.</summary>
        [JsonProperty("checkpoint")] public CheckpointSave Checkpoint { get; set; }

        /// <summary>Unlocked waypoint ids.</summary>
        [JsonProperty("waypoints")] public List<string> WaypointsUnlocked { get; set; } = new List<string>();

        /// <summary>Zones entered at least once.</summary>
        [JsonProperty("zones_visited")] public List<string> ZonesVisited { get; set; } = new List<string>();

        /// <summary>Quest progress by quest id (absent = not started).</summary>
        [JsonProperty("quests")] public Dictionary<string, QuestSave> Quests { get; set; } = new Dictionary<string, QuestSave>();

        /// <summary>World flags that are set.</summary>
        [JsonProperty("flags")] public List<string> Flags { get; set; } = new List<string>();

        /// <summary>Lore pickups already read (forbidden-reading sanity loss is once per pickup).</summary>
        [JsonProperty("lore_read")] public List<string> LoreRead { get; set; } = new List<string>();

        /// <summary>Chests and secrets already opened.</summary>
        [JsonProperty("opened")] public List<string> OpenedContainers { get; set; } = new List<string>();

        /// <summary>Seen cells of each submap, one bit per cell (absent in older saves).</summary>
        [JsonProperty("explored")] public Dictionary<string, string> Explored { get; set; } = new Dictionary<string, string>();

        /// <summary>Elites/bosses defeated (enemy ids).</summary>
        [JsonProperty("defeated")] public List<string> DefeatedEncounters { get; set; } = new List<string>();

        /// <summary>Unlocked features (e.g. <c>stash</c>).</summary>
        [JsonProperty("unlocked")] public List<string> UnlockedFeatures { get; set; } = new List<string>();

        /// <summary>Safe havens relit by the player.</summary>
        [JsonProperty("havens_lit")] public List<string> HavensLit { get; set; } = new List<string>();

        /// <summary>Unseen spawn points cleared.</summary>
        [JsonProperty("unseen_cleared")] public List<string> UnseenPointsCleared { get; set; } = new List<string>();

        /// <summary>Submaps and quest markers reached.</summary>
        [JsonProperty("locations_reached")] public List<string> LocationsReached { get; set; } = new List<string>();

        /// <summary>Quest-system fact ledger (<c>reach:</c>, <c>pickup:</c>, <c>lore:</c>, <c>haven:</c>, <c>talk:</c>, <c>points:</c> entries) so objectives done before a quest starts still count.</summary>
        [JsonProperty("quest_facts")] public List<string> QuestFacts { get; set; } = new List<string>();

        /// <summary>Kills of enemies that quest objectives count, by enemy id.</summary>
        [JsonProperty("kill_counts")] public Dictionary<string, int> KillCounts { get; set; } = new Dictionary<string, int>();
    }

    /// <summary>The shared stash.</summary>
    public sealed class StashSave
    {
        /// <summary>Tabs, each 12 × 12.</summary>
        [JsonProperty("tabs")] public List<StashTabSave> Tabs { get; set; } = new List<StashTabSave>();
    }

    /// <summary>One stash tab.</summary>
    public sealed class StashTabSave
    {
        /// <summary>Player-chosen name.</summary>
        [JsonProperty("name")] public string Name { get; set; } = "";

        /// <summary>Items.</summary>
        [JsonProperty("items")] public List<GridPlacement> Items { get; set; } = new List<GridPlacement>();
    }

    /// <summary>
    /// Implemented by every system with persistent state (inventory, quests, constellation, progression, sanity).
    /// The save manager calls <see cref="WriteTo"/> on all of them to build a save and <see cref="ReadFrom"/> after load.
    /// </summary>
    public interface ISaveable
    {
        /// <summary>Copies this system's state into the save model.</summary>
        void WriteTo(SaveGame save);

        /// <summary>Restores this system's state from a loaded save (already migrated to the current version).</summary>
        void ReadFrom(SaveGame save);
    }
}
