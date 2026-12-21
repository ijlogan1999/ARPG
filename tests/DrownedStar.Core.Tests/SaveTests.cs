using System.Collections.Generic;
using DrownedStar.Core.Items;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Save;
using Newtonsoft.Json.Linq;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class SaveTests
    {
        private static SaveGame Sample()
        {
            var rng = new Pcg32(ulong.MaxValue - 5, 77);
            rng.NextUInt();
            var save = new SaveGame
            {
                SavedAtUtc = "2026-12-21T19:44:00Z",
                PlayTimeSeconds = 3723.5,
                Rng = rng.GetState(),
            };
            CharacterSave c = save.Character;
            c.Name = "Ada";
            c.ClassId = "occult_scholar";
            c.Level = 7;
            c.TotalXp = 6000;
            c.Attributes = new AttributeSave { Str = 18, Dex = 20, Int = 42 };
            c.Life = 101.25; c.Will = 60; c.Ward = 12; c.Sanity = 48.5; c.EvasionEntropy = 37; c.Gold = 512; c.BreakdownCount = 1;
            c.AllocatedNodes.AddRange(new[] { "node_s_start", "node_s_minor_1" });
            c.Equipment["main_hand"] = new ItemInstance
            {
                InstanceId = "it_1", Kind = ItemKind.Equipment, DefinitionId = "base_ritual_dagger", Rarity = "rare", ItemLevel = 7,
                Identified = false, RareName = "Grave Lantern",
                Implicits = { new AffixRoll { Values = { 12 } } },
                Affixes = { new AffixRoll { AffixId = "affix_x", Tier = 2, Values = { 3, 7.5 } } },
            };
            c.Inventory.Add(new GridPlacement { X = 3, Y = 1, Item = new ItemInstance { InstanceId = "it_2", Kind = ItemKind.Reagent, DefinitionId = "reag_salt", StackCount = 7 } });
            c.Tonics.Add(new ItemInstance { InstanceId = "it_3", Kind = ItemKind.Tonic, DefinitionId = "base_tonic_restorative_small", Charges = 20 });
            c.Tonics.Add(null);
            c.RiteSlots.Add(new RiteSlotSave
            {
                Slot = 0,
                Rite = new ItemInstance { InstanceId = "it_4", Kind = ItemKind.Rite, DefinitionId = "rite_torn_page" },
                Glyphs = { new ItemInstance { InstanceId = "it_5", Kind = ItemKind.Glyph, DefinitionId = "glyph_x" }, null, null },
            });
            WorldSave w = save.World;
            w.CurrentZone = "z02_saltworks";
            w.Checkpoint = new CheckpointSave { ZoneId = "z02_saltworks", Kind = "waypoint", Id = "wp_saltworks" };
            w.WaypointsUnlocked.Add("wp_saltworks");
            w.ZonesVisited.AddRange(new[] { "z01_rail_cut", "z00_marrow_harbor", "z02_saltworks" });
            w.Quests["quest_a"] = new QuestSave { State = QuestState.Ready, CompletedObjectives = { "obj_1" } };
            w.Flags.Add("flag_x");
            w.LoreRead.Add("lore_y");
            save.Stash.Tabs.Add(new StashTabSave { Name = "Tab 1" });
            return save;
        }

        [Fact]
        public void SaveRoundTripsExactly()
        {
            SaveGame original = Sample();
            string json = SaveSerializer.Serialize(original);
            SaveGame loaded = SaveSerializer.Deserialize(json);
            Assert.Equal(json, SaveSerializer.Serialize(loaded));
            Assert.Equal(SaveGame.CurrentVersion, loaded.Version);
            Assert.Equal("occult_scholar", loaded.Character.ClassId);
            Assert.Equal(48.5, loaded.Character.Sanity);
            Assert.Equal(ItemKind.Equipment, loaded.Character.Equipment["main_hand"].Kind);
            Assert.Equal(new[] { 3, 7.5 }, loaded.Character.Equipment["main_hand"].Affixes[0].Values);
            Assert.Null(loaded.Character.Tonics[1]);
            Assert.Equal(3, loaded.Character.RiteSlots[0].Glyphs.Count);
            Assert.Equal(QuestState.Ready, loaded.World.Quests["quest_a"].State);
            Assert.Contains("\"ready\"", json);      // enums are snake_case strings
            Assert.Contains("\"equipment\"", json);

            // RNG state survives, so the next roll after load equals the next roll before save.
            var before = new Pcg32(original.Rng);
            var after = new Pcg32(loaded.Rng);
            Assert.Equal(before.NextUInt(), after.NextUInt());
        }

        [Fact]
        public void RejectsNewerCorruptOrVersionlessSaves()
        {
            Assert.Throws<SaveLoadException>(() => SaveSerializer.Deserialize("{ \"version\": 999 }"));
            Assert.Throws<SaveLoadException>(() => SaveSerializer.Deserialize("{ not json"));
            Assert.Throws<SaveLoadException>(() => SaveSerializer.Deserialize("{ \"character\": {} }"));
            Assert.Throws<SaveLoadException>(() => SaveSerializer.Deserialize(""));
            Assert.Throws<SaveLoadException>(() => SaveSerializer.Deserialize("{ \"version\": 1, \"play_time_s\": \"soon\" }"));
        }

        private sealed class V0ToV1 : ISaveMigration
        {
            public int FromVersion => 0;

            public JObject Migrate(JObject save)
            {
                // v0 stored the class under "cls".
                var ch = (JObject)save["character"];
                ch["class"] = ch["cls"];
                ch.Remove("cls");
                save["version"] = 1;
                return save;
            }
        }

        [Fact]
        public void MigratesOlderSaves()
        {
            SaveSerializer.RegisterMigration(new V0ToV1());
            SaveGame s = SaveSerializer.Deserialize("{ \"version\": 0, \"character\": { \"cls\": \"zealot\" } }");
            Assert.Equal("zealot", s.Character.ClassId);
            Assert.Equal(1, s.Version);
        }

        [Fact]
        public void SettingsDefaultsComeFromDataAndRoundTrip()
        {
            SettingsSave s = SettingsSave.CreateDefault(TestData.Db);
            Assert.Equal(0.25, s.Accessibility.HallucinationTellStrength);
            Assert.Equal(1.0, s.Accessibility.DistortionIntensity);
            s.Keybinds["dodge"] = new KeybindSetting { Primary = "<Keyboard>/leftShift" };
            string json = SaveSerializer.SerializeSettings(s);
            SettingsSave back = SaveSerializer.DeserializeSettings(json);
            Assert.Equal(json, SaveSerializer.SerializeSettings(back));
            Assert.Equal("<Keyboard>/leftShift", back.Keybinds["dodge"].Primary);
            // Missing fields keep defaults.
            SettingsSave partial = SaveSerializer.DeserializeSettings("{ \"version\": 1, \"audio\": { \"music\": 0.3 } }");
            Assert.Equal(0.3, partial.Audio.Music);
            Assert.Equal(1.0, partial.Audio.Master);
            Assert.True(partial.Accessibility.WhisperTextEnabled);
        }
    }
}
