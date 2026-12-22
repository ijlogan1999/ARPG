using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Items;
using DrownedStar.Core.Loot;
using DrownedStar.Core.Session;
using DrownedStar.Core.World;
using Xunit;

namespace DrownedStar.Core.Tests
{
    /// <summary>The museum's skeletons: exhibits until somebody is close, and the great one that guards the research room.</summary>
    public class ExhibitTests
    {
        private const string Crawler = "enemy_lath_crawler", Great = "enemy_elite_unclassified";
        private static GameDatabase Db => TestData.Db;
        private static Position3 P(double x, double z) => new Position3((float)x, 0, (float)z);
        private static AiSpawnOptions OnStand(double yaw = 90) => new AiSpawnOptions { StartState = "disguised", ExhibitYaw = yaw };

        private static void DamageTo(AiAgent a, double pct)
        {
            a.Monster.ApplyDamage(new DamageResult { LifeLost = a.Monster.Life.Current - a.Monster.Life.Max * pct / 100 });
            a.Director.NotifyMonsterHit(a);
        }

        [Fact]
        public void ACrawlerOnAStandWaitsUntilSomebodyIsCloseThenWakesAndFights()
        {
            var k = new AiTestKit(3, "z00a_museum_ruin");
            k.World.PlayerPosition = P(0, 3.4);
            AiAgent a = k.Spawn(Crawler, 0, 0, OnStand());
            k.Run(5);
            Assert.True(a.IsDisguised && a.Intent.Visible && a.Intent.LockFacing && !a.Engaged);
            Assert.Equal(0, a.AwakenProgress);

            k.World.PlayerPosition = P(0, 2.8);
            k.Until(() => !a.IsDisguised, 0.2, "it wakes at 3 m");
            Assert.False(a.Engaged);
            Assert.InRange(a.AwakenProgress, 0, 0.2);
            k.Run(0.5);
            Assert.False(a.IsAttacking, "no attack while it unfolds");
            k.Until(() => a.Engaged, 0.8, "awake after exhibit_wake_s");
            Assert.Equal(-1, a.AwakenProgress);
            k.Until(() => a.IsAttacking, 3, "it attacks");
            Assert.NotEqual("atk_crawler_wall_burst", a.CurrentAttack.Id);
            DamageTo(a, 20);
            for (int i = 0; i < 80; i++) { k.Run(0.1); Assert.NotEqual(AiState.Hidden, a.State); } // it came from a stand and has no wall to go back into
        }

        [Fact]
        public void AHitFromAfarWakesAnExhibitAndNothingPushesItBefore()
        {
            var k = new AiTestKit(3, "z00a_museum_ruin");
            k.World.PlayerPosition = P(0, 9);
            AiAgent a = k.Spawn(Crawler, 0, 0, OnStand());
            k.Run(1);
            a.AddPush(P(0, 2));
            Assert.Equal(0f, a.TakePush(1).Z);
            DamageTo(a, 90);
            k.Run(0.1);
            Assert.Equal("awaken", a.BehaviourState);
            k.Until(() => a.Engaged, 1.5, "awake");
        }

        [Fact]
        public void CrawlersInOtherAreasStillComeOutOfTheWalls()
        {
            var k = new AiTestKit(3, "z02_saltworks");
            k.World.PlayerPosition = P(0, 9);
            AiAgent a = k.Spawn(Crawler, 0, 0);
            k.Run(0.5);
            Assert.Equal(AiState.Hidden, a.State);
            Assert.False(a.IsExhibit);
            k.World.PlayerPosition = P(0, 5);
            k.Until(() => a.IsAttacking, 0.5, "burst");
            Assert.Equal("atk_crawler_wall_burst", a.CurrentAttack.Id);
        }

        [Fact]
        public void TheGreatSkeletonWakesFightsAndComesApart()
        {
            var k = new AiTestKit(5, "z00a_museum_ruin");
            k.World.PlayerPosition = P(0, 7);
            AiAgent a = k.Spawn(Great, 0, 0, OnStand(), level: 2);
            var b = (GreatSkeletonBehaviour)a.Behaviour;
            k.Run(3);
            Assert.True(a.IsDisguised);
            Assert.False(b.IsAwake);

            k.World.PlayerPosition = P(0, 5.5);
            k.Until(() => b.IsAwake, 0.2, "it wakes");
            Assert.True(a.Monster.Invulnerable); // nothing hurts it while it tears itself loose
            k.Run(1);
            Assert.False(a.IsAttacking);
            k.Until(() => a.IsAttacking, 4, "first attack");
            Assert.False(a.Monster.Invulnerable);
            Assert.Equal("p1", b.Encounter.CurrentId);

            var used = new HashSet<string>();
            void Fight(double seconds, double distance)
            {
                for (double t = 0; t < seconds; t += 0.1)
                {
                    k.World.PlayerPosition = AiMath.Offset(a.Position, P(0, 1), distance);
                    k.Run(0.1);
                    if (a.IsAttacking) used.Add(a.CurrentAttack.Id);
                }
            }
            Fight(15, 3);
            Fight(15, 7);
            Assert.Equal(new[] { "atk_unclassified_lunge", "atk_unclassified_sweep" }, used.OrderBy(x => x));
            DamageTo(a, 45);
            Fight(20, 6);
            Assert.Equal("p2", b.Encounter.CurrentId);
            Assert.Contains("atk_unclassified_bones", used);
            k.Audit.AssertClean();
        }

