using System;
using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Session;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;
using Xunit;
using Xunit.Abstractions;

namespace DrownedStar.Core.Tests
{
    /// <summary>The basic attack of each class held down on one dummy: how fast it is, and how much damage it does over time.</summary>
    public class ClassRhythmTests
    {
        private const double Dt = 1 / 60.0;
        private readonly ITestOutputHelper _out;

        public ClassRhythmTests(ITestOutputHelper output) { _out = output; }

        /// <summary>Damage per second and uses per second with starting gear, averaged over several fights. Reloads count.</summary>
        internal static (double Dps, double UsesPerSecond) Measure(string classId, int level, double seconds = 120, int fights = 12)
        {
            double damage = 0;
            int uses = 0;
            for (int f = 0; f < fights; f++)
            {
                var world = new SimpleAiWorld();
                using var session = new GameSession(TestData.Db, classId, level, (ulong)(100 + f), world);
                session.PlayerForward = new Position3(0, 0, 1);
                AiAgent dummy = session.Director.Spawn("enemy_tidebound_dockhand", level, MonsterRarity.Normal, new Position3(0, 0, 1.6f));
                dummy.Monster.Stats.AddModifier(new StatModifier("max_life", ModifierKind.Flat, 1e7, "test"));
                dummy.Monster.Life.SetMax(dummy.Monster.Stats.Get("max_life"));
                dummy.Monster.Life.Fill();
                double wait = 0;
                for (double t = 0; t < seconds; t += Dt)
                {
                    wait -= Dt;
                    if (wait <= 0)
                    {
                        SkillActivation a = session.Skills.TryActivate(0, dummy.Position);
                        if (a.Result == SkillUseResult.Ok) { session.Rites.Execute(a); wait += a.UseTimeS; uses++; }
                        else wait = 0;
                    }
                    foreach (SkillActivation a in session.Skills.Tick(Dt)) session.Rites.Execute(a);
                    session.Rites.Tick(Dt);
                    session.TickSystems(Dt);
                }
                damage += dummy.Monster.Life.Max - dummy.Monster.Life.Current;
            }
            return (damage / (seconds * fights), uses / (seconds * fights));
        }

        /// <summary>
        /// Rhythm changed after Ian's playtest (D196), power did not: every basic attack stays within 5 % of the damage per
        /// second it had before (the numbers here were measured with this same test). The Zealot's were raised with Fervour in D265.
        /// </summary>
        [Theory]
        [InlineData("occult_scholar", 2, 16.39)]
        [InlineData("occult_scholar", 14, 86.48)]
        [InlineData("gunfighter", 2, 13.43)]
        [InlineData("gunfighter", 14, 37.38)]
        [InlineData("zealot", 2, 27.68)]
        [InlineData("zealot", 14, 69.11)]
        public void Basic_attack_damage_per_second_is_unchanged(string classId, int level, double before)
        {
            (double dps, double rate) = Measure(classId, level);
            _out.WriteLine(FormattableString.Invariant($"RHYTHM {classId} {level}: {dps:0.00} dps (was {before:0.00}), {rate:0.000} uses/s"));
            Assert.InRange(dps / before, 0.95, 1.05);
        }

        [Fact]
        public void Each_class_has_its_own_rhythm()
        {
            (double Windup, double Free, double Speed) Of(string classId)
            {
                using var s = new GameSession(TestData.Db, classId, 1, 1, new SimpleAiWorld());
                var t = new SkillTimeline(TestData.Db.Constants.Movement, s.Player.Feel);
                double use = s.Skills.Resolve(0).BaseUseTimeS;
                Assert.Equal(use, t.Windup(use) + t.Recovery(use), 9);
                Assert.True(t.MoveWindow(use) >= 0.12 && t.MoveWindow(use) <= t.Recovery(use));
                return (t.Windup(use), t.MoveWindow(use) / use, s.Player.MoveSpeed);
            }
            var scholar = Of("occult_scholar"); var gun = Of("gunfighter"); var zealot = Of("zealot");
            Assert.True(scholar.Windup > zealot.Windup && zealot.Windup > gun.Windup, "the Scholar winds up longest, the Gunfighter shortest");
            Assert.True(gun.Free > scholar.Free && scholar.Free > zealot.Free, "the Gunfighter moves most between shots, the Zealot least");
            Assert.True(gun.Speed > scholar.Speed && scholar.Speed > zealot.Speed);
        }

        [Fact]
        public void A_lunge_stops_at_arms_length()
        {
            using var s = new GameSession(TestData.Db, "zealot", 1, 1, new SimpleAiWorld()) { PlayerForward = new Position3(0, 0, 1) };
            Assert.Equal(0.35, s.Rites.LungeDistance(s.Skills.Resolve(0)), 9);
            s.Director.Spawn("enemy_tidebound_dockhand", 1, MonsterRarity.Normal, new Position3(0, 0, 1.3f));
            Assert.Equal(0.2, s.Rites.LungeDistance(s.Skills.Resolve(0)), 5);
            s.Director.Spawn("enemy_tidebound_dockhand", 1, MonsterRarity.Normal, new Position3(0, 0, 0.8f));
            Assert.Equal(0, s.Rites.LungeDistance(s.Skills.Resolve(0)), 9);
        }
    }
}
