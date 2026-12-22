using System;
using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;
using Xunit;

namespace DrownedStar.Core.Tests
{
    /// <summary>SkillRuntime activation, costs, combos, channels, hits and statuses.</summary>
    public class SkillRuntimeTests
    {
        private static GameDatabase Db => SkillTestKit.Db;
        private static readonly Position3 Aim = new Position3(0, 0, 10);

        private static void AddNodeMods(StatCollection stats, string nodeId)
        {
            foreach (StatMod m in Db.Nodes.Get(nodeId).Mods) stats.AddModifier(StatModifier.FromData(m, nodeId));
        }

        // ---------------------------------------------------------------- costs, cooldowns, gating

        [Fact]
        public void TornPage_PaysWill_NoCooldown()
        {
            var (rt, user) = SkillTestKit.RuntimeWith("rite_torn_page", 1);
            double will = user.Will.Current;
            SkillActivation a = rt.TryActivate(0, Aim);
            Assert.Equal(SkillUseResult.Ok, a.Result);
            Assert.Equal(2, a.WillSpent);
            Assert.Equal(will - 2, user.Will.Current);
            Assert.Equal("cast_forward", a.AnimClip);
            Assert.Equal(BehaviourType.Projectile, a.Spawns[0].Type);
            Assert.Equal(16, a.Spawns[0].Behaviour.SpeedMps);
            Assert.Equal("rite_torn_page.b_page", a.Spawns[0].VfxCue);
            Assert.Equal(SkillUseResult.Ok, rt.TryActivate(0, Aim).Result);
        }

        [Fact]
        public void NotEnoughWill_Fails_WithoutPaying()
        {
            var (rt, user) = SkillTestKit.RuntimeWith("rite_torn_page", 1);
            user.Will.Set(1);
            Assert.Equal(SkillUseResult.NotEnoughWill, rt.TryActivate(0, Aim).Result);
            Assert.Equal(1, user.Will.Current);
        }

        [Fact]
        public void Cooldown_StartsAndTicks()
        {
            var (rt, _) = SkillTestKit.RuntimeWith("rite_impossible_angle", 5);
            Assert.Equal(SkillUseResult.Ok, rt.TryActivate(0, Aim).Result);
            Assert.Equal(3, rt.CooldownRemaining(0), 9);
            Assert.Equal(SkillUseResult.OnCooldown, rt.TryActivate(0, Aim).Result);
            rt.Tick(2.9);
            Assert.Equal(SkillUseResult.OnCooldown, rt.TryActivate(0, Aim).Result);
            rt.Tick(0.1);
            Assert.Equal(SkillUseResult.Ok, rt.TryActivate(0, Aim).Result);
        }

        [Fact]
        public void SanityRite_CannotBeUsedAtOrBelowCost()
        {
            var (rt, user) = SkillTestKit.RuntimeWith("rite_open_the_eye", 7, 12);
            Assert.Equal(SkillUseResult.NotEnoughSanity, rt.TryActivate(0, Aim).Result);
            Assert.Equal(12, user.Sanity.Current);
            user.Sanity.Set(12.5);
            SkillActivation a = rt.TryActivate(0, Aim);
            Assert.Equal(SkillUseResult.Ok, a.Result);
            Assert.Equal(12, a.SanitySpent);
            Assert.Equal(0.5, user.Sanity.Current, 9);
            Assert.Equal(0, a.WillSpent);
        }

        [Fact]
        public void Breakdown_CannotAct_AndCanActFlag()
        {
            var (rt, user) = SkillTestKit.RuntimeWith("rite_torn_page", 1, 0);
            Assert.Equal(SkillUseResult.CannotAct, rt.TryActivate(0, Aim).Result);
            user.Sanity.Set(50);
            rt.CanAct = false;
            Assert.Equal(SkillUseResult.CannotAct, rt.TryActivate(0, Aim).Result);
            Assert.Equal(SkillUseResult.NoRite, rt.TryActivate(3, Aim).Result);
        }

