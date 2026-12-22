using DrownedStar.Core.Combat;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;
using Xunit;

namespace DrownedStar.Core.Tests
{
    /// <summary>Rite hits through the real pipeline (the other skill tests use a pass-through pipeline).</summary>
    public class SkillPipelineIntegrationTests
    {
        private static double AveragePhysical(HitTemplate t, IDamageSource source)
        {
            var pipeline = new DamagePipeline(TestData.Db, new Pcg32(5), null);
            var builder = new SkillHitBuilder();
            var rng = new Pcg32(9);
            double sum = 0;
            for (int i = 0; i < 400; i++) sum += builder.Build(t, source, pipeline, rng).Damage.Total;
            return sum / 400;
        }

        [Theory]
        [InlineData(0.35)]
        [InlineData(1.0)]
        [InlineData(1.8)]
        public void Weapon_effectiveness_is_applied_once(double effectiveness)
        {
            TestUser user = SkillTestKit.User("gunfighter");
            var weapon = SkillTestKit.Weapon("base_service_revolver");
            var t = new HitTemplate { Kind = PayloadKind.Attack, Tags = SkillTags.Attack, Weapon = weapon, DamageEffectiveness = effectiveness, Crit = CritPolicy.Never };
            double inc = 1 + (user.Stats.Get("damage_pct") + user.Stats.Get("physical_damage_pct") + user.Stats.Get("attack_damage_pct")) / 100.0;
            double expected = (weapon.Min.Total + weapon.Max.Total) / 2 * effectiveness * inc;
            Assert.InRange(AveragePhysical(t, user), expected * 0.93, expected * 1.07);
        }

        [Fact]
        public void Character_conversion_is_applied_once()
        {
            TestUser user = SkillTestKit.User("zealot");
            user.Stats.AddModifier(new StatModifier("physical_to_eldritch_pct", ModifierKind.Flat, 50, "test"));
            var t = new HitTemplate { Kind = PayloadKind.Base, Tags = SkillTags.Attack, DamageMin = DamageByType.Of(DamageType.Physical, 100), DamageMax = DamageByType.Of(DamageType.Physical, 100), Crit = CritPolicy.Never };
            Hit hit = new SkillHitBuilder().Build(t, user, new DamagePipeline(TestData.Db, new Pcg32(5), null), new Pcg32(9));
            Assert.Equal(1.0, hit.Damage.Physical / hit.Damage.Eldritch * (1 + user.Stats.Get("eldritch_damage_pct") / 100) / (1 + user.Stats.Get("physical_damage_pct") / 100), 6);
        }
    }
}
