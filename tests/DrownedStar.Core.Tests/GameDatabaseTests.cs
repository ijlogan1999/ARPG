using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DrownedStar.Core.Data;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class GameDatabaseTests
    {
        [Fact]
        public void LoadsRealDataWithExpectedCounts()
        {
            GameDatabase db = TestData.Db;
            Assert.Equal(241, db.Stats.Count);
            Assert.Equal(3, db.Classes.Count);
            Assert.Equal(133, db.Nodes.Count);
            Assert.Equal(27 + 3, db.Rites.Count);
            Assert.Equal(10, db.Glyphs.Count);
            Assert.Equal(82, db.ItemBases.Count);
            Assert.Equal(23, db.ItemClasses.Count);
            Assert.Equal(77, db.Affixes.Count);
            Assert.Equal(12, db.Uniques.Count);
            Assert.Equal(20, db.UniqueEffects.Count);
            Assert.Equal(8, db.Reagents.Count);
            Assert.Equal(9, db.Tonics.Count);
            Assert.Equal(9, db.TonicAffixes.Count);
            Assert.Equal(18, db.LootTables.Count);
            Assert.Single(db.Vendors);
            Assert.Equal(11, db.MonsterMods.Count);
            Assert.Equal(5, db.MonsterRarities.Count);
            Assert.Equal(21, db.Enemies.Count);
            Assert.Equal(10, db.Zones.Count);
            Assert.Equal(41, db.PackTemplates.Count);
            Assert.Equal(24, db.Npcs.Count);
            Assert.Equal(10, db.Quests.Count);
            Assert.Equal(50, db.QuestFlags.Count);
            Assert.Equal(10, db.QuestItems.Count);
            Assert.Equal(23, db.LorePickups.Count);
            Assert.Equal(28, db.Actions.Count);
            Assert.Equal(29, db.DialogueScenes.Count);
            Assert.Equal(344, db.DialogueLines.Count);
            Assert.Equal(7, db.RiteStatuses.Count);
            Assert.Equal(35, db.InsightOps.Count);
            Assert.Equal(100, db.Progression.XpTable.Count);
            Assert.Equal(100, db.Progression.MonsterScaling.Count);
            Assert.Equal(133, db.Constellation.NodeCount);
        }

        [Fact]
        public void ResolvesReferences()
        {
            GameDatabase db = TestData.Db;
            ClassDef scholar = db.Classes.Get("occult_scholar");
            Assert.Equal("occult_scholar", db.Nodes.Get(scholar.StartNode).ClassStart);
            Assert.Equal("occult_scholar", db.Rites.Get(scholar.StartingRite).ClassId);
            Assert.NotEmpty(db.Constellation.Neighbours(scholar.StartNode));
            var (enemy, attack) = db.GetAttack(db.Enemies[0].Attacks[0].Id);
            Assert.Same(db.Enemies[0], enemy);
            Assert.Same(db.Enemies[0].Attacks[0], attack);
            DialogueLine line = db.DialogueLines[0];
            Assert.Contains(line, db.GetSceneOfLine(line.Id).Lines);
            Assert.Equal(20.0, db.GetMonsterScaling(1).Life, 6);
        }

        [Fact]
        public void UnknownIdThrowsWithTypeAndId()
        {
            var ex = Assert.Throws<KeyNotFoundException>(() => TestData.Db.Rites.Get("rite_does_not_exist"));
            Assert.Contains("rite", ex.Message);
            Assert.Contains("rite_does_not_exist", ex.Message);
        }

        [Fact]
        public void PolymorphicFieldsDeserialise()
        {
            GameDatabase db = TestData.Db;
            var lists = db.Enemies.SelectMany(e => e.Attacks).Where(a => a.WindupS.WasArray).ToList();
            Assert.NotEmpty(lists);
            Assert.All(lists, a => Assert.True(a.WindupS.Count > 1));
            Assert.Contains(db.Enemies, e => e.AggroRadiusM != null && e.AggroRadiusM.Text == "always aware");
            Assert.Contains(db.Enemies, e => e.Arena != null && e.Arena.Value != null && e.Arena.Value.WaterLevels.Count > 0);
            Assert.Contains(db.Enemies, e => e.Arena != null && e.Arena.Text != null);
        }

        // ------------------------------------------------------------------ failure modes

        private static List<DataSource> RealSources()
        {
            string root = TestData.DataDirectory;
            return Directory.GetFiles(root, "*.json", SearchOption.AllDirectories)
                .Select(f => new DataSource(Path.GetRelativePath(root, f), File.ReadAllText(f)))
                .Where(s => !s.RelativePath.StartsWith("_schemas/"))
                .ToList();
        }

        private static DataLoadException LoadWith(Func<DataSource, DataSource> patch)
        {
            var sources = RealSources().Select(patch).Where(s => s != null).ToList();
            return Assert.Throws<DataLoadException>(() => GameDatabase.LoadFromSources(sources));
        }

        [Fact]
        public void LoadFromSourcesMatchesDirectoryLoad()
        {
            GameDatabase db = GameDatabase.LoadFromSources(RealSources());
            Assert.Equal(TestData.Db.Rites.Count, db.Rites.Count);
            Assert.Equal(TestData.Db.DialogueLines.Count, db.DialogueLines.Count);
        }

        [Fact]
        public void MissingFileFailsLoudly()
        {
            var ex = LoadWith(s => s.RelativePath == "glyphs.json" ? null : s);
            Assert.Contains(ex.Errors, e => e.Contains("glyphs.json") && e.Contains("missing"));
        }

        [Fact]
        public void UnknownFieldFailsLoudly()
        {
            var ex = LoadWith(s => s.RelativePath == "npcs.json"
                ? new DataSource(s.RelativePath, s.Json.Replace("\"special_speakers\"", "\"surprise\": 1, \"special_speakers\""))
                : s);
            Assert.Contains(ex.Errors, e => e.StartsWith("npcs.json") && e.Contains("surprise"));
        }

        [Fact]
        public void BrokenReferenceFailsLoudly()
        {
            var ex = LoadWith(s => s.RelativePath == "classes.json"
                ? new DataSource(s.RelativePath, s.Json.Replace("\"starting_rite\": \"rite_torn_page\"", "\"starting_rite\": \"rite_nope\""))
                : s);
            Assert.Contains(ex.Errors, e => e.Contains("rite_nope") && e.Contains("unresolved"));
        }

        [Fact]
        public void MalformedJsonFailsLoudly()
        {
            var ex = LoadWith(s => s.RelativePath == "vendors.json" ? new DataSource(s.RelativePath, "{ \"version\": 1, ") : s);
            Assert.Contains(ex.Errors, e => e.StartsWith("vendors.json"));
        }

        [Fact]
        public void BadEnumValueFailsLoudly()
        {
            var ex = LoadWith(s => s.RelativePath == "classes.json"
                ? new DataSource(s.RelativePath, s.Json.Replace("\"primary_attribute\": \"int\"", "\"primary_attribute\": \"wis\""))
                : s);
            Assert.Contains(ex.Errors, e => e.Contains("primary_attribute") && e.Contains("wis"));
        }
    }
}