        [Fact]
        public void WeaponRequirements()
        {
            var (gun, _) = SkillTestKit.RuntimeWith("rite_snap_shot", 1);
            gun.MainHand = null;
            Assert.Equal(SkillUseResult.WeaponRequirement, gun.TryActivate(0, Aim).Result);
            gun.MainHand = SkillTestKit.Weapon("base_service_revolver");
            Assert.Equal(SkillUseResult.Ok, gun.TryActivate(0, Aim).Result);

            var (fist, _) = SkillTestKit.RuntimeWith("rite_knuckle_sermon", 1);
            Assert.Equal(SkillUseResult.Ok, fist.TryActivate(0, Aim).Result); // unarmed
            fist.MainHand = SkillTestKit.Weapon("base_service_revolver");
            Assert.Equal(SkillUseResult.WeaponRequirement, fist.TryActivate(0, Aim).Result);
            fist.MainHand = SkillTestKit.Weapon("base_brass_knuckles");
            Assert.Equal(SkillUseResult.Ok, fist.TryActivate(0, Aim).Result);
        }

        [Fact]
        public void GroundAim_ClampedToRange_LeapMinDistance()
        {
            var (rt, _) = SkillTestKit.RuntimeWith("rite_brine_sigil", 2);
            SkillActivation a = rt.TryActivate(0, new Position3(0, 0, 30));
            Assert.Equal(18, a.Target.Z, 4);
            var (leap, _) = SkillTestKit.RuntimeWith("rite_leap_of_faith", 5);
            Assert.Equal(2, leap.TryActivate(0, new Position3(0, 0, 1)).Target.Z, 4);
        }

        // ---------------------------------------------------------------- spawns and triggers

        [Fact]
        public void Firebomb_ChildrenSpawnOnLand()
        {
            var (rt, _) = SkillTestKit.RuntimeWith("rite_bathtub_firebomb", 5);
            SkillActivation a = rt.TryActivate(0, Aim);
            SpawnRequest lob = a.Spawns.Single(s => s.Behaviour.Id == "b_lob");
            Assert.Equal(SpawnTrigger.OnCast, lob.Trigger);
            Assert.Null(lob.Hit);
            SpawnRequest burst = a.Spawns.Single(s => s.Behaviour.Id == "b_burst");
            Assert.Equal(SpawnTrigger.OnLand, burst.Trigger);
            Assert.Equal("b_lob", burst.ParentId);
            SpawnRequest fire = a.Spawns.Single(s => s.Behaviour.Id == "b_fire");
            Assert.True(fire.Hit.IsDot);
            Assert.Equal(3, fire.Behaviour.DurationS, 9);
        }

        [Fact]
        public void BrineSigil_InsightSpawnsPoolAndDelayedEcho()
        {
            var (rt, _) = SkillTestKit.RuntimeWith("rite_brine_sigil", 10, 15); // Mad
            SkillActivation a = rt.TryActivate(0, Aim);
            SpawnRequest pool = a.Spawns.Single(s => s.Behaviour.PayloadId == "pool");
            Assert.Equal(BehaviourType.GroundEffect, pool.Type);
            Assert.Equal(SpawnTrigger.OnEnd, pool.Trigger);
            Assert.Equal(3, pool.Behaviour.DurationS, 9);
            Assert.Equal(100, pool.Hit.AilmentChancePct[(int)AilmentType.Chill], 9);
            SpawnRequest echo = a.Spawns.Single(s => s.Behaviour.PayloadId == "echo");
            Assert.Equal(0.6, echo.DelayS, 9);
            Assert.Equal(0.6, echo.Hit.MoreMultiplier, 9);
            Assert.Equal(36, echo.Hit.DamageMin.Cold);
            Assert.Equal("rite_brine_sigil.cast.insight", a.CastVfxCue);
        }

        [Fact]
        public void ThresholdWard_SelfStatusAndNovaOnBreak()
        {
            var (rt, user) = SkillTestKit.RuntimeWith("rite_threshold_ward", 9);
            SkillActivation a = rt.TryActivate(0, Aim);
            StatusApplication ward = a.SelfStatuses.Single();
            Assert.Equal("status_threshold_ward", ward.StatusId);
            Assert.Equal(6, ward.DurationS, 9);
            Assert.True(ward.WardAmount > 30);
            Assert.Contains(ward.Mods, m => m.Stat == "sanity_loss_from_eldritch_reduced_pct" && m.Value == 30);
            SpawnRequest nova = a.Spawns.Single(s => s.Behaviour.Id == "b_break");
            Assert.Equal(SpawnTrigger.OnBuffBroken, nova.Trigger);
            Assert.Equal(100, nova.Hit.AilmentChancePct[(int)AilmentType.Chill], 9);
        }

