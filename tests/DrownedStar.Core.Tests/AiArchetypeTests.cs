using System;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Entities;
using Xunit;

namespace DrownedStar.Core.Tests
{
    /// <summary>Each archetype walks its ENEMIES.md state flow in a scripted <see cref="SimpleAiWorld"/>.</summary>
    public class AiArchetypeTests
    {
        private static Position3 P(float x, float z) => new Position3(x, 0, z);

        [Fact]
        public void BruteDockhandRisesAlertsChasesAndAttacksWithTelegraphThenLeashesHome()
        {
            var k = new AiTestKit();
            AiAgent a = k.Spawn("enemy_tidebound_dockhand", 0, 12);
            k.Run(1);
            Assert.Equal(AiState.Dormant, a.State);
            Assert.Equal("dormant", a.BehaviourState);
            k.World.PlayerPosition = P(0, 7.5f);
            k.Until(() => a.BehaviourState == "rise", 1, "rise");
            k.Until(() => a.State == AiState.Alert, 2, "alert after wake_s");
            k.Until(() => a.State == AiState.Chase || a.State == AiState.WindUp, 1, "chase");
            k.Until(() => a.State == AiState.WindUp, 5, "wind-up");
            Assert.NotEmpty(k.Director.Telegraphs);
            k.Until(() => a.State == AiState.Active || a.State == AiState.Recovery, 2, "active");
            k.Until(() => a.State == AiState.Recovery, 2, "recovery");
            k.Until(() => a.State == AiState.Chase, 3, "back to chase");
            k.Audit.AssertClean();

            // Leash: the player runs far away; it returns home, resets and idles.
            AiTestKit.Damage(a, 20);
            k.World.PlayerPosition = P(0, 200);
            k.Until(() => a.State == AiState.Leash, 60, "leash");
            k.Until(() => a.State == AiState.Idle, 60, "home");
            Assert.True(a.Monster.Life.IsFull);
            Assert.False(a.Engaged);
        }

        [Fact]
        public void FlankerGutterCirclesAndFightsOnWhenNearlyDead()
        {
            var k = new AiTestKit();
            k.World.Water.Add(new SimpleAiWorld.Circle(P(12, 0), 2));
            AiAgent a = k.Spawn("enemy_gill_gutter", 0, 9, new AiSpawnOptions { Aggro = true });
            k.Until(() => a.BehaviourState == "circle_flank" || a.State == AiState.WindUp, 3, "circle or leap");
            AiTestKit.SetLifePct(a, 20);
            k.Until(() => !a.IsAttacking, 5, "attack done");
            k.Until(() => a.IsAttacking, 8, "attack at 20% life");
            Assert.True(a.LifeFraction < 0.25, "it healed itself");
        }

        [Theory]
        [InlineData(2.4)]
        [InlineData(5)]
        [InlineData(9)]
        public void FlankerGutterAttacksAPlayerWhoAlwaysFacesIt(float distance)
        {
            var k = new AiTestKit();
            AiAgent a = k.Spawn("enemy_gill_gutter", 0, distance, new AiSpawnOptions { Aggro = true });
            int attacks = 0;
            bool was = false;
            for (int i = 0; i < 200; i++)
            {
                k.World.PlayerForward = AiMath.Dir(k.World.PlayerPosition, a.Position);
                k.Run(0.1);
                if (a.IsAttacking && !was) attacks++;
                was = a.IsAttacking;
            }
            Assert.True(attacks >= 3, "attacks in 20 s: " + attacks + ", state " + a.BehaviourState + " at " + a.DistToPlayer);
        }

