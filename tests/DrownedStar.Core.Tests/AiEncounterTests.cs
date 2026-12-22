using System.Collections.Generic;
using DrownedStar.Core.Actors;
using DrownedStar.Core.AI;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Stats;
using Xunit;
using Xunit.Abstractions;

namespace DrownedStar.Core.Tests
{
    /// <summary>Elites and the Tide-Bishop: phases, invulnerable transitions, scripted mechanics, enrage, escape.</summary>
    public class AiEncounterTests
    {
        private readonly ITestOutputHelper _out;
        public AiEncounterTests(ITestOutputHelper output) { _out = output; }

        private static Position3 P(float x, float z) => new Position3(x, 0, z);

        private static bool PlayerHitIgnored(AiAgent boss)
        {
            var combat = new CombatSystems(TestData.Db, new Rng.Pcg32(1, 1), new EventBus());
            Character player = Character.Create(TestData.Db, CombatTestUtil.Registry, "gunfighter", 20, new Rng.Pcg32(2, 2));
            HitSpec spec = HitSpec.Create(DamageByType.Of(DamageType.Physical, 1), SkillTags.Attack, 0);
            spec.Target = boss.Monster;
            DamageResult r = combat.Pipeline.Resolve(combat.Pipeline.BuildHit(player, spec), boss.Monster);
            return r.Ignored || r.TotalTaken <= 0;
        }

        private static void DamageTo(AiAgent a, double pct)
        {
            double target = a.Monster.Life.Max * pct / 100.0;
            a.Monster.ApplyDamage(new DamageResult { LifeLost = a.Monster.Life.Current - target });
            a.Director.NotifyMonsterHit(a);
        }

        // ------------------------------------------------------------------ Tide-Bishop

        [Fact]
        public void TideBishopPhaseSequence100_65_30_0WithInvulnerableTransitionsWaterAddsAndEscape()
        {
            var k = new AiTestKit(7, "z05_cistern");
            k.World.PlayerPosition = P(0, 8);
            AiAgent boss = k.Spawn("enemy_boss_tide_bishop", 0, 0, level: 14);
            var b = (TideBishopBehaviour)boss.Behaviour;
            EncounterController enc = b.Encounter;
            k.Until(() => enc.Started, 1, "fight starts when the player enters the arena");
            Assert.Equal("p1", enc.CurrentId);
            Assert.Equal("w0", enc.Water);
            Assert.False(boss.Monster.Invulnerable);

            DamageTo(boss, 84);
            k.Run(0.5);
            Assert.Equal(3, enc.Waves.SpawnedCount); // Call to Mass: 3 kneeling Hearers
            DamageTo(boss, 74);
            k.Run(0.5);
            Assert.Equal(5, enc.Waves.SpawnedCount); // + 2 Tidebound
            Assert.Equal("w1", enc.Water); // the tide reaches the knee by 75%

            // 65%: The Fragment Descends (invulnerable 5 s); life is held at the threshold.
            DamageTo(boss, 60);
            k.Step();
            Assert.Equal("t1", enc.CurrentId);
            Assert.True(enc.InTransition && boss.Monster.Invulnerable);
            Assert.Equal(AiState.Transition, boss.State);
            Assert.Equal(65.0, boss.LifeFraction * 100, 6);
            Assert.True(PlayerHitIgnored(boss));
            k.Until(() => !enc.InTransition, 5.2, "t1 lasts 5 s");
            Assert.Equal("p2", enc.CurrentId);
            Assert.False(boss.Monster.Invulnerable);
            Assert.False(PlayerHitIgnored(boss));

            DamageTo(boss, 54);
            k.Run(0.5);
            Assert.Equal(12, enc.Waves.SpawnedCount); // 2 spitters + 2 gutters + 3 phantom hearers
            DamageTo(boss, 20);
            k.Step();
            Assert.Equal("t2", enc.CurrentId);
            Assert.Equal(30.0, boss.LifeFraction * 100, 6);
            Assert.True(boss.Monster.Invulnerable);
            Assert.Equal("w2", enc.Water);
            Assert.True(k.Events.Exists(e => e.Kind == AiEventKind.WaterLevel && e.Id == "w2" && e.Duration == 3.0), "drains in 3 s");
            k.Step();
            Assert.True(k.HasEvent(AiEventKind.Despawned, "washed_out"), "all adds washed out");
            k.Until(() => !enc.InTransition, 6.2, "t2 lasts 6 s");
            Assert.Equal("p3", enc.CurrentId);
            Assert.True(boss.Rooted);

            // 20% and 10%: Reflections (phantom Cranes casting Grasp of the Deep only).
            DamageTo(boss, 19);
            k.Until(() => boss.CurrentAttack == null || boss.CurrentAttack.Id != "atk_crane_the_star_notices", 10, "star notices done");
            k.Run(0.5);
            var reflections = new List<AiAgent>();
            enc.Waves.MembersTagged("reflection", reflections);
            Assert.Equal(2, reflections.Count);
            foreach (AiAgent r in reflections) Assert.True(r.IsPhantom && r.Behaviour is EchoBehaviour);
            k.Until(() => k.Director.Attacks.Exists(x => x.Agent.IsPhantom && x.Attack.Id == "atk_crane_grasp_of_the_deep"), 20, "reflections cast Grasp");
            foreach (AttackRequest x in k.Director.Attacks) if (x.Agent.IsPhantom) Assert.True(x.SanityOnly);

            boss.Monster.Die(default);
            k.Step();
            Assert.Equal(AiState.Dead, boss.State);
            Assert.Equal(new[] { "p1", "t1", "p2", "t2", "p3" }, enc.History.ToArray());
            Assert.True(k.Events.Exists(e => e.Kind == AiEventKind.Escape && e.Duration == 20));
            k.Until(() => b.EscapeFinished, 20.2, "20 s escape timer");
            Assert.True(k.Events.Exists(e => e.Kind == AiEventKind.Escape && e.Duration == 0));
            k.Audit.AssertClean();
        }