        [Fact]
        public void TheGreatSkeletonAlsoWakesAtTheWayOutAndWhenHit()
        {
            var k = new AiTestKit(5, "z00a_museum_ruin");
            k.World.PlayerPosition = P(0, 20);
            AiAgent a = k.Spawn(Great, 0, 0, OnStand(), level: 2);
            var b = (GreatSkeletonBehaviour)a.Behaviour;
            b.WayOut = P(0, 24);
            k.Until(() => b.IsAwake, 0.2, "near the way out");

            AiAgent other = k.Spawn(Great, 50, 0, OnStand(), level: 2);
            k.Run(1);
            Assert.True(other.IsDisguised);
            DamageTo(other, 95);
            Assert.True(((GreatSkeletonBehaviour)other.Behaviour).IsAwake);
        }

        [Fact]
        public void BlowsReachItFromHeadToTail()
        {
            var k = new AiTestKit(5, "z00a_museum_ruin");
            AiAgent a = k.Spawn(Great, 0, 0, OnStand(), level: 2), small = k.Spawn(Crawler, 0, 0, OnStand());
            a.Facing = small.Facing = P(1, 0);
            Assert.Equal(2.6, a.BodyPoint(P(9, 1)).X, 2);
            Assert.Equal(-1.5, a.BodyPoint(P(-1.5, 3)).X, 2);
            Assert.Equal(0, small.BodyPoint(P(9, 1)).X, 2);
        }

        [Fact]
        public void WhenThePlayerDiesItIsAnExhibitAgainWithFullLife()
        {
            var k = new AiTestKit(5, "z00a_museum_ruin");
            k.World.PlayerPosition = P(0, 4);
            AiAgent a = k.Spawn(Great, 0, 0, OnStand(77), level: 2);
            k.Run(4);
            DamageTo(a, 40);
            k.World.PlayerPosition = P(0, 60);
            k.Director.ResetForPlayerRespawn();
            k.Run(0.2);
            Assert.True(a.IsDespawned);
            AiAgent again = k.Director.Agents.Single(x => !x.IsDespawned && x.Profile.Enemy.Id == Great);
            Assert.True(again.IsDisguised && again.Monster.Life.IsFull);
            Assert.Equal(77, again.Options.ExhibitYaw);
        }

        [Fact]
        public void OnceKilledItStaysDeadAndTheWayStartsUpstairs()
        {
            var s = new GameSession(Db, "zealot", 1, 11, new SimpleAiWorld());
            s.BeginUnarmed();
            s.World.StartNewGame();
            s.Quests.TryStart(GameSession.OpeningQuest);
            ZoneDef ruin = Db.Zones.Get(GameSession.RuinZone);
            ZoneBoss boss = ruin.Bosses.Single();
            Position3 door = s.CheckpointPosition();
            Assert.True(ZoneMap.Distance(door, ZoneMap.Place(ruin, ruin.Entrances[0].Submap, ruin.Entrances[0].PosM)) < 0.1);
            s.World.ReachLocation("z00a_upper");
            Assert.True(s.CheckpointPosition().Z > ZoneMap.SubmapSpacing, "upstairs");

            Assert.False(s.IsBossGone(boss));
            AiAgent a = s.SpawnBoss(boss);
            Assert.True(a.IsDisguised);
            s.Bus.Publish(new OnEntityKilled(a.Monster, s.Player, MonsterRarity.Unique, Great));
            Assert.True(s.IsBossGone(boss));
        }

        [Fact]
        public void ItDropsARareForCertainAndNoMagicBeforeTheArtifact()
        {
            var dropper = new LootDropper(ItemFixtures.Gen);
            var rng = new Rng.Pcg32(4, 4);
            for (int i = 0; i < 60; i++)
            {
                LootResult r = dropper.Roll(dropper.TableForEnemy(Great, MonsterRarity.Unique), new LootContext { AreaLevel = 2, PlayerClassId = "zealot", MonsterRarity = MonsterRarity.Unique, FirstKill = true, NoMagic = true }, rng);
                Assert.Contains(r.Items, x => RarityIds.Rank(x.Rarity) >= RarityIds.Rank(RarityIds.Rare) && x.Kind == ItemKind.Equipment);
                Assert.DoesNotContain(r.Items, x => x.Kind == ItemKind.Rite || x.Kind == ItemKind.Glyph);
            }
        }

        [Fact]
        public void NoOtherMonsterStandsInItsRoom()
        {
            ZoneDef ruin = Db.Zones.Get(GameSession.RuinZone);
            Position3 boss = ZoneMap.Place(ruin, ruin.Bosses[0].Submap, ruin.Bosses[0].PosM);
            Assert.Empty(ruin.ElitePacks);
            foreach (ZoneFixedPack p in ruin.FixedPacks) Assert.True(ZoneMap.Distance(boss, ZoneMap.Place(ruin, p.Submap, p.PosM)) > 24, p.Id);
            Assert.True(ruin.FixedPacks.Count(p => p.ExhibitYawDeg != null) >= 5);
            foreach (ZoneFixedPack p in ruin.FixedPacks)
                if (Db.PackTemplates.Get(p.Template).Members.Exists(m => m.Enemy == Crawler)) Assert.True(p.ExhibitYawDeg != null, p.Id + ": every crawler of the ruin is an exhibit");
        }
    }
}