        [Fact]
        public void IronVow_BuffAppliesThroughTracker_AndExpires()
        {
            var (rt, user) = SkillTestKit.RuntimeWith("rite_iron_vow", 6);
            double armour = user.Stats.Get("armour");
            SkillActivation a = rt.TryActivate(0, Aim);
            var tracker = new StatusTracker();
            foreach (StatusApplication s in a.SelfStatuses) tracker.Apply(user.Stats, s);
            Assert.Equal(armour * 1.4, user.Stats.Get("armour"), 6);
            Assert.Equal(20, user.Stats.Get("damage_taken_recouped_as_life_pct"), 9);
            SpawnRequest taunt = a.Spawns.Single(s => s.Behaviour.Id == "b_taunt");
            Assert.Equal(3, taunt.Status.TauntS, 9);
            Assert.Equal(6, taunt.Behaviour.RadiusM, 9);
            tracker.Tick(7.9);
            Assert.True(tracker.IsActive(user.Stats, "status_iron_vow"));
            tracker.Tick(0.2);
            Assert.False(tracker.IsActive(user.Stats, "status_iron_vow"));
            Assert.Equal(armour, user.Stats.Get("armour"), 6);
        }

        [Fact]
        public void HipFlask_RestoresSanity_AndBuffs()
        {
            var (rt, _) = SkillTestKit.RuntimeWith("rite_hip_flask", 13, 35); // Fractured: +20% move speed
            SkillActivation a = rt.TryActivate(0, Aim);
            Assert.Equal(5, a.SanityRestore);
            StatusApplication s = a.SelfStatuses.Single();
            Assert.Contains(s.Mods, m => m.Stat == "attack_speed_pct" && m.Value == 20);
            Assert.Contains(s.Mods, m => m.Stat == "movement_speed_pct" && m.Value == 20);
        }

        [Fact]
        public void ImpossibleAngle_FracturedSelfBuff_MadDestinationFold()
        {
            var (rt, _) = SkillTestKit.RuntimeWith("rite_impossible_angle", 5, 15);
            SkillActivation a = rt.TryActivate(0, Aim);
            StatusApplication buff = a.SelfStatuses.Single();
            Assert.Equal(1.5, buff.DurationS, 9);
            Assert.Contains(buff.Mods, m => m.Stat == "movement_speed_pct" && m.Value == 30);
            Assert.Equal(2, a.Spawns.Count(s => s.Behaviour.Id == "b_fold"));
            Assert.Contains(a.Spawns, s => s.Anchor == "destination");
        }

        [Fact]
        public void UnwrittenName_CurseAreaCarriesStatus()
        {
            var (rt, _) = SkillTestKit.RuntimeWith("rite_unwritten_name", 4);
            SpawnRequest curse = rt.TryActivate(0, Aim).Spawns.Single();
            Assert.Equal(BehaviourType.Curse, curse.Type);
            Assert.Equal("status_unwritten_name", curse.Status.StatusId);
            Assert.True(curse.Status.IsCurse);
            Assert.Equal(30, curse.Hit.AilmentChancePct[(int)AilmentType.Dread], 9);
            Assert.Equal(3.5, curse.Behaviour.RadiusM, 9);
        }

        [Fact]
        public void TollingBell_FracturedAddsDamage_MadStunsAndWidens()
        {
            var (rt, _) = SkillTestKit.RuntimeWith("rite_tolling_bell", 9, 15);
            SkillActivation a = rt.TryActivate(0, Aim);
            SpawnRequest hit = a.Spawns.Single(s => s.Behaviour.PayloadId == "insight_hit");
            Assert.True(hit.Hit.DamageMax.Eldritch > 0);
            SpawnRequest toll = a.Spawns.Single(s => s.Behaviour.PayloadId == "toll");
            Assert.Equal(9, toll.Behaviour.RadiusM, 9);
            Assert.Equal(0.5, toll.Status.StunS, 9);
        }

        // ---------------------------------------------------------------- combos