        [Theory]
        [InlineData("enemy_brine_spitter")]
        [InlineData("enemy_congregation_gunman")]
        [InlineData("enemy_hearer")]
        [InlineData("enemy_named_nell_greeley")]
        public void RangedEnemiesShootFromWhereTheyStandAndFightHandToHandUpClose(string id)
        {
            var k = new AiTestKit();
            AiAgent a = k.Spawn(id, 0, 11, new AiSpawnOptions { Aggro = true });
            k.Until(() => a.CurrentAttack != null && a.CurrentAttack.IsProjectile, 8, "shot from a distance");
            Assert.True(a.DistToPlayer > 8, "came closer than it needs to");
            k.Until(() => !a.IsAttacking, 8, "shot done");
            k.World.PlayerPosition = AiMath.Offset(a.Position, new Position3(1, 0, 0), 4);
            k.Run(0.2);
            double t = 0;
            for (; t < 10 && !(a.CurrentAttack != null && a.CurrentAttack.Def.Tags.Contains("melee")); t += 0.05)
            {
                Assert.False(a.CurrentAttack != null && a.CurrentAttack.IsProjectile, "shoots at somebody beside it");
                k.Run(0.05);
            }
            Assert.True(t < 10, "no melee attack up close, state " + a.BehaviourState);
            k.Until(() => !a.IsAttacking, 5, "blow done");
            k.World.PlayerPosition = AiMath.Offset(a.Position, new Position3(1, 0, 0), 11);
            k.Until(() => a.CurrentAttack != null && a.CurrentAttack.IsProjectile, 10, "shoots again when the player has gone");
        }

        /// <summary>Everything that fights, except the Unseen: they are visions that step through corners.</summary>
        public static IEnumerable<object[]> Fighters()
        {
            foreach (var e in TestData.Db.Enemies)
                if (!e.Id.StartsWith("enemy_unseen_"))
                    foreach (int life in new[] { 100, 15 }) yield return new object[] { e.Id, life };
        }

        // Ian: "No enemies run away." Water, cover, wall anchors and allies are all there to tempt it.
        [Theory]
        [MemberData(nameof(Fighters))]
        public void NobodyEverMovesAwayFromThePlayer(string id, int lifePct)
        {
            foreach (float start in new[] { 2f, 4.5f, 6f, 8f, 12f })
            {
                var k = new AiTestKit();
                k.World.Water.Add(new SimpleAiWorld.Circle(P(0, start + 10), 3));
                k.World.WallAnchors.Add(P(4, start + 8));
                k.World.CoverPoints.Add(P(3, start + 5));
                AiAgent a = k.Spawn(id, 0, start, new AiSpawnOptions { Aggro = true });
                AiTestKit.SetLifePct(a, lifePct);
                double near = a.DistToPlayer;
                for (int i = 0; i < 240 && a.Monster.IsAlive && !a.IsDespawned; i++)
                {
                    k.World.PlayerForward = AiMath.Dir(k.World.PlayerPosition, a.Position);
                    k.Run(0.1);
                    Assert.True(a.IsAttacking || a.DistToPlayer <= near + 0.35, id + " went from " + near.ToString("0.0") + " to " + a.DistToPlayer.ToString("0.0") + " m, state " + a.BehaviourState + ", start " + start);
                    near = a.IsAttacking ? Math.Max(near, a.DistToPlayer) : Math.Min(near, a.DistToPlayer);
                }
            }
        }

        [Fact]
        public void SwarmRatsHideInTheCrackEmergeAndFightToTheLast()
        {
            var k = new AiTestKit();
            PackPlan plan = k.Director.Packs.Plan("pk_rat_crack", "z01_rail_cut", 5, 0, 0, new Rng.Pcg32(1, 1));
            AiPack pack = k.Director.SpawnPack(plan, P(0, 30));
            k.Run(1);
            foreach (AiAgent r in pack.Members) Assert.Equal(AiState.Hidden, r.State);
            k.World.PlayerPosition = P(0, 20);
            k.Until(() => CountState(pack, AiState.Hidden) < pack.Members.Count, 4, "rats emerge");
            k.Run(3);
            int alive = pack.Members.Count;
            for (int i = 0; i < alive / 2 + 1; i++) pack.Members[i].Monster.Die(default);
            AiAgent survivor = null;
            foreach (AiAgent r in pack.Members) if (r.Monster.IsAlive && r.State != AiState.Hidden) survivor = r;
            Assert.NotNull(survivor);
            k.World.PlayerPosition = AiMath.Offset(survivor.Position, new Position3(0, 0, 1), 3);
            k.Until(() => survivor.IsAttacking, 5, "nip after half the stream is dead");
        }

