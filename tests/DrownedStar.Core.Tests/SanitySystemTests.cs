using System.Collections.Generic;
using DrownedStar.Core.Actors;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Sanity;
using DrownedStar.Core.Save;
using DrownedStar.Core.Stats;
using Xunit;
using static DrownedStar.Core.Tests.CombatTestUtil;

namespace DrownedStar.Core.Tests
{
    public class SanitySystemTests
    {
        private static (Character p, SanitySystem s, EventBus bus) Make(double resistance = 0, ulong seed = 3)
        {
            var bus = new EventBus();
            Character p = BarePlayer(10, ("max_life", 200), ("sanity_resistance_pct", resistance));
            SanitySystem s = p.AttachSanity(bus, new Pcg32(seed));
            return (p, s, bus);
        }

        [Fact]
        public void ThresholdChangesFireOncePerCrossingAndSwitchModifiers()
        {
            var (p, s, bus) = Make();
            var events = new List<OnSanityThresholdChanged>();
            using var sub = bus.Subscribe<OnSanityThresholdChanged>(e => events.Add(e));
            Assert.Equal(SanityState.Lucid, s.State);
            Assert.Equal(1.0, p.Stats.GetMoreMultiplier("damage_pct"), 9);
            s.Lose(25.5, "test"); // 74.5 → ceil 75 → still Lucid
            Assert.Empty(events);
            s.Lose(1, "test");    // 73.5 → Unsettled
            s.Lose(1, "test");
            Assert.Single(events);
            Assert.Equal(SanityState.Unsettled, events[0].Current);
            Assert.Equal(1.08, p.Stats.GetMoreMultiplier("damage_pct"), 9);
            Assert.Equal(1, s.InsightLevel);
            Assert.True(p.Conditions.IsActive(ConditionIds.SanityAtOrBelow("unsettled")));
            p.Sanity.Set(10);
            Assert.Equal(SanityState.Mad, s.State);
            Assert.Equal(1.12, p.Stats.GetMoreMultiplier("damage_taken_pct"), 9);
            Assert.Equal(3, s.InsightLevel);
            Assert.Equal(3, s.DistortionLevel);
        }

        [Fact]
        public void InvoluntaryLossIsResistedUpTo75AndCostsAreNot()
        {
            var (p, s, _) = Make(resistance: 25);
            Assert.Equal(7.5, s.Lose(10, "test"), 9);
            Assert.Equal(92.5, p.Sanity.Current, 9);
            p.Stats.AddModifier(M("sanity_cost_pct", ModifierKind.Flat, 50));
            s.PayCost(10);
            Assert.Equal(77.5, p.Sanity.Current, 9);

            var (p2, s2, _) = Make(resistance: 200);
            Assert.Equal(75, s2.Resistance, 9);
            Assert.Equal(2.5, s2.Lose(10, "test"), 9);
        }

        [Fact]
        public void HorrorSightOncePerInstanceWithRollingRateCap()
        {
            var (p, s, _) = Make();
            Assert.Equal(1, s.OnHorrorSighted("a", 1, MonsterRarity.Normal), 9);
            Assert.Equal(0, s.OnHorrorSighted("a", 1, MonsterRarity.Normal), 9); // same instance
            Assert.Equal(3, s.OnHorrorSighted("b", 1, MonsterRarity.Rare), 9);
            Assert.Equal(2, s.OnHorrorSighted("c", 6, MonsterRarity.Boss), 9);   // 16, capped: 6 − 4 used
            Assert.Equal(0, s.OnHorrorSighted("d", 2, MonsterRarity.Normal), 9);
            s.Tick(5.0);
            Assert.Equal(2, s.OnHorrorSighted("e", 2, MonsterRarity.Normal), 9);
            Assert.Equal(92, p.Sanity.Current, 9);
        }