        [Fact]
        public void KnuckleSermon_ThreeStepCombo_AndReset()
        {
            var (rt, _) = SkillTestKit.RuntimeWith("rite_knuckle_sermon", 1);
            double[] eff = { 1.0, 1.1, 2.1, 1.0 };
            string[] anim = { "melee_jab_1", "melee_jab_2", "melee_hook", "melee_jab_1" };
            for (int i = 0; i < 4; i++)
            {
                SkillActivation a = rt.TryActivate(0, Aim);
                Assert.Equal(anim[i], a.AnimClip);
                Assert.Equal(eff[i], a.Spawns[0].Hit.DamageEffectiveness, 9);
                if (i == 2) Assert.Equal(140, a.Spawns[0].Hit.StaggerPct, 9);
                Assert.Equal(i == 2 ? 1 : 0, a.Spawns[0].Hit.KnockbackM, 9);
                rt.Tick(0.5);
            }
            rt.Tick(5);
            Assert.Equal(1, rt.TryActivate(0, Aim).ComboStep);
        }

        [Fact]
        public void KnuckleSermon_InsightThirdHit()
        {
            var (rt, _) = SkillTestKit.RuntimeWith("rite_knuckle_sermon", 1, 15);
            rt.TryActivate(0, Aim); rt.TryActivate(0, Aim);
            SkillActivation third = rt.TryActivate(0, Aim);
            SpawnRequest wave = third.Spawns.Single(s => s.Behaviour.PayloadId == "shockwave");
            Assert.Equal("cone", wave.Behaviour.Shape);
            Assert.Equal(2.5, wave.Behaviour.LengthM, 9);
            Assert.Equal(0.6, wave.Hit.MoreMultiplier, 9);
            HitTemplate main = third.Spawns[0].Hit;
            Assert.Equal(100, main.AilmentChancePct[(int)AilmentType.Dread], 9);
            Assert.Equal(2, main.LifeOnHitPctOfMax, 9);
            Assert.Contains(main.Conversions, c => c.To == DamageType.Eldritch && c.Pct == 30);
        }

        // ---------------------------------------------------------------- channels

        [Fact]
        public void Threnody_TicksDrainWill_AndStopWhenEmpty()
        {
            var (rt, user) = SkillTestKit.RuntimeWith("rite_unheard_threnody", 11);
            SkillActivation start = rt.TryActivate(0, Aim);
            Assert.True(start.IsChannel);
            Assert.Equal(0.4, start.MoveSpeedMultiplier, 9);
            double perS = rt.Resolve(0).WillCostPerSecond;
            double before = user.Will.Current;
            IReadOnlyList<SkillActivation> ticks = rt.Tick(0.99);
            Assert.Equal(4, ticks.Count); // t = 0, 0.25, 0.5, 0.75
            Assert.Equal(before - 4 * perS * 0.25, user.Will.Current, 6);
            Assert.All(ticks, t => Assert.Equal(BehaviourType.Area, t.Spawns[0].Type));
            user.Will.Set(0);
            Assert.Empty(rt.Tick(0.5));
            Assert.False(rt.IsChanneling);
        }

        [Fact]
        public void Threnody_MadCrescendo()
        {
            var (rt, _) = SkillTestKit.RuntimeWith("rite_unheard_threnody", 11, 15);
            rt.TryActivate(0, Aim);
            var all = new List<SkillActivation>();
            for (int i = 0; i < 30; i++) all.AddRange(rt.Tick(0.25));
            Assert.Equal(1.0, all[0].Spawns[0].Hit.MoreMultiplier, 9);
            Assert.Equal(1.1, all[4].Spawns[0].Hit.MoreMultiplier, 9);   // t = 1.0
            Assert.Equal(1.5, all.Last().Spawns[0].Hit.MoreMultiplier, 9); // capped at 5 stacks
        }

        [Fact]
        public void Typewriter_ConsumesRoundsPerTick_TracerEveryTenth_ReloadsWhenEmpty()
        {
            var (rt, _) = SkillTestKit.RuntimeWith("rite_typewriter_burst", 6, 15);
            Assert.Equal(30, rt.Chambers.Rounds);
            rt.TryActivate(0, Aim);
            var ticks = new List<SkillActivation>();
            for (int i = 0; i < 40; i++) ticks.AddRange(rt.Tick(0.1));
            Assert.Equal(30, ticks.Count);
            Assert.False(rt.IsChanneling);
            Assert.True(rt.Chambers.IsReloading);
            Assert.Equal("tracer", ticks[9].Spawns[0].Hit.PayloadId);
            Assert.Equal(1.5, ticks[9].Spawns[0].Hit.ImpactRadiusM, 9);
            Assert.Equal("round", ticks[8].Spawns[0].Hit.PayloadId);
            Assert.True(ticks[29].Spawns[0].Behaviour.SpreadDeg > ticks[0].Spawns[0].Behaviour.SpreadDeg);
            Assert.Equal(20, ticks[29].Spawns[0].Behaviour.SpreadDeg, 9);
        }