        [Fact]
        public void AmbusherCrawlerBurstsFromTheWallAndStaysOut()
        {
            var k = new AiTestKit();
            k.World.WallAnchors.Add(P(4, 0));
            k.World.WallAnchors.Add(P(-4, 2));
            AiAgent a = k.Spawn("enemy_lath_crawler", 4, 0);
            k.World.PlayerPosition = P(0, 20);
            k.Run(1);
            Assert.Equal(AiState.Hidden, a.State);
            Assert.False(a.Intent.Visible);
            k.World.PlayerPosition = P(0, 0);
            k.Until(() => a.CurrentAttack?.Id == "atk_crawler_wall_burst", 3, "wall burst opener");
            AiTestKit.SetLifePct(a, 20);
            for (int i = 0; i < 200; i++) { k.Run(0.1); Assert.NotEqual(AiState.Hidden, a.State); Assert.True(a.Intent.Visible); }
        }

        [Fact]
        public void GunnerGuardsSuppressesAtRangeAndWhipsUpClose()
        {
            var k = new AiTestKit();
            AiAgent a = k.Spawn("enemy_congregation_gunman", 0, 10);
            k.World.PlayerPosition = P(0, 60);
            k.Run(0.5);
            Assert.Equal("guard", a.BehaviourState);
            k.World.PlayerPosition = P(0, 0);
            k.Until(() => a.State == AiState.Alert, 2, "alert");
            k.Until(() => a.CurrentAttack != null && a.CurrentAttack.Id != "atk_gunman_pistol_whip", 6, "ranged attack");
            k.Until(() => !a.IsAttacking, 6, "attack done");
            k.World.PlayerPosition = AiMath.Offset(a.Position, new Position3(1, 0, 0), 1.5);
            k.Until(() => a.CurrentAttack?.Id == "atk_gunman_pistol_whip", 10, "pistol whip up close");
        }

        [Fact]
        public void CasterHearerBuffsAlliesFromADistance()
        {
            var k = new AiTestKit();
            AiAgent h = k.Spawn("enemy_hearer", 0, 11, new AiSpawnOptions { Aggro = true });
            for (int i = 0; i < 3; i++) k.Spawn("enemy_tidebound_dockhand", 3 + i, 8, new AiSpawnOptions { Aggro = true });
            k.Until(() => k.HasEvent(AiEventKind.Buff), 30, "hymn or ward on allies");
        }

        [Fact]
        public void KneelingHearersStayPassiveAndKillingOneCostsSanity()
        {
            var k = new AiTestKit();
            PackPlan plan = k.Director.Packs.Plan("pk_hearers_kneeling", "z04_st_brine", 10, 0, 0, new Rng.Pcg32(3, 1));
            Assert.True(plan.Kneeling);
            AiPack pack = k.Director.SpawnPack(plan, P(0, 5));
            k.Run(3);
            foreach (AiAgent h in pack.Members) Assert.Equal("kneel_passive", h.BehaviourState);
            pack.Members[0].Monster.Die(default);
            k.Step();
            Assert.True(k.HasEvent(AiEventKind.SanityLoss, "killed_passive_hearer"));
        }

        [Fact]
        public void DisguisedScarecrowAwakensWithASanityHitThenFights()
        {
            var k = new AiTestKit();
            AiAgent a = k.Spawn("enemy_hue_scarecrow", 0, 15);
            k.Run(1);
            Assert.Equal("disguised", a.BehaviourState);
            k.World.PlayerPosition = P(0, 9);
            k.Until(() => a.BehaviourState == "awaken", 1, "awaken");
            Assert.True(k.HasEvent(AiEventKind.SanityLoss, "scarecrow_awakens"));
            k.Until(() => a.Engaged, 3, "engaged");
            k.Until(() => a.State == AiState.WindUp, 6, "attacks");
        }