        [Fact]
        public void HorrorRatingRangeIsZeroToSixAndDataStaysInside()
        {
            double max = TestData.Db.Constants.Sanity.Drains.HorrorSight.RatingMax;
            Assert.Equal(6, max, 9);
            foreach (EnemyDef e in TestData.Db.Enemies) Assert.InRange(e.HorrorRating, 0, max);
            var (_, s, _) = Make();
            Assert.Equal(6, s.OnHorrorSighted("elite", 6, MonsterRarity.Normal), 9);   // the top of the range lands in full
            s.Tick(5.0);
            Assert.Equal(6, s.OnHorrorSighted("over", 9, MonsterRarity.Normal), 9);    // above the range clamps to 6
            s.Tick(5.0);
            Assert.Equal(0, s.OnHorrorSighted("neg", -2, MonsterRarity.Normal), 9);   // below clamps to 0
        }

        [Fact]
        public void ForbiddenTextOncePerPickup()
        {
            var (p, s, _) = Make(resistance: 20);
            LorePickupDef lore = null;
            foreach (LorePickupDef l in TestData.Db.LorePickups) if (l.SanityCost > 0) { lore = l; break; }
            Assert.NotNull(lore);
            Assert.Equal(lore.SanityCost * 0.8, s.OnLoreRead(lore), 9);
            Assert.Equal(0, s.OnLoreRead(lore), 9);
            Assert.True(s.HasRead(lore.Id));
        }

        [Fact]
        public void RestoresHonourCapsHavensAndLamplight()
        {
            var (p, s, _) = Make();
            p.Sanity.Set(70);
            s.Environment = new SanityEnvironment { InLamplight = true };
            s.Tick(10);
            Assert.Equal(75, p.Sanity.Current, 9); // lamplight cap
            s.Environment = new SanityEnvironment { InSafeHaven = true };
            s.Tick(1);
            Assert.Equal(85, p.Sanity.Current, 9);
            s.Tick(5);
            Assert.Equal(100, p.Sanity.Current, 9);
            p.Sanity.Set(50);
            p.Stats.AddModifier(M("sanity_restore_pct", ModifierKind.Flat, 50));
            Assert.Equal(15, s.Restore(10), 9);
            Assert.Equal(0, s.OnEnemyKilled(false, true), 9); // hallucination: nothing
            Assert.Equal(3, s.OnEnemyKilled(true, false), 9);  // Unseen +2 × 1.5
        }

        [Fact]
        public void ZoneDrainsDreadDrainAndNoNaturalRegen()
        {
            var bus = new EventBus();
            var combat = NewCombat(new Pcg32(1), bus);
            Character p = BarePlayer(10, ("max_life", 200), ("sanity_resistance_pct", 50));
            p.Ailments = combat.Ailments;
            SanitySystem s = p.AttachSanity(bus, new Pcg32(3));
            s.Environment = new SanityEnvironment { InHueZone = true };
            s.Tick(2);
            Assert.Equal(99, p.Sanity.Current, 9);
            s.Environment = new SanityEnvironment { InDeepDarkness = true, InLamplight = true };
            s.Tick(2);
            Assert.Equal(99, p.Sanity.Current, 9); // in light: no darkness drain, lamplight can't restore above 75
            s.Environment = default;
            combat.Ailments.Apply(null, p, AilmentType.Dread, 0, 4);
            combat.Ailments.Apply(null, p, AilmentType.Dread, 0, 4);
            s.Tick(1);
            Assert.Equal(98, p.Sanity.Current, 9); // 2 stacks × 1/s × 0.5
        }

