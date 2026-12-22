using System;
using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Sanity;
using DrownedStar.Core.Session;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;
using Xunit;

namespace DrownedStar.Core.Tests
{
    /// <summary>Every Rite played in a small arena without Unity: real session, real pipeline, dummies with a lot of life.</summary>
    public class RiteExecutorTests
    {
        private const double Dt = 1 / 60.0;

        private sealed class Arena
        {
            public readonly SimpleAiWorld World = new SimpleAiWorld();
            public readonly GameSession Session;
            public readonly List<RiteObject> Seen = new List<RiteObject>();
            public readonly List<MonsterHitInfo> Hits = new List<MonsterHitInfo>();
            public readonly List<AiAgent> Dummies = new List<AiAgent>();
            public double Now;

            public Arena(string riteId, SanityState sanity = SanityState.Lucid, string classId = null)
            {
                RiteDef rite = riteId == null ? null : TestData.Db.Rites.Get(riteId);
                Session = new GameSession(TestData.Db, classId ?? rite.ClassId, 20, 11, World);
                if (rite != null)
                {
                    Session.Skills.Panel.RemoveRite(0);
                    Assert.Equal(RitePanelResult.Ok, Session.Skills.Panel.SetRite(0, riteId));
                    if (rite.Use.RequiresWeapon != null) Session.Skills.MainHand = SkillTestKit.WeaponFor(rite);
                }
                Session.Player.Sanity.Set(SkillTestKit.SanityFor(sanity));
                Session.Player.SanitySystem.Tick(0.001);
                Session.PlayerForward = new Position3(0, 0, 1);
                Session.Rites.Spawned += Seen.Add;
                Session.MonsterHit += Hits.Add;
            }

            public AiAgent Dummy(double x, double z, double life = 1e6, MonsterRarity rarity = MonsterRarity.Normal, bool rooted = true)
            {
                AiAgent a = Session.Director.Spawn("enemy_tidebound_dockhand", 10, rarity, new Position3((float)x, 0, (float)z));
                a.Monster.Stats.AddModifier(new StatModifier("max_life", ModifierKind.Flat, life, "test"));
                a.Monster.Life.SetMax(a.Monster.Stats.Get("max_life"));
                a.Monster.Life.Fill();
                a.Rooted = rooted;
                Dummies.Add(a);
                return a;
            }

            public SkillActivation Use(double x, double z)
            {
                SkillActivation a = Session.Skills.TryActivate(0, new Position3((float)x, 0, (float)z));
                Assert.Equal(SkillUseResult.Ok, a.Result);
                Session.Rites.Execute(a, new SkillTimeline(TestData.Db.Constants.Movement, Session.Player.Feel).Windup(a.UseTimeS));
                return a;
            }

            public void Run(double seconds, Action each = null)
            {
                for (double end = Now + seconds; Now < end; Now += Dt)
                {
                    foreach (SkillActivation a in Session.Skills.Tick(Dt)) Session.Rites.Execute(a);
                    if (Session.Rites.Dash != null) Session.Player.SetPosition(AiMath.Offset(Session.Player.Position, Session.Rites.Dash.Velocity, Dt));
                    Session.Rites.Tick(Dt);
                    World.PlayerPosition = Session.Player.Position;
                    Session.Director.Tick(Dt);
                    foreach (AiAgent a in Session.Director.Agents) a.Monster.SetPosition(AiMath.Offset(a.Position, a.TakePush(Dt), 1));
                    Session.EnemyAttacks.Tick();
                    Session.TickSystems(Dt);
                    each?.Invoke();
                }
            }

            public double Lost(AiAgent a) => a.Monster.Life.Max - a.Monster.Life.Current;
        }

        public static IEnumerable<object[]> AllRites() =>
            from r in TestData.Db.RitesData.Rites where r.BasicAttack == null from s in new[] { SanityState.Lucid, SanityState.Fractured, SanityState.Mad } select new object[] { r.Id, s };