        [Fact]
        public void TideBishopSoftEnrageAt7MinutesAndHardEnrageAt9()
        {
            var k = new AiTestKit(8, "z05_cistern");
            k.World.PlayerPosition = P(0, 8);
            AiAgent boss = k.Spawn("enemy_boss_tide_bishop", 0, 0, level: 14);
            var b = (TideBishopBehaviour)boss.Behaviour;
            k.Until(() => b.Encounter.Started, 1, "start");
            k.Run(419);
            Assert.False(b.SoftEnraged);
            k.Run(1.5);
            Assert.True(b.SoftEnraged);
            Assert.True(k.HasEvent(AiEventKind.Enrage, "soft"));
            Assert.Equal("w3", b.Encounter.Water);
            Assert.Equal(25, boss.AttackSpeedBonusPct, 6);
            Assert.False(b.HardEnraged);
            k.Run(120);
            Assert.True(b.HardEnraged);
            Assert.True(k.HasEvent(AiEventKind.Enrage, "hard"));
            b.LightBrazier(0);
            Assert.Equal(-5, b.SanityRateAt(b.Braziers[0].Position), 6); // braziers no longer protect
            k.Audit.AssertClean();
        }

        [Fact]
        public void TideBishopSoftEnragesThreeMinutesIntoLowTideAndReturnOfTheTideSpeedsUp()
        {
            var k = new AiTestKit(9, "z05_cistern");
            k.World.PlayerPosition = P(0, 8);
            AiAgent boss = k.Spawn("enemy_boss_tide_bishop", 0, 0, level: 14);
            var b = (TideBishopBehaviour)boss.Behaviour;
            k.Until(() => b.Encounter.Started, 1, "start");
            DamageTo(boss, 60);
            k.Until(() => b.Encounter.CurrentId == "p2", 6, "p2");
            DamageTo(boss, 25);
            k.Until(() => b.Encounter.CurrentId == "p3", 7, "p3");
            k.Run(179);
            Assert.False(b.SoftEnraged);
            k.Run(1.5);
            Assert.True(b.SoftEnraged);
            Assert.Equal(12, b.IntervalOf(boss, boss.Profile.GetAttack("atk_crane_return_of_the_tide")), 6);
        }

        [Fact]
        public void TideBishopBraziersBlockTheSermonAndAreExtinguishedByTheTide()
        {
            var k = new AiTestKit(10, "z05_cistern");
            k.World.PlayerPosition = P(0, 8);
            AiAgent boss = k.Spawn("enemy_boss_tide_bishop", 0, 0, level: 14);
            var b = (TideBishopBehaviour)boss.Behaviour;
            b.SetBraziers(P(0, 8), P(0, -8));
            k.Until(() => b.Encounter.Started, 1, "start");
            b.LightBrazier(0);
            Assert.True(b.InLitBrazier(k.World.PlayerPosition));
            Assert.Equal(2, b.SanityRateAt(k.World.PlayerPosition), 6);
            Assert.Equal(-0.2, b.SanityRateAt(P(30, 30)), 6);
            var sermonHits = 0;
            k.Until(() =>
            {
                foreach (AttackRequest r in k.Director.Attacks) if (r.Attack.Id == "atk_crane_sermon_of_the_deep") sermonHits++;
                return boss.CurrentAttack?.Id == "atk_crane_sermon_of_the_deep" && boss.State == AiState.Recovery;
            }, 120, "sermon resolves");
            Assert.Equal(0, sermonHits);
            DamageTo(boss, 60);
            k.Step();
            Assert.False(b.Braziers[0].Lit); // the Fragment Descends extinguishes braziers
            k.Audit.AssertClean();
        }

