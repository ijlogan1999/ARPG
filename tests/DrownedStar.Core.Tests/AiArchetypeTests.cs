using System;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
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
        public void FlankerGutterStaysInTheFightWhenHurt()
        {
            var k = new AiTestKit();
            k.World.Water.Add(new SimpleAiWorld.Circle(P(12, 0), 2));
            AiAgent a = k.Spawn("enemy_gill_gutter", 0, 9, new AiSpawnOptions { Aggro = true });
            k.Until(() => a.BehaviourState == "circle_flank" || a.State == AiState.WindUp, 3, "circle or leap");
            AiTestKit.SetLifePct(a, 20);
            k.Run(8);
            Assert.True(a.DistToPlayer < 4, "still on the player, at " + a.DistToPlayer);
            Assert.True(a.LifeFraction < 0.3, "it does not go off to heal");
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
        [InlineData("enemy_brine_spitter", 12)]
        [InlineData("enemy_congregation_gunman", 12)]
        [InlineData("enemy_hearer", 12)]
        [InlineData("enemy_named_nell_greeley", 12)]
        [InlineData("enemy_brine_spitter", 6)]
        [InlineData("enemy_congregation_gunman", 6)]
        [InlineData("enemy_hearer", 6)]
        public void RangedEnemiesShootFromWhereTheyStandAndFightHandToHandUpClose(string id, float distance)
        {
            var k = new AiTestKit();
            AiAgent a = k.Spawn(id, 0, distance, new AiSpawnOptions { Aggro = true });
            Position3 stand = a.Position;
            double within = a.Profile.Ai.MeleeWithinM.Value;
            int shots = Attacks(k, a, 15, atk => Assert.True(atk.Range > within, id + " used " + atk.Id + " at range"));
            Assert.True(shots >= 3, "shots in 15 s: " + shots);
            Assert.True(AiMath.Dist(stand, a.Position) < 0.05, id + " left its place");

            k.Until(() => !a.IsAttacking, 6, "shot done");
            k.World.PlayerPosition = AiMath.Offset(a.Position, new Position3(1, 0, 0), 3.5);
            int blows = Attacks(k, a, 10, atk => Assert.True(atk.Range <= within, id + " used " + atk.Id + " up close"));
            Assert.True(blows >= 3, "blows in 10 s: " + blows);
            Assert.True(a.DistToPlayer <= 2.3, id + " goes at the player, now at " + a.DistToPlayer);

            k.World.PlayerPosition = AiMath.Offset(a.Position, new Position3(1, 0, 0), 11);
            k.Until(() => a.CurrentAttack != null && a.CurrentAttack.Range > within, 6, "shoots again when the player leaves");
        }

        [Fact]
        public void ARangedEnemyThatCannotReachThePlayerShootsAgain()
        {
            var k = new AiTestKit();
            AiAgent a = k.Spawn("enemy_brine_spitter", 0, 4.6f, new AiSpawnOptions { Aggro = true });
            a.Rooted = true;
            int globs = Attacks(k, a, 20, null, "atk_spitter_brine_glob");
            Assert.True(globs >= 2, "globs in 20 s: " + globs);
        }

        public static IEnumerable<object[]> EveryEnemy()
        {
            foreach (EnemyDef e in TestData.Db.Enemies) yield return new object[] { e.Id };
        }

        [Theory]
        [MemberData(nameof(EveryEnemy))]
        public void NoEnemyEverRunsAway(string id)
        {
            foreach (float distance in new[] { 1.5f, 3, 5, 8, 12 })
                foreach (double lifePct in new[] { 100.0, 35, 15 })
                {
                    var k = new AiTestKit();
                    k.World.PlayerSanityState = SanityState.Mad;
                    k.World.Water.Add(new SimpleAiWorld.Circle(P(0, distance + 6), 2));
                    k.World.WallAnchors.Add(P(0, distance + 5));
                    k.World.Corners.Add(P(0, distance + 5));
                    AiAgent a = k.Spawn(id, 0, distance, new AiSpawnOptions { Aggro = true });
                    AiTestKit.SetLifePct(a, lifePct);
                    double last = a.DistToPlayer;
                    bool engaged = false;
                    for (int i = 0; i < 20 * 15 && a.Monster.IsAlive && !a.IsDespawned; i++)
                    {
                        bool attacking = a.IsAttacking;
                        k.Run(0.05);
                        // An attack may carry it past the player (a charge); walking may not.
                        if (!attacking && !a.IsAttacking && engaged)
                            Assert.True(a.DistToPlayer <= Math.Max(last, 0.6) + 0.02, id + " went from " + last + " to " + a.DistToPlayer + " m in state " + a.BehaviourState + " (start " + distance + " m, life " + lifePct + "%)");
                        if (engaged) Assert.True(a.State != AiState.Hidden, id + " hid again");
                        engaged |= a.IsAttacking || a.State == AiState.Chase;
                        last = a.DistToPlayer;
                    }
                }
        }

        private static int Attacks(AiTestKit k, AiAgent a, double seconds, Action<AiAttack> each, string only = null)
        {
            int n = 0;
            AiAttack was = a.CurrentAttack;
            for (double t = 0; t < seconds; t += 0.05)
            {
                k.Run(0.05);
                AiAttack now = a.CurrentAttack;
                if (now != null && was == null) { each?.Invoke(now); if (only == null || now.Id == only) n++; }
                was = now;
            }
            return n;
        }

        [Fact]
        public void SwarmRatsHideInTheCrackEmergeAndKeepComing()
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
            AiAgent survivor = pack.Members[pack.Members.Count - 1];
            k.Until(() => survivor.State != AiState.Hidden, 10, "the last rat comes out");
            k.Run(8);
            Assert.True(survivor.DistToPlayer < 1.5, "survivors stay on the player, at " + survivor.DistToPlayer);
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
            for (int i = 0; i < 150; i++) { k.Run(0.1); Assert.True(a.State != AiState.Hidden && a.Intent.Visible, "back in the wall"); }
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
            k.Until(() => a.CurrentAttack?.Id == "atk_gunman_pistol_whip", 4, "pistol whip up close");
        }

        [Fact]
        public void CasterHearerStaysPutAndBuffsAllies()
        {
            var k = new AiTestKit();
            AiAgent h = k.Spawn("enemy_hearer", 0, 9, new AiSpawnOptions { Aggro = true });
            for (int i = 0; i < 3; i++) k.Spawn("enemy_tidebound_dockhand", 3 + i, 8, new AiSpawnOptions { Aggro = true });
            k.Until(() => k.HasEvent(AiEventKind.Buff), 30, "hymn or ward on allies");
            Assert.False(k.HasEvent(AiEventKind.Teleported));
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
        public void AngleHunterLungesFromACornerAndStaysOut()
        {
            var k = new AiTestKit();
            k.World.PlayerSanityState = SanityState.Mad;
            k.World.Corners.Add(P(6, 6));
            k.World.Corners.Add(P(-6, 6));
            AiAgent a = k.Spawn("enemy_unseen_angle_whelp", 6, 6);
            k.Until(() => a.CurrentAttack?.Id == "atk_whelp_corner_lunge", 8, "corner lunge opener");
            for (int i = 0; i < 150 && !a.IsDespawned; i++) { k.Run(0.1); Assert.True(a.State != AiState.Hidden, "back in the corner"); }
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
