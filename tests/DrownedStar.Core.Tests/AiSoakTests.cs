using System;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using Xunit;
using Xunit.Abstractions;

namespace DrownedStar.Core.Tests
{
    public class AiSoakTests
    {
        private readonly ITestOutputHelper _out;
        public AiSoakTests(ITestOutputHelper output) { _out = output; }

        [Fact]
        public void CatalogBuildsAProfileAndBehaviourForEveryEnemy()
        {
            var cat = new AiCatalog(TestData.Db);
            foreach (EnemyDef e in TestData.Db.Enemies)
            {
                AiProfile p = cat.Get(e.Id);
                Assert.NotNull(AiBehaviours.Create(p, false));
                Assert.NotNull(AiBehaviours.Create(p, true));
                Assert.NotEmpty(p.Attacks);
                foreach (AiAttack a in p.Attacks)
                {
                    Assert.NotEmpty(a.Windups);
                    Assert.NotEmpty(a.Telegraphs);
                }
            }
        }

        public static IEnumerable<object[]> EnemyIds()
        {
            foreach (EnemyDef e in TestData.Db.Enemies) yield return new object[] { e.Id };
        }

        [Theory]
        [MemberData(nameof(EnemyIds))]
        public void EveryEnemyFightsTheReferencePlayerFor60sWithTelegraphsBeforeEveryHit(string enemyId)
        {
            var h = new AiCombatHarness(TestData.Db, CombatTestUtil.Registry, "gunfighter", 12, 99);
            h.World.Lights.Add(new Position3(4, 0, 4));
            h.World.Corners.Add(new Position3(8, 0, 8));
            h.World.Corners.Add(new Position3(-8, 0, 8));
            h.World.WallAnchors.Add(new Position3(5, 0, 0));
            h.World.WallAnchors.Add(new Position3(-5, 0, 2));
            h.World.Water.Add(new SimpleAiWorld.Circle(new Position3(10, 0, 10), 3));
            h.World.CoverPoints.Add(new Position3(6, 0, 6));
            h.Player.SanitySystem.Lose(70, "test"); // low sanity so Unseen manifest
            h.PlayerDps *= 0.1; // let the monster live long enough to use its kit
            var audit = new TelegraphAudit();
            h.Director.Spawn(enemyId, 12, MonsterRarity.Normal, new Position3(0, 0, 7), new AiSpawnOptions { Aggro = true });
            h.PlayerRange = 0; // hold fire for the first 8 s so even one-hit monsters show their kit
            for (int i = 0; i < 1200; i++)
            {
                if (i == 160) h.PlayerRange = 12;
                h.Step(0.05);
                audit.Record(h.Director);
            }
            _out.WriteLine(enemyId + ": " + h.Stats + " audit checked " + audit.Checked + "/" + audit.Requests);
            audit.AssertClean();
            Assert.True(h.Stats.Telegraphs > 0, enemyId + " never telegraphed");
        }
    }
}