        [Fact]
        public void ChargerHeiferStampedesIntoAWallAndIsStunned()
        {
            var k = new AiTestKit();
            // A wall just behind the player along the charge line.
            k.World.Walls.Add(new SimpleAiWorld.Segment(P(-5, -2), P(5, -2)));
            AiAgent a = k.Spawn("enemy_blighted_heifer", 0, 12, new AiSpawnOptions { Aggro = true });
            k.Until(() => a.CurrentAttack?.Id == "atk_heifer_stampede", 6, "stampede");
            k.Until(() => a.State == AiState.Stunned, 6, "stunned against the wall");
            Assert.True(a.Monster.Stats.Get("damage_taken_pct") > 0);
            k.Until(() => a.State != AiState.Stunned, 4, "recovers");
            k.Audit.AssertClean();
        }

        [Fact]
        public void HordeHuskBurstsIntoAshOnDeathWithATelegraph()
        {
            var k = new AiTestKit();
            AiAgent a = k.Spawn("enemy_grey_husk", 0, 1.2f, new AiSpawnOptions { Aggro = true });
            k.Run(0.5);
            a.Monster.Die(default);
            k.Until(() => k.Director.Attacks.Exists(r => r.Attack.Id == "atk_husk_ash_burst"), 3, "ash burst hit");
            Assert.Equal(AiState.Dead, a.State);
            k.Audit.AssertClean();
        }

        [Fact]
        public void MothSwarmEngulfsOnContactAndSplitsAtHalfLife()
        {
            var k = new AiTestKit();
            AiAgent a = k.Spawn("enemy_hue_moth_swarm", 0, 4, new AiSpawnOptions { Aggro = true });
            k.Until(() => a.BehaviourState == "engulf", 6, "engulf");
            int before = k.Director.Agents.Count;
            AiTestKit.Damage(a, 55);
            k.Run(0.5);
            Assert.True(k.Director.Agents.Count > before || a.IsDespawned, "split into smaller swarms");
            k.Audit.AssertClean();
        }

        [Fact]
        public void MothSwarmIsLuredToALight()
        {
            var k = new AiTestKit();
            k.World.Lights.Add(P(1, 3));
            AiAgent a = k.Spawn("enemy_hue_moth_swarm", 0, 9, new AiSpawnOptions { Aggro = true });
            k.Until(() => a.BehaviourState == "lure_to_light", 4, "lured");
        }

        [Fact]
        public void HeavyDiverIgnoresMinorStaggerFloodsBelowThresholdAndEnrages()
        {
            var k = new AiTestKit();
            AiAgent a = k.Spawn("enemy_drowned_diver", 0, 3, new AiSpawnOptions { Aggro = true });
            k.Until(() => a.State == AiState.WindUp, 5, "attacks");
            AiTestKit.SetLifePct(a, 25);
            k.Until(() => a.CurrentAttack?.Id == "atk_diver_helmet_flood", 10, "helmet flood below its threshold");
            Assert.True(a.AttackSpeedBonusPct > 0 || a.Monster.Stats.Get("attack_speed_pct") > 0, "enraged below 30%");
        }

        [Fact]
        public void StalkerUsherStalksStepsBehindThePlayerAndFadesOutOfCombatWhenSanityIsHigh()
        {
            var k = new AiTestKit();
            k.World.PlayerSanityState = SanityState.Mad;
            AiAgent a = k.Spawn("enemy_unseen_usher", 0, 15);
            Assert.Equal("manifest", a.BehaviourState);
            k.Until(() => a.State == AiState.Chase || a.State == AiState.WindUp, 8, "stalk");
            Assert.True(a.State == AiState.WindUp || a.Intent.Locomotion == Locomotion.Walk, "the Usher never runs");
            k.Until(() => a.CurrentAttack?.Id == "atk_usher_step", 20, "step behind the player");
            k.Until(() => k.HasEvent(AiEventKind.Teleported), 3, "teleport");

            // Out of combat with sanity above its threshold: fades.
            var k2 = new AiTestKit();
            k2.World.PlayerSanityState = SanityState.Lucid;
            k2.World.PlayerPosition = P(0, 500);
            AiAgent b = k2.Spawn("enemy_unseen_usher", 0, 0);
            k2.Until(() => b.IsDespawned, 30, "fade");
            Assert.True(k2.HasEvent(AiEventKind.Despawned, "faded"));
        }