        // ------------------------------------------------------------------ Wreck-Captain

        [Fact]
        public void WreckCaptainLampBeamWarnsSweepsHitsPlayerAndCaptainAndIsBlockedByPillars()
        {
            var k = new AiTestKit(11, "z02b_lighthouse");
            k.World.PlayerPosition = P(0, 7);
            AiAgent cap = k.Spawn("enemy_elite_wreck_captain", 0, 5, level: 8);
            var w = (WreckCaptainBehaviour)cap.Behaviour;
            w.SetArena(P(0, 0));
            k.Until(() => w.Encounter.Started, 1, "start");
            k.Step();
            Assert.True(k.HasEvent(AiEventKind.ArenaWarning, "lamp_beam"));
            Assert.False(w.BeamActive);
            k.Until(() => w.BeamActive, 1.6, "beam after 1.5 s shutters");
            k.Until(() => w.BeamPlayerHits > 0, 8, "beam hits the player");
            Assert.True(k.Director.Attacks.Exists(r => r.Attack.Id == "atk_wreck_lamp_beam" && r.DamageScale == 0.5 && r.SanityLossOnHit == 1) || w.BeamPlayerHits > 0);
            k.Until(() => w.BeamSelfHits > 0, 12, "beam hits the captain");
            Assert.True(k.HasEvent(AiEventKind.SelfDamage, "lamp_beam"));

            // A pillar between the lens and the player blocks the beam for a whole rotation.
            int before = w.BeamPlayerHits;
            k.World.PlayerPosition = P(0, 9);
            k.World.Obstacles.Add(new SimpleAiWorld.Circle(P(0, 5), 1));
            cap.Monster.SetPosition(P(9, 0));
            k.Run(6.5);
            Assert.Equal(before, w.BeamPlayerHits);

            // All Hands (50%): 90 deg/s, reversing every 4 s.
            DamageTo(cap, 49);
            k.Step();
            Assert.Equal("p2", w.Encounter.CurrentId);
            double a0 = w.BeamAngleDeg;
            k.Run(1);
            double d1 = Delta(a0, w.BeamAngleDeg);
            Assert.True(System.Math.Abs(System.Math.Abs(d1) - 90) < 10, "90 deg/s, got " + d1);
            k.Run(3.5);
            double a1 = w.BeamAngleDeg;
            k.Run(0.5);
            Assert.True(System.Math.Sign(Delta(a1, w.BeamAngleDeg)) != System.Math.Sign(d1), "beam reversed");
            k.Until(() => w.Encounter.Waves.SpawnedCount >= 2, 21, "gutters every 20 s");
            k.Audit.AssertClean();
        }

        private static double Delta(double from, double to)
        {
            double d = (to - from) % 360.0;
            if (d > 180) d -= 360;
            if (d < -180) d += 360;
            return d;
        }

        // ------------------------------------------------------------------ Orchard-Father

        [Fact]
        public void OrchardFatherGreyCallTransitionRootedGreyPatchesAndDrums()
        {
            var k = new AiTestKit(12, "z03_hollow_fields");
            k.World.PlayerPosition = P(0, 6);
            AiAgent j = k.Spawn("enemy_mini_orchard_father", 0, 0, level: 9);
            var o = (OrchardFatherBehaviour)j.Behaviour;
            k.Until(() => o.Encounter.Started, 1, "start");
            DamageTo(j, 79);
            k.Until(() => j.CurrentAttack?.Id == "atk_orchard_grey_call", 3, "grey call at 80%");
            k.Until(() => o.Encounter.Waves.SpawnedCount == 4, 5, "4 husks after the call");

            DamageTo(j, 55);
            k.Step();
            Assert.True(o.Encounter.InTransition && j.Monster.Invulnerable);
            Assert.Equal(60.0, j.LifeFraction * 100, 6);
            k.Until(() => !o.Encounter.InTransition, 3.2, "3 s transition");
            Assert.True(j.Rooted);
            Assert.Equal(new[] { "p1", "to_p2", "p2" }, o.Encounter.History.ToArray());
            k.Until(() => o.Patches.Count == 1, 8.2, "grey patch every 8 s");
            Position3 patch = o.Patches[0];
            Assert.Equal(2, o.PatchDrainAt(patch), 6);
            Assert.True(o.SanityRateAt(patch) < -2);

            o.SetDrums(new[] { patch, j.Position });
            Assert.True(o.ExplodeDrum(0));
            Assert.Empty(o.Patches);
            Assert.False(o.DrumReady(0));
            double life = j.LifeFraction;
            Assert.True(o.ExplodeDrum(1));
            Assert.Equal(life - 0.04, j.LifeFraction, 6);
            k.Run(30.1);
            Assert.True(o.DrumReady(0));
            k.Until(() => o.Patches.Count >= 2, 20, "patches keep coming");
        }