        [Fact]
        public void BreakdownShatteredAndNumb()
        {
            var bus = new EventBus();
            var combat = NewCombat(new Pcg32(1), bus);
            Character p = BarePlayer(10, ("max_life", 200));
            p.Ailments = combat.Ailments;
            SanitySystem s = p.AttachSanity(bus, new Pcg32(3));
            int started = 0, ended = 0, cleared = 0;
            using var a = bus.Subscribe<OnBreakdownStarted>(_ => started++);
            using var b = bus.Subscribe<OnBreakdownEnded>(_ => ended++);
            using var c = bus.Subscribe<OnHallucinationsCleared>(e => { if (e.Reason == HallucinationClearReason.Breakdown) cleared++; });
            combat.Ailments.Apply(null, p, AilmentType.Dread, 0, 4);

            s.PayCost(500); // a skill may be used past 0 → Breakdown
            Assert.True(s.InBreakdown);
            Assert.True(p.IsInputLocked);
            Assert.False(p.TryDodge());
            Assert.Equal(SanityState.Breakdown, s.State);
            Assert.Equal(0, s.InsightLevel);
            Assert.Equal(0.5, p.Stats.GetMoreMultiplier("damage_taken_pct"), 9); // D26 enemies deal 50 % less
            Assert.Equal(0, combat.Ailments.DreadStacks(p));
            Assert.Equal(1, started);
            Assert.Equal(1, cleared);
            Assert.Equal(1, s.BreakdownCount);
            Assert.Equal(1.0, s.GetDistortionWeights().Level / 3.0, 9);

            s.Tick(3.0);
            Assert.False(s.InBreakdown);
            Assert.Equal(1, ended);
            Assert.Equal(30, p.Sanity.Current, 9);
            Assert.Equal(SanityState.Fractured, s.State);
            Assert.True(s.IsShattered && s.IsNumb);
            Assert.Equal(0, s.InsightLevel);
            Assert.Equal(0.8, p.Stats.GetMoreMultiplier("damage_pct"), 9);     // bonuses suppressed, 20 % less
            Assert.Equal(1.05, p.Stats.GetMoreMultiplier("damage_taken_pct"), 9); // penalty kept
            Assert.Equal(-15, p.Stats.Get("movement_speed_pct"), 9);
            Assert.Equal(5, s.Restore(10), 9); // 50 % less restoration

            s.Lose(1000, "test");
            Assert.Equal(1, p.Sanity.Current, 9); // Numb
            Assert.False(s.InBreakdown);
            s.Tick(10.0);
            Assert.False(s.IsNumb);
            s.Tick(10.0);
            Assert.False(s.IsShattered);
            Assert.Equal(SanityState.Mad, s.State);
            Assert.Equal(1.25, p.Stats.GetMoreMultiplier("damage_pct"), 9);
            Assert.Equal(3, s.InsightLevel);
            s.Lose(5, "test");
            Assert.True(s.InBreakdown);
            Assert.Equal(2, s.BreakdownCount);
        }

        [Fact]
        public void SanityBonusEffectScalesBonusesOnly()
        {
            var (p, s, _) = Make();
            p.Sanity.Set(10);
            p.Stats.AddModifier(M("sanity_bonus_effect_pct", ModifierKind.Flat, 100));
            s.Tick(0.01);
            Assert.Equal(1.5, p.Stats.GetMoreMultiplier("damage_pct"), 9);
            Assert.Equal(1.12, p.Stats.GetMoreMultiplier("damage_taken_pct"), 9);
            Assert.Equal(6, p.Stats.Get("crit_chance_base"), 9);
        }

        [Fact]
        public void HallucinationSchedulerRollsPerThresholdAndRespectsCap()
        {
            var (p, s, bus) = Make(seed: 42);
            var requests = new List<HallucinationSpawnRequest>();
            s.Environment = new SanityEnvironment { InCombatZone = true };
            for (int i = 0; i < 1000; i++) s.Tick(0.1); // Lucid: nothing
            Assert.Equal(0, s.TakeSpawnRequests(requests));

            p.Sanity.Set(10); // Mad: every 15 s, 85 %, groups of 2–3
            for (int i = 0; i < 600; i++) s.Tick(0.1);
            s.TakeSpawnRequests(requests);
            Assert.NotEmpty(requests);
            int total = 0;
            foreach (var r in requests)
            {
                Assert.InRange(r.Count, 1, 3);
                Assert.Equal(r.Count, r.Rarities.Length);
                Assert.Equal(8, r.MinDistance);
                Assert.Equal(14, r.MaxDistance);
                total += r.Count;
            }
            Assert.Equal(6, total);                       // capped at 6 alive
            Assert.Equal(6, s.Hallucinations.AliveCount);
            s.Hallucinations.OnRemoved(2);
            for (int i = 0; i < 600; i++) s.Tick(0.1);
            Assert.True(s.TakeSpawnRequests(requests) > 0);

            // Safe haven pauses the timer; reaching Lucid clears everything.
            int clears = 0;
            using var sub = bus.Subscribe<OnHallucinationsCleared>(e => { if (e.Reason == HallucinationClearReason.ReachedLucid) clears++; });
            p.Sanity.Set(90);
            Assert.Equal(1, clears);
            Assert.Equal(0, s.Hallucinations.AliveCount);
        }