        [Theory]
        [MemberData(nameof(AllRites))]
        public void Every_rite_plays_and_does_something(string riteId, SanityState sanity)
        {
            var arena = new Arena(riteId, sanity);
            foreach (var (x, z) in new[] { (0.0, 2.0), (0.8, 2.4), (-0.8, 2.4), (0.0, 4.0), (0.5, 5.0) }) arena.Dummy(x, z);
            Position3 start = arena.Session.Player.Position;
            SkillActivation use = arena.Use(0, 2);
            bool buffed = use.SelfStatuses.Count > 0 && arena.Session.Statuses.IsActive(arena.Session.Player.Stats, use.SelfStatuses[0].StatusId);
            bool cursed = false;
            arena.Run(3, () => cursed |= arena.Dummies.Any(d => arena.Session.Statuses.On(d.Monster.Stats).Count > 0));
            arena.Session.Skills.StopChannel();
            arena.Run(12);

            RiteDef rite = TestData.Db.Rites.Get(riteId);
            bool harms = arena.Dummies.Any(d => arena.Lost(d) > 0);
            bool dealsDamage = use.Spawns.Any(s => s.Trigger != SpawnTrigger.OnBuffBroken && s.Hit != null && (s.Hit.DamageMax.Total > 0 || s.Hit.DotPerSecond.Total > 0 || s.Hit.Kind == PayloadKind.Attack))
                || rite.Behaviours.Any(b => b.Type == "channel" || b.Type == "summon");
            Assert.True(!dealsDamage || harms, riteId + " deals no damage");
            Assert.True(harms || buffed || cursed, riteId + " does nothing");
            if (rite.Behaviours.Any(b => b.Type == "dash")) Assert.True(AiMath.Dist(start, arena.Session.Player.Position) > 1, riteId + " does not move the player");
            Assert.Empty(arena.Session.Rites.Projectiles);
            Assert.Empty(arena.Session.Rites.Areas);
        }

        [Fact]
        public void Projectiles_stop_at_walls()
        {
            var arena = new Arena("rite_torn_page");
            AiAgent d = arena.Dummy(0, 6);
            arena.World.Walls.Add(new SimpleAiWorld.Segment(new Position3(-5, 0, 3), new Position3(5, 0, 3)));
            arena.Use(0, 6);
            arena.Run(2);
            Assert.Equal(0, arena.Lost(d));
        }

        [Fact]
        public void Returning_relic_hits_twice()
        {
            var arena = new Arena("rite_relic_hurl");
            AiAgent d = arena.Dummy(0, 3);
            arena.Use(0, 6);
            arena.Run(4);
            Assert.Equal(2, arena.Hits.Count(h => h.Target == d));
        }

        [Fact]
        public void Blink_stops_in_front_of_a_wall()
        {
            var arena = new Arena("rite_impossible_angle");
            arena.World.Walls.Add(new SimpleAiWorld.Segment(new Position3(-5, 0, 3), new Position3(5, 0, 3)));
            arena.Use(0, 6);
            Assert.InRange(arena.Session.Player.Position.Z, 1.5, 3 - 0.3);
        }

        [Fact]
        public void Servitors_fight_and_are_replaced_by_a_recast()
        {
            var arena = new Arena("rite_inkborn_servitors");
            AiAgent d = arena.Dummy(0, 4);
            arena.Use(0, 2);
            int count = arena.Session.Rites.Allies.Count;
            Assert.True(count > 0);
            foreach (RiteAlly a in arena.Session.Rites.Allies) a.SetPosition(new Position3(0, 0, 3));
            arena.Run(3);
            Assert.True(arena.Hits.Count(h => h.Target == d) >= count);
            arena.Session.Player.Will.Fill();
            arena.Run(60);
            arena.Session.Player.Will.Fill();
            arena.Use(0, 2);
            arena.Run(0.1);
            Assert.Equal(count, arena.Session.Rites.Allies.Count);
        }

        [Fact]
        public void Totem_draws_enemies_and_can_be_destroyed()
        {
            var arena = new Arena("rite_driftwood_saint");
            AiAgent d = arena.Dummy(0, 5, rooted: false);
            arena.Use(0, 3);
            arena.Run(1);
            RiteAlly totem = Assert.Single(arena.Session.Rites.Allies);
            Assert.True(d.IsTaunted);
            Assert.Same(totem, d.Decoy);
            arena.Run(6);
            Assert.True(totem.Life.Current < totem.Life.Max || totem.Done, "the taunted enemy hits the totem");
        }

        [Fact]
        public void Threshold_ward_breaks_into_a_nova_only_when_damage_eats_it()
        {
            foreach (bool broken in new[] { true, false })
            {
                var arena = new Arena("rite_threshold_ward");
                AiAgent d = arena.Dummy(0, 1.5);
                arena.Use(0, 2);
                Assert.True(arena.Session.Player.Ward.Current > 0);
                if (broken) arena.Session.Player.Ward.Set(0);
                arena.Run(broken ? 1 : 60);
                Assert.Equal(broken, arena.Hits.Any(h => h.Target == d));
            }
        }

