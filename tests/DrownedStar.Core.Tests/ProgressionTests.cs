using System.Collections.Generic;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Progression;
using DrownedStar.Core.Sanity;
using DrownedStar.Core.Stats;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class ProgressionTests
    {
        private static XpRules Rules => new XpRules(TestData.Db);

        [Fact]
        public void XpTableLookups()
        {
            XpRules r = Rules;
            Assert.Equal(15, r.SliceCap);
            Assert.Equal(100, r.SystemCap);
            Assert.Equal(50, r.XpToNext(1));
            Assert.Equal(7400, r.XpToNext(10));
            Assert.Equal(20260, r.XpToNext(15));
            Assert.Equal(0, r.TotalXpForLevel(1));
            Assert.Equal(78155, r.TotalXpForLevel(15));
            Assert.Equal(385084150, r.TotalXpForLevel(100));
            Assert.Equal(1, r.LevelForTotalXp(49, 100));
            Assert.Equal(2, r.LevelForTotalXp(50, 100));
            Assert.Equal(15, r.LevelForTotalXp(10_000_000, 15));
        }

        [Theory]
        [InlineData(10, 14, 0.908)]
        [InlineData(10, 15, 0.619)]
        [InlineData(10, 5, 0.619)]
        [InlineData(15, 8, 0.239)]
        [InlineData(10, 10, 1.0)]
        public void LevelPenaltyAnchors(int player, int monster, double expected)
        {
            Assert.Equal(expected, Rules.LevelPenalty(player, monster), 3);
        }

        [Fact]
        public void KillXpAppliesRarityPenaltyGainAndUnseen()
        {
            XpRules r = Rules;
            Assert.Equal(96, r.KillXp(10, 10, MonsterRarity.Normal));
            Assert.Equal(96 * 5, r.KillXp(10, 10, MonsterRarity.Rare));
            Assert.Equal(120, r.KillXp(10, 10, MonsterRarity.Normal, unseen: true));
            Assert.Equal(106, r.KillXp(10, 10, MonsterRarity.Normal, xpGainPct: 10)); // 105.6
            Assert.Equal(113, r.KillXp(10, 15, MonsterRarity.Normal)); // 182 × 0.6188 = 112.6
            Assert.True(r.KillXp(1, 100, MonsterRarity.Normal) >= 1);
        }

        [Fact]
        public void QuestXpAndDeathPenaltyFollowData()
        {
            XpRules r = Rules;
            Assert.Equal(1110, r.QuestXp(10, mainQuest: true)); // 15 % of 7400
            Assert.Equal(740, r.QuestXp(10, mainQuest: false));
            Assert.Equal(0, r.DeathXpLossPct(1));
            Assert.Equal(5, r.DeathXpLossPct(2));
            Assert.Equal(10, r.DeathXpLossPct(9));
        }

        [Fact]
        public void LevelUpPublishesEventsAndStopsAtCap()
        {
            var bus = new EventBus();
            var ups = new List<OnLevelUp>();
            bus.Subscribe<OnLevelUp>(ups.Add);
            var p = new CharacterProgression(Rules, bus);
            Assert.Equal(0, p.AddXp(49));
            Assert.Equal(1, p.AddXp(1));
            Assert.Equal(2, p.Level);
            Assert.Single(ups);
            Assert.Equal(1, ups[0].OldLevel);
            Assert.Equal(2, ups[0].NewLevel);
            Assert.Equal(1, ups[0].PassivePointsGained);

            Assert.Equal(3, p.AddXp(Rules.TotalXpForLevel(5) - 50)); // several levels at once
            Assert.Equal(5, p.Level);

            p.AddXp(10_000_000);
            Assert.Equal(15, p.Level);
            Assert.Equal(78155, p.TotalXp);
            Assert.Equal(1.0, p.LevelProgress);
            Assert.Equal(0, p.AddXp(1000));
            Assert.Equal(15, ups[ups.Count - 1].NewLevel);
        }

        [Fact]
        public void DeathPenaltyNeverDelevels()
        {
            var p = new CharacterProgression(Rules, cap: 100);
            p.Restore(Rules.TotalXpForLevel(10) + 100);
            Assert.Equal(10, p.Level);
            long removed = p.ApplyDeathPenalty(10); // 740 requested, only 100 available above the level floor
            Assert.Equal(100, removed);
            Assert.Equal(10, p.Level);
            Assert.Equal(Rules.TotalXpForLevel(10), p.TotalXp);
        }

        [Fact]
        public void MonsterScalingFromProgressionJson()
        {
            var m = new MonsterScaling(TestData.Db);
            Assert.Equal(76.1, m.Life(10, MonsterRarity.Normal), 6);
            Assert.Equal(76.1 * 6.0, m.Life(10, MonsterRarity.Rare), 6);
            Assert.Equal(159.8 * 120 * 1.0, m.Life(15, MonsterRarity.Boss), 6);
            Assert.Equal(16.6 * 1.4, m.Damage(10, MonsterRarity.Rare), 6);
            Assert.Equal(76.1, m.AilmentThreshold(10, MonsterRarity.Normal), 6);
            Assert.Equal(0.5, m.AilmentDurationMult(MonsterRarity.Boss));
            Assert.Throws<System.ArgumentOutOfRangeException>(() => m.Life(0, MonsterRarity.Normal));
        }

        [Fact]
        public void MonsterSheetUsesScalingAndResistances()
        {
            var db = TestData.Db;
            var reg = StatRegistry.FromDatabase(db);
            var enemy = db.Enemies.Get("enemy_tidebound_dockhand");
            StatCollection s = CharacterStatsFactory.CreateMonster(db, reg, enemy, 4, MonsterRarity.Magic);
            Assert.Equal(System.Math.Floor(31.2 * 2.5 * enemy.LifeMult), s.Get("max_life"));
            Assert.Equal(25, s.Get("cold_res_pct"));
            Assert.Equal(-25, s.Get("lightning_res_pct"));
            Assert.Equal(10, s.Get("eldritch_res_pct"));
        }

        [Theory]
        [InlineData(100, SanityState.Lucid)]
        [InlineData(75, SanityState.Lucid)]
        [InlineData(74.2, SanityState.Lucid)]
        [InlineData(74, SanityState.Unsettled)]
        [InlineData(50, SanityState.Unsettled)]
        [InlineData(49.5, SanityState.Unsettled)]
        [InlineData(49, SanityState.Fractured)]
        [InlineData(25, SanityState.Fractured)]
        [InlineData(24, SanityState.Mad)]
        [InlineData(0.3, SanityState.Mad)]
        [InlineData(0, SanityState.Breakdown)]
        public void SanityStateUsesCeilOfValue(double sanity, SanityState expected)
        {
            Assert.Equal(expected, new SanityRules(TestData.Db).StateFor(sanity));
        }

        [Fact]
        public void SanityConditionsAndInsight()
        {
            var rules = new SanityRules(TestData.Db);
            var c = new ConditionState();
            SanityRules.ApplyConditions(c, SanityState.Fractured);
            Assert.True(c.IsActive("sanity_is_fractured"));
            Assert.False(c.IsActive("sanity_is_mad"));
            Assert.True(c.IsActive("sanity_at_or_below_unsettled"));
            Assert.True(c.IsActive("sanity_at_or_below_fractured"));
            Assert.False(c.IsActive("sanity_at_or_below_mad"));
            Assert.Equal(2, rules.InsightLevel(SanityState.Fractured));
            Assert.Equal(0, rules.InsightLevel(SanityState.Breakdown));

            // sanity_bonus_effect_pct scales bonuses only, never penalties.
            var reg = StatRegistry.FromDatabase(TestData.Db);
            var s = new StatCollection(reg, c);
            s.AddModifiers(rules.CreateThresholdModifiers(sanityBonusEffectPct: 100));
            SanityRules.ApplyConditions(c, SanityState.Mad);
            Assert.Equal(1.50, s.GetMoreMultiplier("damage_pct"), 9);
            Assert.Equal(1.12, s.GetMoreMultiplier("damage_taken_pct"), 9);
            Assert.Equal(6, s.Get("crit_chance_base"));
        }

        [Fact]
        public void ResourceKeepsRatioWhenMaxChanges()
        {
            var life = new Resource(100);
            life.Add(-50);
            life.SetMax(200);
            Assert.Equal(100, life.Current);
            life.Fill();
            life.SetMax(120);
            Assert.Equal(120, life.Current);
            life.Floor = 1;
            life.Add(-1000);
            Assert.Equal(1, life.Current);
            Assert.False(life.TrySpend(5));
        }
    }
}
