using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Stats;
using NUnit.Framework;
using UnityEngine;

namespace DrownedStar.Tests
{
    /// <summary>Proves the engine-free Core and the real Assets/Data load inside Unity's runtime.</summary>
    public sealed class GameDatabaseLoadTests
    {
        private static GameDatabase Load() => GameDatabase.LoadFromDirectory(Application.dataPath + "/Data");

        [Test]
        public void RealData_LoadsAndResolves()
        {
            GameDatabase db = Load();
            Assert.AreEqual(3, db.Classes.Count());
            Assert.AreEqual(21, db.Enemies.Count());
            Assert.AreEqual("Torn Page", db.Rites.Get("rite_torn_page").Name);
            Assert.IsTrue(db.Zones.Contains("z01_rail_cut"));
        }

        [Test]
        public void RealData_BuildsStatsAndAiCatalog()
        {
            GameDatabase db = Load();
            Assert.IsTrue(StatRegistry.FromDatabase(db).Contains("max_life"));
            var catalog = new AiCatalog(db);
            foreach (EnemyDef e in db.Enemies) Assert.IsNotNull(catalog.Get(e.Id), e.Id);
        }
    }
}
