using DrownedStar.Core.Actors;
using DrownedStar.Core.Entities;
using Xunit;
using Xunit.Abstractions;

namespace DrownedStar.Core.Tests
{
    public class ActorSimulatorTests
    {
        private readonly ITestOutputHelper _out;
        public ActorSimulatorTests(ITestOutputHelper output) { _out = output; }

        [Fact]
        public void TimeToKillAndDieAtLevels1_5_10_15AgainstANormalMonster()
        {
            var sim = new CombatSimulator(TestData.Db, CombatTestUtil.Registry);
            _out.WriteLine("class gunfighter vs enemy_tidebound_dockhand (normal), reference DPS 14 × 1.17^(L−1), 1 hit/s");
            foreach (int level in new[] { 1, 5, 10, 15 })
            {
                DuelResult r = sim.Run(new DuelOptions { Level = level });
                _out.WriteLine("L" + level.ToString().PadLeft(2) + "  ref dps " + r.ReferencePlayerDps.ToString("0.0").PadLeft(6) + "  " + r);
                Assert.True(r.TimeToKill > 0 && r.TimeToKill < 5, "TTK at L" + level + " = " + r.TimeToKill);
                Assert.True(r.TimeToDie > r.TimeToKill && !double.IsInfinity(r.TimeToDie), "TTD at L" + level + " = " + r.TimeToDie);
                Assert.True(r.MonsterAttacks > 0 && r.AverageMonsterHit > 0);
            }
        }

        [Fact]
        public void SimulatorIsDeterministicAndRarityMakesFightsLonger()
        {
            var sim = new CombatSimulator(TestData.Db, CombatTestUtil.Registry);
            DuelResult a = sim.Run(new DuelOptions { Level = 8 });
            DuelResult b = sim.Run(new DuelOptions { Level = 8 });
            Assert.Equal(a.TimeToKill, b.TimeToKill);
            Assert.Equal(a.TimeToDie, b.TimeToDie);
            DuelResult rare = sim.Run(new DuelOptions { Level = 8, Rarity = MonsterRarity.Rare });
            _out.WriteLine("L8 normal " + a + "\nL8 rare   " + rare);
            Assert.True(rare.TimeToKill > a.TimeToKill * 3);
            Assert.True(rare.TimeToDie < a.TimeToDie);
        }
    }
}