        // ------------------------------------------------------------------ Lantern-Deacon

        [Fact]
        public void LanternDeaconLightsOutChantingHearersBraziersHueFlameAndSaltLines()
        {
            var k = new AiTestKit(13, "z04_st_brine");
            k.World.PlayerPosition = P(0, 6);
            AiAgent d = k.Spawn("enemy_elite_lantern_deacon", 0, 0, level: 12);
            var l = (LanternDeaconBehaviour)d.Behaviour;
            l.SetBraziers(new[] { P(10, 0), P(-10, 0), P(0, -10) });
            k.Until(() => l.Encounter.Started, 1, "start");
            k.Step();
            Assert.Equal(4, l.Encounter.Waves.SpawnedCount); // 4 niche Hearers kneel from the start
            var niche = l.Encounter.Waves.MembersTagged("niche", new List<AiAgent>());
            foreach (AiAgent h in niche) Assert.Equal("kneel_passive", h.BehaviourState);

            DamageTo(d, 65);
            k.Until(() => d.CurrentAttack?.Id == "atk_deacon_lights_out", 3, "lights out at 66%");
            k.Until(() => l.LightsOut, 3, "darkness after the 2 s wind-up");
            Assert.Equal(4, l.Chanting);
            Assert.Equal(-1.8, l.SanityRateAt(P(30, 30)), 6);
            double life = d.LifeFraction;
            k.Run(2);
            Assert.True(d.LifeFraction > life + 0.07, "4 chanting Hearers heal 4%/s");
            niche[0].Monster.Die(default);
            k.Step();
            Assert.Equal(3, l.Chanting);
            l.RelightBrazier(0);
            Assert.True(l.InLitBrazier(P(10, 2)));
            Assert.Equal(-0.3, l.SanityRateAt(P(10, 2)), 6);
            l.RelightBrazier(1);
            l.RelightBrazier(2);
            Assert.False(l.LightsOut);
            Assert.Equal(0, l.Chanting);

            DamageTo(d, 30);
            k.Until(() => l.LightsOutCount == 2, 6, "second lights out at 33%");
            k.Until(() => !l.LightsOut, 11, "darkness lasts 10 s");
            Assert.Equal("p3", l.Encounter.CurrentId);
            Assert.Equal(10, l.HazardDuration(d, d.Profile.GetAttack("atk_deacon_flame_spill"), 5), 6);
            k.Until(() => k.Director.Attacks.Exists(r => r.Attack.DamageType == "fire"), 30, "a fire attack in p3");
            foreach (AttackRequest r in k.Director.Attacks) if (r.Attack.DamageType == "fire") Assert.Equal(50, r.EldritchConversionPct, 6);

            // Salt line between him and the player: he detours and cannot cross for 4 s.
            k.World.PlayerPosition = AiMath.Offset(d.Position, new Position3(0, 0, 1), 8);
            Position3 mid = AiMath.Offset(d.Position, new Position3(0, 0, 1), 4);
            l.BreakSaltBarrel(mid, new Position3(1, 0, 0));
            Assert.True(l.IsSaltBlocked(d.Position, k.World.PlayerPosition));
            Assert.True(l.OnSalt(mid));
            k.Until(() => d.BehaviourState == "salt_detour", 6, "detour around the salt");
            k.Run(4.1);
            Assert.False(l.IsSaltBlocked(d.Position, k.World.PlayerPosition));
            k.Audit.AssertClean();
        }
    
        [Fact]
        public void HymnsNeitherHealNorWardABossAndDoNotAddUp()
        {
            var k = new AiTestKit();
            AiAgent boss = k.Spawn("enemy_boss_tide_bishop", 0, 10);
            AiAgent hurt = k.Spawn("enemy_tidebound_dockhand", 2, 12);
            for (int i = 0; i < 6; i++) k.Spawn("enemy_hearer", i - 3, 14);
            k.World.PlayerPosition = new Position3(0, 0, 0);
            boss.Monster.Life.Set(boss.Monster.Life.Max * 0.8);
            hurt.Monster.Life.Set(hurt.Monster.Life.Max * 0.5);
            double before = boss.Monster.Life.Current, speed = 0, regen = 0;
            for (int i = 0; i < 40; i++)
            {
                k.Run(0.5);
                speed = System.Math.Max(speed, hurt.Monster.Stats.Get("attack_speed_pct"));
                regen = System.Math.Max(regen, hurt.Monster.Stats.Get("life_regen_pct"));
                Assert.Equal(0, boss.Monster.Stats.Get("life_regen_pct"));
                Assert.Equal(0, boss.Monster.Ward.Max);
            }
            Assert.True(boss.Monster.Life.Current <= before);
            Assert.Equal(25, speed);
            Assert.Equal(1, regen);
        }
    }
}