        // ---------------------------------------------------------------- hits

        [Fact]
        public void SnapShot_HitIsWeaponRollTimesEffectivenessPlusAdded()
        {
            var (rt, user) = SkillTestKit.RuntimeWith("rite_snap_shot", 1);
            HitTemplate t = rt.TryActivate(0, Aim).Spawns[0].Hit;
            Assert.Equal(PayloadKind.Attack, t.Kind);
            Assert.Equal(0.76, t.DamageEffectiveness, 9);
            Assert.Equal(6, t.BaseCritChancePct, 9); // service revolver base crit
            var pipe = new PassThroughPipeline();
            var rng = new Pcg32(7);
            for (int i = 0; i < 200; i++)
            {
                Hit h = rt.HitBuilder.Build(t, user, pipe, rng);
                Assert.InRange(h.Damage.Physical, 3 * 0.76 + 2, 7 * 0.76 + 2); // revolver 3-7 x 76 % + added 2
                Assert.Equal(10, h.AilmentFlatChancePct[(int)AilmentType.Bleed], 9);
            }
            Assert.Equal(0.76, pipe.LastEffectiveness, 9);
        }

        [Fact]
        public void WrongColouredRound_ConvertsWeaponDamageToEldritch()
        {
            var (rt, user) = SkillTestKit.RuntimeWith("rite_wrong_coloured_round", 7);
            HitTemplate t = rt.TryActivate(0, Aim).Spawns[0].Hit;
            Assert.Equal(2.8, t.DamageEffectiveness, 9);
            Hit h = rt.HitBuilder.Build(t, user, new PassThroughPipeline(), new Pcg32(1));
            Assert.Equal(0, h.Damage.Physical, 9);
            Assert.InRange(h.Damage.Eldritch, 3 * 2.8 + 22, 7 * 2.8 + 31); // L7 added 22-31 eldritch
        }

        [Fact]
        public void Conversion_SingleForwardPass_CappedAt100()
        {
            var d = DamageByType.Of(DamageType.Physical, 100);
            var over = new[] { new DamageConversion(DamageType.Physical, DamageType.Eldritch, 30), new DamageConversion(DamageType.Physical, DamageType.Eldritch, 50) };
            DamageByType r = SkillHitBuilder.Convert(d, over, 40);
            Assert.Equal(0, r.Physical, 9);
            Assert.Equal(100, r.Eldritch, 9);
            DamageByType split = SkillHitBuilder.Convert(d, new[] { new DamageConversion(DamageType.Physical, DamageType.Fire, 60), new DamageConversion(DamageType.Physical, DamageType.Eldritch, 60) });
            Assert.Equal(50, split.Fire, 9);
            Assert.Equal(50, split.Eldritch, 9);
            DamageByType chain = SkillHitBuilder.Convert(d, new[] { new DamageConversion(DamageType.Physical, DamageType.Lightning, 50), new DamageConversion(DamageType.Lightning, DamageType.Eldritch, 50) });
            Assert.Equal(50, chain.Physical, 9);
            Assert.Equal(25, chain.Lightning, 9);
            Assert.Equal(25, chain.Eldritch, 9);
            DamageByType backward = SkillHitBuilder.Convert(DamageByType.Of(DamageType.Eldritch, 10), new[] { new DamageConversion(DamageType.Eldritch, DamageType.Fire, 50) });
            Assert.Equal(10, backward.Eldritch, 9);
        }