        [Fact]
        public void AngleHunterLungesFromACornerRecedesAfterThreeAttacksAndReemerges()
        {
            var k = new AiTestKit();
            k.World.PlayerSanityState = SanityState.Mad;
            k.World.Corners.Add(P(6, 6));
            k.World.Corners.Add(P(-6, 6));
            AiAgent a = k.Spawn("enemy_unseen_angle_whelp", 6, 6);
            k.Until(() => a.CurrentAttack?.Id == "atk_whelp_corner_lunge", 8, "corner lunge opener");
            k.Until(() => a.CurrentAttack?.Id == "atk_whelp_recede", 30, "recede after 3 attacks");
            k.Until(() => a.State == AiState.Hidden, 6, "hidden in the angles");
            k.Until(() => a.State != AiState.Hidden, 6, "re-emerge");
        }

        [Fact]
        public void DrifterColourDrainsNearbyLightsToHeal()
        {
            var k = new AiTestKit();
            k.World.PlayerSanityState = SanityState.Mad;
            k.World.Lights.Add(P(1, 6));
            AiAgent a = k.Spawn("enemy_unseen_colour_that_walks", 0, 6, new AiSpawnOptions { Aggro = true });
            AiTestKit.SetLifePct(a, 50);
            k.Until(() => a.CurrentAttack?.Id == "atk_colour_drain_light", 30, "drain light");
            k.Until(() => a.LifeFraction > 0.5, 6, "heals from the drained light");
        }

        [Fact]
        public void HallucinationsDealSanityOnly()
        {
            var h = new AiCombatHarness(TestData.Db, CombatTestUtil.Registry, "gunfighter", 10, 5);
            h.PlayerDps = 0;
            AiAgent phantom = h.Director.Spawn("enemy_tidebound_dockhand", 10, MonsterRarity.Normal, P(0, 2), new AiSpawnOptions { Phantom = true, Aggro = true, PhantomLifetime = 60 });
            Assert.True(phantom.IsPhantom && phantom.Monster.IsHallucination);
            var requests = new List<AttackRequest>();
            h.OnRequest = r => requests.Add(r);
            double life = h.Player.Life.Current;
            h.Run(20);
            Assert.NotEmpty(requests);
            foreach (AttackRequest r in requests) Assert.True(r.SanityOnly);
            Assert.True(h.Stats.HitsLanded > 0);
            Assert.True(h.Stats.SanityLost > 0);
            Assert.Equal(life, h.Player.Life.Current, 6);
        }

        [Fact]
        public void RareMonstersTelegraphTenPercentFasterButNeverUnderTheFloor()
        {
            var k = new AiTestKit();
            AiAgent n = k.Spawn("enemy_tidebound_dockhand", 0, 5);
            AiAgent r = k.Spawn("enemy_tidebound_dockhand", 3, 5, rarity: MonsterRarity.Rare);
            AiAttack swing = n.Profile.GetAttack("atk_dockhand_gaff_swing");
            Assert.Equal(0.7, n.ScaledWindup(swing, 0), 6);
            Assert.Equal(0.63, r.ScaledWindup(swing, 0), 6);
            r.AttackSpeedBonusPct = 500;
            Assert.Equal(AiDirector.MinDecalWindup, r.ScaledWindup(swing, 0), 6);
        }

        private static int CountState(AiPack p, AiState s)
        {
            int n = 0;
            foreach (AiAgent a in p.Members) if (a.State == s) n++;
            return n;
        }
    }
}