        [Fact]
        public void Trap_waits_for_an_enemy()
        {
            var arena = new Arena("rite_tripwire_charge");
            AiAgent d = arena.Dummy(0, 12);
            arena.Use(0, 4);
            arena.Run(2);
            Assert.Single(arena.Session.Rites.Traps);
            d.Monster.SetPosition(new Position3(0, 0, 4));
            arena.Run(0.2);
            Assert.Empty(arena.Session.Rites.Traps);
            Assert.True(arena.Lost(d) > 0);
        }

        [Fact]
        public void Mad_traps_set_each_other_off()
        {
            var arena = new Arena("rite_tripwire_charge", SanityState.Mad);
            AiAgent d = arena.Dummy(0, 20);
            for (int i = 0; i < 2; i++)
            {
                arena.Session.Player.Will.Fill();
                arena.Use(i * 3, 4);
                arena.Run(1.5);
            }
            Assert.Equal(2, arena.Session.Rites.Traps.Count);
            d.Monster.SetPosition(new Position3(0, 0, 4));
            arena.Run(1);
            Assert.Empty(arena.Session.Rites.Traps);
        }

        [Fact]
        public void Unwritten_name_spreads_from_the_dead_at_fractured()
        {
            var arena = new Arena("rite_unwritten_name", SanityState.Fractured);
            AiAgent first = arena.Dummy(0, 3);
            SkillActivation use = arena.Use(0, 3);
            arena.Run(1);
            string status = arena.Session.Statuses.On(first.Monster.Stats).Single().StatusId;
            AiAgent second = arena.Dummy(0, 5.5);
            arena.Session.HitMonster(Lethal(use), 0, first);
            Assert.False(first.Monster.IsAlive);
            Assert.True(arena.Session.Statuses.IsActive(second.Monster.Stats, status));
        }

        [Fact]
        public void Testify_slams_after_its_cast_and_stuns()
        {
            var arena = new Arena(null, classId: "zealot");
            AiAgent d = arena.Dummy(0, 2);
            Assert.False(arena.Session.UseClassAction().Success);
            arena.Session.Skills.Fervour.Add(100);
            Assert.True(arena.Session.UseClassAction().Success);
            Assert.Equal(0, arena.Lost(d));
            arena.Run(1.5);
            Assert.True(arena.Lost(d) > 0);
            Assert.True(d.Monster.StaggerCount > 0);
        }

        [Fact]
        public void Fervour_shields_sanity_and_grows_from_melee_hits()
        {
            var arena = new Arena("rite_knuckle_sermon");
            arena.Dummy(0, 1.2);
            arena.Use(0, 2);
            arena.Run(0.5);
            double fervour = arena.Session.Skills.Fervour.Value;
            Assert.True(fervour > 0);
            arena.Session.Skills.Fervour.Add(50);
            double before = arena.Session.Player.Sanity.Current;
            arena.Session.Player.SanitySystem.Lose(5, "test");
            Assert.Equal(before, arena.Session.Player.Sanity.Current, 6);
        }

        [Fact]
        public void Breakdown_throws_enemies_back()
        {
            var arena = new Arena(null, classId: "occult_scholar");
            AiAgent d = arena.Dummy(0, 2);
            arena.Session.Player.SanitySystem.Lose(500, "test");
            arena.Run(0.5);
            Assert.True(arena.Session.Player.InBreakdown);
            Assert.InRange(d.Position.Z, 4.8, 5.2);
        }

        [Fact]
        public void Ground_damage_scales_with_damage_over_time()
        {
            double[] lost = new double[2];
            for (int i = 0; i < 2; i++)
            {
                var arena = new Arena("rite_colour_blight");
                if (i == 1) arena.Session.Player.Stats.AddModifier(new StatModifier("damage_over_time_pct", ModifierKind.Flat, 100, "test"));
                AiAgent d = arena.Dummy(0, 3);
                arena.Use(0, 3);
                arena.Run(3);
                lost[i] = arena.Lost(d);
            }
            Assert.True(lost[0] > 0);
            Assert.True(lost[1] > lost[0] * 1.3, lost[0] + " → " + lost[1]);
        }

        private static HitTemplate Lethal(SkillActivation use) => new HitTemplate
        {
            RiteId = use.RiteId, Kind = PayloadKind.Base, Tags = SkillTags.Spell,
            DamageMin = Combat.DamageByType.Of(DamageType.Eldritch, 1e9), DamageMax = Combat.DamageByType.Of(DamageType.Eldritch, 1e9),
        };
    }
}