        [Fact]
        public void HymnFromBelow_ConvertsFortyPercentOfPhysical()
        {
            var (rt, user) = SkillTestKit.RuntimeWith("rite_relic_hurl", 2);
            AddNodeMods(user.Stats, "node_sz_ks");
            HitTemplate t = rt.TryActivate(0, Aim).Spawns[0].Hit;
            var pipe = new PassThroughPipeline();
            Hit h = rt.HitBuilder.Build(t, user, pipe, new Pcg32(3));
            double phys = h.Damage.Physical;
            Assert.InRange(phys, 9 * 0.6 - 1e-9, 14 * 0.6 + 1e-9);
            Assert.Equal(phys / 0.6 * 0.4, h.Damage.Eldritch, 6);
            rt.HitBuilder.IncludeCharacterConversion = false;
            Hit h2 = rt.HitBuilder.Build(t, user, pipe, new Pcg32(3));
            Assert.Equal(0, h2.Damage.Eldritch, 9);
        }

        [Fact]
        public void GlyphMore_AndManyLessDamage_MultiplyHit()
        {
            var (rt, user) = SkillTestKit.RuntimeWith("rite_breakwater_slam", 4, 100, "glyph_of_the_heavy_hand", "glyph_of_the_narrow_way", "glyph_of_quick_hands");
            HitTemplate t = rt.TryActivate(0, Aim).Spawns[0].Hit;
            Assert.Equal(1.3 * 1.3 * 0.9, t.MoreMultiplier, 9); // melee more, area more, quick hands less
            Assert.Equal(200 * 1.4, t.StaggerPct, 9);
            Hit h = rt.HitBuilder.Build(t, user, new PassThroughPipeline(), new Pcg32(9));
            Assert.InRange(h.Damage.Physical, (3 * 1.89 + 7) * t.MoreMultiplier - 1e-6, (7 * 1.89 + 11) * t.MoreMultiplier + 1e-6);
        }

        [Fact]
        public void DeadMansHand_OnlyLastRoundCrits()
        {
            var (rt, user) = SkillTestKit.RuntimeWith("rite_snap_shot", 1);
            AddNodeMods(user.Stats, "node_g_ks");
            var pipe = new PassThroughPipeline();
            for (int shot = 1; shot <= 6; shot++)
            {
                SkillActivation a = rt.TryActivate(0, Aim);
                Assert.Equal(SkillUseResult.Ok, a.Result);
                HitTemplate t = a.Spawns[0].Hit;
                Hit h = rt.HitBuilder.Build(t, user, pipe, new Pcg32((ulong)shot));
                Assert.Equal(shot == 6 ? CritPolicy.Always : CritPolicy.Never, t.Crit);
                Assert.Equal(shot == 6, h.IsCrit);
                Assert.Equal(shot == 6 ? SkillHitBuilder.ForceCritBase : SkillHitBuilder.ForbidCritBase, pipe.LastBaseCrit);
            }
            Assert.Equal(SkillUseResult.Reloading, rt.TryActivate(0, Aim).Result);
            Assert.Equal(1.1 / 0.8, rt.Chambers.ReloadTimeS, 9); // Dead Man's Hand: 20% reduced reload speed
            // non-firearm hits never crit with the keystone
            var (z, zu) = SkillTestKit.RuntimeWith("rite_relic_hurl", 2);
            AddNodeMods(zu.Stats, "node_g_ks");
            Assert.Equal(CritPolicy.Never, z.TryActivate(0, Aim).Spawns[0].Hit.Crit);
        }

        [Fact]
        public void InscribedLastRound_SaltCut()
        {
            var (rt, user) = SkillTestKit.RuntimeWith("rite_snap_shot", 1);
            HitTemplate last = null;
            for (int i = 0; i < 6; i++)
            {
                SkillActivation a = rt.TryActivate(0, Aim);
                Assert.Equal(i == 5, a.Shot.Inscribed);
                last = a.Spawns[0].Hit;
            }
            Assert.True(last.Inscribed);
            Assert.Equal(1.4, last.MoreMultiplier, 9);
            Assert.Equal(10 + 30, last.AilmentChancePct[(int)AilmentType.Bleed], 9);
            Assert.Contains(last.ConditionalMods, m => m.Stat == "damage_vs_hue_touched_pct" && m.Value == 25);
        }