        [Fact]
        public void PackAddsOnlyAtFracturedOrBelow()
        {
            var (p, s, _) = Make(seed: 5);
            for (int i = 0; i < 50; i++) Assert.False(s.OnPackAggroed());
            p.Sanity.Set(10);
            int adds = 0;
            for (int i = 0; i < 200; i++) { if (s.OnPackAggroed()) adds++; s.Hallucinations.ClearAll(); }
            Assert.InRange(adds, 40, 80); // 30 %
        }

        [Fact]
        public void UnseenEnableFlagsAndD27FadeRule()
        {
            var (p, s, _) = Make();
            p.Sanity.Set(60);
            Assert.False(s.IsUnseenEnabled());
            p.Sanity.Set(40);
            Assert.True(s.IsUnseenEnabled());
            Assert.False(s.IsUnseenEnabled("mad"));

            UnseenFadeRule rule = s.CreateUnseenFadeRule();
            Assert.Equal(UnseenPhase.Active, rule.Tick(10, false, SanityState.Fractured));
            Assert.Equal(UnseenPhase.Active, rule.Tick(10, true, SanityState.Lucid));  // in combat: never fades (D27)
            Assert.Equal(UnseenPhase.Active, rule.Tick(4.9, false, SanityState.Lucid));
            Assert.Equal(UnseenPhase.Active, rule.Tick(1, true, SanityState.Lucid));   // re-engaged: delay resets
            Assert.Equal(UnseenPhase.Active, rule.Tick(4.9, false, SanityState.Lucid));
            Assert.Equal(UnseenPhase.Fading, rule.Tick(0.2, false, SanityState.Lucid));
            Assert.Equal(UnseenPhase.Fading, rule.Tick(0.5, true, SanityState.Fractured)); // fading completes
            Assert.Equal(UnseenPhase.Gone, rule.Tick(0.5, true, SanityState.Fractured));
        }

        [Fact]
        public void DistortionWeightsFollowAccessibilityButNeverTheMechanic()
        {
            var (p, s, _) = Make();
            p.Sanity.Set(10);
            DistortionWeights w = s.GetDistortionWeights();
            Assert.Equal(3, w.Level);
            Assert.Equal(0.45, w.Vignette, 9);
            Assert.True(w.HueFlash);
            Assert.Equal(20, w.HueFlashMinInterval);
            s.DistortionIntensity = 0.5;
            s.ReduceFlashing = true;
            w = s.GetDistortionWeights();
            Assert.Equal(0.225, w.Vignette, 9);
            Assert.Equal(0.15, w.Chromatic, 9);
            Assert.False(w.HueFlash);
            Assert.Equal(0.5, s.DistortionScalar, 9);
            s.DistortionIntensity = 0;
            Assert.Equal(1.25, p.Stats.GetMoreMultiplier("damage_pct"), 9); // mechanic unchanged
        }

        [Fact]
        public void SaveRoundTripAndRespawnAndLevelUp()
        {
            var (p, s, _) = Make();
            LorePickupDef lore = null;
            foreach (LorePickupDef l in TestData.Db.LorePickups) if (l.SanityCost > 0) { lore = l; break; }
            s.OnLoreRead(lore);
            s.PayCost(200);
            s.Tick(3);
            var save = new SaveGame();
            p.WriteTo(save);
            Assert.Equal(30, save.Character.Sanity, 9);
            Assert.Equal(1, save.Character.BreakdownCount);
            Assert.Contains(lore.Id, save.World.LoreRead);

            var (p2, s2, _) = Make();
            p2.ReadFrom(save);
            Assert.Equal(30, p2.Sanity.Current, 9);
            Assert.Equal(SanityState.Fractured, s2.State);
            Assert.Equal(1, s2.BreakdownCount);
            Assert.Equal(0, s2.OnLoreRead(lore));

            s2.OnLevelUp();
            Assert.Equal(40, p2.Sanity.Current, 9);
            s.OnRespawn();
            Assert.Equal(75, p.Sanity.Current, 9);
            Assert.False(s.IsShattered || s.IsNumb);
        }
    }
}
