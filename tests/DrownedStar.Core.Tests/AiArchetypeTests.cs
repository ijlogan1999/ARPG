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
        public void FlankerGutterCirclesThenSkulksToWaterRegensAndReturns()
        {
            var k = new AiTestKit();
            k.World.Water.Add(new SimpleAiWorld.Circle(P(12, 0), 2));
            AiAgent a = k.Spawn("enemy_gill_gutter", 0, 9, new AiSpawnOptions { Aggro = true });
            k.Until(() => a.BehaviourState == "circle_flank" || a.State == AiState.WindUp, 3, "circle or leap");
            AiTestKit.SetLifePct(a, 20);
            k.Until(() => a.State == AiState.Flee, 6, "flee below 25%");
            k.Until(() => a.BehaviourState == "regen_in_water", 15, "reach water");
            k.Until(() => a.LifeFraction >= 0.6, 30, "regen to 60%");
            k.Until(() => a.State != AiState.Flee, 2, "return to the fight");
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

        [Fact]
        public void KiterSpitterBackpedalsWhenThePlayerClosesIn()
        {
            var k = new AiTestKit();
            AiAgent a = k.Spawn("enemy_brine_spitter", 0, 3, new AiSpawnOptions { Aggro = true });
            double start = a.DistToPlayer;
            k.Until(() => a.State == AiState.Kite || a.State == AiState.Reposition || a.State == AiState.WindUp, 3, "kite or attack");
            k.Run(1.5);
            Assert.True(a.DistToPlayer > start || a.IsAttacking, "spitter should back away from 3 m");
        }

        [Fact]
        public void SwarmRatsHideInTheCrackEmergeAndScatterAtHalfDead()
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
            k.Until(() => pack.Scattered, 2, "scatter at 50% dead");
            k.Step();
            AiAgent survivor = pack.Members[pack.Members.Count - 1];
            if (survivor.State != AiState.Hidden) Assert.Equal("scatter", survivor.BehaviourState);
        }

        [Fact]
        public void AmbusherCrawlerBurstsFromTheWallRetreatsAndReemerges()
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
            k.Until(() => a.BehaviourState == "retreat_into_wall", 15, "retreat after retreat_after_s");
            k.Until(() => a.State == AiState.Hidden, 4, "hidden");
            k.Until(() => a.State != AiState.Hidden, 6, "re-emerge");
            Assert.True(k.HasEvent(AiEventKind.Teleported), "re-emerged at another anchor");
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
            k.Until(() => a.CurrentAttack?.Id == "atk_gunman_pistol_whip" || a.State == AiState.Flee, 10, "pistol whip up close");
        }

        [Fact]
        public void CasterHearerBlinksAwayAndBuffsAllies()
        {
            var k = new AiTestKit();
            AiAgent h = k.Spawn("enemy_hearer", 0, 2.5f, new AiSpawnOptions { Aggro = true });
            for (int i = 0; i < 3; i++) k.Spawn("enemy_tidebound_dockhand", 3 + i, 8, new AiSpawnOptions { Aggro = true });
            k.Until(() => h.BehaviourState == "blink_away", 3, "blink when the player is within 3 m");
            Assert.True(k.HasEvent(AiEventKind.Teleported));
            Assert.True(h.DistToPlayer > 4);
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