        [Fact]
        public void ChannelAndEcho_ViaAnnotate()
        {
            var (rt, user) = SkillTestKit.RuntimeWith("rite_torn_page", 5, 60); // Unsettled: cap 3
            for (int i = 0; i < 4; i++) rt.TryActivate(0, Aim);
            Assert.Equal(3, rt.Marginalia.Stacks);
            ClassActionOutcome o = rt.TryClassAction();
            Assert.True(o.Success);
            Assert.Equal(6, o.SanitySpent);
            Assert.Equal(54, user.Sanity.Current, 9);
            Assert.Equal(0, rt.Marginalia.Stacks);
            SkillActivation cast = rt.TryActivate(0, Aim);
            Assert.False(cast.IsEcho);
            Assert.Empty(rt.Tick(0.2));
            IReadOnlyList<SkillActivation> echo = rt.Tick(0.2);
            SkillActivation e = Assert.Single(echo);
            Assert.True(e.IsEcho);
            Assert.Equal(0, e.WillSpent);
            Assert.Equal(0.7, e.Spawns[0].Hit.MoreMultiplier, 9);
        }

        [Fact]
        public void BackAlleyVault_MadKillResetsCooldown()
        {
            var (rt, _) = SkillTestKit.RuntimeWith("rite_back_alley_vault", 4, 15);
            rt.TryActivate(0, Aim);
            Assert.True(rt.CooldownRemaining(0) > 0);
            rt.NotifyKill(0);
            Assert.Equal(0, rt.CooldownRemaining(0));
            var (lucid, _) = SkillTestKit.RuntimeWith("rite_back_alley_vault", 4, 90);
            lucid.TryActivate(0, Aim);
            lucid.NotifyKill(0);
            Assert.True(lucid.CooldownRemaining(0) > 0);
        }

        // ---------------------------------------------------------------- statuses

        [Fact]
        public void StatusTracker_CurseReplaces_BossPotency_Substitute()
        {
            StatCollection enemy = new StatCollection(SkillTestKit.Registry);
            var tracker = new StatusTracker();
            ResolvedPayload name = SkillTestKit.Resolve("rite_unwritten_name", 4).Payload("main");
            tracker.Apply(enemy, name.Status);
            Assert.Equal(23, enemy.Get("damage_taken_pct"), 9);
            ResolvedPayload bell = SkillTestKit.Resolve("rite_tolling_bell", 9).Payload("toll");
            tracker.Apply(enemy, bell.Status);
            Assert.False(tracker.IsActive(enemy, "status_unwritten_name")); // newest curse replaces
            Assert.Equal(0, enemy.Get("damage_taken_pct"), 9);
            Assert.Equal(20, enemy.Get("physical_damage_taken_pct"), 9);

            StatCollection boss = new StatCollection(SkillTestKit.Registry);
            tracker.Apply(boss, name.Status, MonsterRarity.Boss);
            Assert.Equal(11.5, boss.Get("damage_taken_pct"), 9);

            ResolvedPayload grasp = SkillTestKit.Resolve("rite_call_the_undertow", 7).Payload("grasp");
            StatCollection unique = new StatCollection(SkillTestKit.Registry);
            tracker.Apply(unique, grasp.Status, MonsterRarity.Unique);
            Assert.False(unique.IsSet("rooted"));
            Assert.Equal(0.5, unique.GetMoreMultiplier("movement_speed_pct"), 9);
            StatCollection normal = new StatCollection(SkillTestKit.Registry);
            tracker.Apply(normal, grasp.Status);
            Assert.True(normal.IsSet("rooted"));
            tracker.Tick(2.1);
            Assert.False(normal.IsSet("rooted"));
        }

        [Fact]
        public void DeadMansMark_OnHitStatusWithRefund()
        {
            var (rt, _) = SkillTestKit.RuntimeWith("rite_dead_mans_mark", 11, 15);
            HitTemplate t = rt.TryActivate(0, Aim).Spawns[0].Hit;
            StatusApplication mark = t.OnHitStatus;
            Assert.Equal("status_dead_mans_mark", mark.StatusId);
            Assert.Equal(1, mark.MaxTargets);
            Assert.Equal(3, mark.OnDeathSanityRestore);
            Assert.Equal(rt.Resolve(0).WillCost * 0.5, mark.OnDeathWillRefund, 9);
            Assert.Equal("dread", mark.PermanentAilment);
            Assert.Contains(mark.Mods, m => m.Stat == "damage_taken_from_owner_attacks_pct" && m.Value == 30);
        }
    }
}
