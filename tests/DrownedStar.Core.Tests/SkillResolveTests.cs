using System;
using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;
using Xunit;

namespace DrownedStar.Core.Tests
{
    /// <summary>Rite resolution: SKILLS 8 tables, SKILLS 4 formulas, Insight tiers, Glyph mods.</summary>
    public class SkillResolveTests
    {
        private static GameDatabase Db => SkillTestKit.Db;

        // ---------------------------------------------------------------- SKILLS 8 catalogue numbers (L1 / L10 / L20)

        [Theory]
        [InlineData("rite_torn_page", "main", 1, "eldritch", 8, 13, false)]
        [InlineData("rite_torn_page", "main", 10, "eldritch", 26, 42, false)]
        [InlineData("rite_torn_page", "main", 20, "eldritch", 96, 157, false)]
        [InlineData("rite_brine_sigil", "main", 1, "cold", 11, 17, false)]
        [InlineData("rite_brine_sigil", "main", 10, "cold", 36, 55, false)]
        [InlineData("rite_brine_sigil", "main", 20, "cold", 133, 205, false)]
        [InlineData("rite_impossible_angle", "main", 1, "eldritch", 8, 12, false)]
        [InlineData("rite_impossible_angle", "main", 10, "eldritch", 26, 39, false)]
        [InlineData("rite_impossible_angle", "main", 20, "eldritch", 96, 145, false)]
        [InlineData("rite_inkborn_servitors", "minion_hit", 1, "physical", 3, 6, false)]
        [InlineData("rite_inkborn_servitors", "minion_hit", 1, "eldritch", 1, 2, false)]
        [InlineData("rite_inkborn_servitors", "minion_hit", 10, "physical", 10, 20, false)]
        [InlineData("rite_inkborn_servitors", "minion_hit", 10, "eldritch", 3, 7, false)]
        [InlineData("rite_inkborn_servitors", "minion_hit", 20, "physical", 36, 72, false)]
        [InlineData("rite_inkborn_servitors", "minion_hit", 20, "eldritch", 12, 24, false)]
        [InlineData("rite_open_the_eye", "pillar", 1, "eldritch", 18, 26, false)]
        [InlineData("rite_open_the_eye", "pillar", 10, "eldritch", 59, 85, false)]
        [InlineData("rite_open_the_eye", "pillar", 20, "eldritch", 217, 313, false)]
        [InlineData("rite_threshold_ward", "nova", 1, "cold", 10, 15, false)]
        [InlineData("rite_threshold_ward", "nova", 10, "cold", 24, 35, false)]
        [InlineData("rite_threshold_ward", "nova", 20, "cold", 61, 92, false)]
        [InlineData("rite_unheard_threnody", "tick", 1, "lightning", 2, 3, false)]
        [InlineData("rite_unheard_threnody", "tick", 1, "eldritch", 1, 2, false)]
        [InlineData("rite_unheard_threnody", "tick", 10, "lightning", 7, 10, false)]
        [InlineData("rite_unheard_threnody", "tick", 10, "eldritch", 3, 7, false)]
        [InlineData("rite_unheard_threnody", "tick", 20, "lightning", 24, 36, false)]
        [InlineData("rite_unheard_threnody", "tick", 20, "eldritch", 12, 24, false)]
        [InlineData("rite_colour_blight", "dot", 1, "eldritch", 14, 14, true)]
        [InlineData("rite_colour_blight", "dot", 10, "eldritch", 46, 46, true)]
        [InlineData("rite_colour_blight", "dot", 20, "eldritch", 169, 169, true)]
        [InlineData("rite_snap_shot", "main", 1, "physical", 2, 2, false)]
        [InlineData("rite_snap_shot", "main", 10, "physical", 5, 8, false)]
        [InlineData("rite_snap_shot", "main", 20, "physical", 19, 29, false)]
        [InlineData("rite_coach_gun_blast", "pellet", 1, "physical", 1, 2, false)]
        [InlineData("rite_coach_gun_blast", "pellet", 10, "physical", 3, 7, false)]
        [InlineData("rite_coach_gun_blast", "pellet", 20, "physical", 12, 24, false)]
        [InlineData("rite_back_alley_vault", "main", 1, "physical", 2, 3, false)]
        [InlineData("rite_back_alley_vault", "main", 10, "physical", 7, 10, false)]
        [InlineData("rite_back_alley_vault", "main", 20, "physical", 24, 36, false)]
        [InlineData("rite_bathtub_firebomb", "burst", 1, "fire", 10, 15, false)]
        [InlineData("rite_bathtub_firebomb", "burst", 10, "fire", 33, 49, false)]
        [InlineData("rite_bathtub_firebomb", "burst", 20, "fire", 121, 181, false)]
        [InlineData("rite_bathtub_firebomb", "burning", 1, "fire", 6, 6, true)]
        [InlineData("rite_bathtub_firebomb", "burning", 10, "fire", 20, 20, true)]
        [InlineData("rite_bathtub_firebomb", "burning", 20, "fire", 72, 72, true)]
        [InlineData("rite_typewriter_burst", "round", 1, "physical", 1, 1, false)]
        [InlineData("rite_typewriter_burst", "round", 10, "physical", 3, 3, false)]
        [InlineData("rite_typewriter_burst", "round", 20, "physical", 12, 12, false)]
        [InlineData("rite_typewriter_burst", "tracer", 1, "eldritch", 3, 5, false)]
        [InlineData("rite_typewriter_burst", "tracer", 10, "eldritch", 10, 16, false)]
        [InlineData("rite_typewriter_burst", "tracer", 20, "eldritch", 36, 60, false)]
        [InlineData("rite_wrong_coloured_round", "main", 1, "eldritch", 10, 14, false)]
        [InlineData("rite_wrong_coloured_round", "main", 10, "eldritch", 33, 46, false)]
        [InlineData("rite_wrong_coloured_round", "main", 20, "eldritch", 121, 169, false)]
        [InlineData("rite_tripwire_charge", "blast", 1, "physical", 14, 21, false)]
        [InlineData("rite_tripwire_charge", "blast", 1, "fire", 6, 9, false)]
        [InlineData("rite_tripwire_charge", "blast", 10, "physical", 46, 68, false)]
        [InlineData("rite_tripwire_charge", "blast", 10, "fire", 20, 29, false)]
        [InlineData("rite_tripwire_charge", "blast", 20, "physical", 169, 253, false)]
        [InlineData("rite_tripwire_charge", "blast", 20, "fire", 72, 109, false)]
        [InlineData("rite_knuckle_sermon", "main", 1, "physical", 3, 5, false)]
        [InlineData("rite_knuckle_sermon", "main", 10, "physical", 8, 16, false)]
        [InlineData("rite_knuckle_sermon", "main", 20, "physical", 30, 59, false)]
        [InlineData("rite_relic_hurl", "main", 1, "physical", 8, 12, false)]
        [InlineData("rite_relic_hurl", "main", 1, "fire", 4, 6, false)]
        [InlineData("rite_relic_hurl", "main", 10, "physical", 26, 39, false)]
        [InlineData("rite_relic_hurl", "main", 10, "fire", 13, 20, false)]
        [InlineData("rite_relic_hurl", "main", 20, "physical", 96, 145, false)]
        [InlineData("rite_relic_hurl", "main", 20, "fire", 48, 72, false)]
        [InlineData("rite_breakwater_slam", "main", 1, "physical", 5, 8, false)]
        [InlineData("rite_breakwater_slam", "main", 10, "physical", 16, 26, false)]
        [InlineData("rite_breakwater_slam", "main", 20, "physical", 60, 96, false)]
        [InlineData("rite_leap_of_faith", "main", 1, "physical", 3, 5, false)]
        [InlineData("rite_leap_of_faith", "main", 10, "physical", 10, 16, false)]
        [InlineData("rite_leap_of_faith", "main", 20, "physical", 36, 60, false)]
        [InlineData("rite_call_the_undertow", "grasp", 1, "eldritch", 12, 18, false)]
        [InlineData("rite_call_the_undertow", "grasp", 10, "eldritch", 39, 59, false)]
        [InlineData("rite_call_the_undertow", "grasp", 20, "eldritch", 145, 217, false)]
        [InlineData("rite_call_the_undertow", "hold", 1, "eldritch", 6, 6, true)]
        [InlineData("rite_call_the_undertow", "hold", 10, "eldritch", 20, 20, true)]
        [InlineData("rite_call_the_undertow", "hold", 20, "eldritch", 72, 72, true)]
        [InlineData("rite_tolling_bell", "insight_hit", 1, "eldritch", 10, 14, false)]
        [InlineData("rite_tolling_bell", "insight_hit", 10, "eldritch", 33, 46, false)]
        [InlineData("rite_tolling_bell", "insight_hit", 20, "eldritch", 121, 169, false)]
        [InlineData("rite_driftwood_saint", "pulse", 1, "fire", 8, 12, false)]
        [InlineData("rite_driftwood_saint", "pulse", 10, "fire", 26, 39, false)]
        [InlineData("rite_driftwood_saint", "pulse", 20, "fire", 96, 145, false)]
        [InlineData("rite_anchor_sweep", "main", 1, "physical", 6, 10, false)]
        [InlineData("rite_anchor_sweep", "main", 10, "physical", 20, 33, false)]
        [InlineData("rite_anchor_sweep", "main", 20, "physical", 72, 121, false)]
        public void PayloadDamage_MatchesSkillsTables(string riteId, string payloadId, int level, string type, int min, int max, bool perSecond)
        {
            SkillInstance inst = SkillTestKit.Resolve(riteId, level);
            ResolvedPayload p = inst.Payload(payloadId);
            Assert.NotNull(p);
            DamageType t = GameIds.ParseDamageType(type);
            if (perSecond)
            {
                Assert.Equal(min, p.DotPerSecond[t], 6);
            }
            else
            {
                Assert.Equal(min, p.DamageMin[t], 6);
                Assert.Equal(max, p.DamageMax[t], 6);
            }
        }

        [Theory]
        [InlineData("rite_snap_shot", "main", 76.0, 1.8)]
        [InlineData("rite_coach_gun_blast", "pellet", 35.0, 0.6)]
        [InlineData("rite_back_alley_vault", "main", 80.0, 1.0)]
        [InlineData("rite_typewriter_burst", "round", 22.0, 0.4)]
        [InlineData("rite_typewriter_burst", "tracer", 60.0, 0.0)]
        [InlineData("rite_wrong_coloured_round", "main", 250.0, 5.0)]
        [InlineData("rite_dead_mans_mark", "main", 50.0, 1.0)]
        [InlineData("rite_knuckle_sermon", "main", 100.0, 2.0)]
        [InlineData("rite_breakwater_slam", "main", 180.0, 3.0)]
        [InlineData("rite_leap_of_faith", "main", 120.0, 2.0)]
        [InlineData("rite_anchor_sweep", "main", 220.0, 3.0)]
        public void WeaponDamagePct_GrowsPerLevel(string riteId, string payloadId, double basePct, double perLevel)
        {
            foreach (int level in new[] { 1, 10, 20 })
            {
                SkillInstance inst = SkillTestKit.Resolve(riteId, level);
                Assert.Equal(basePct + perLevel * (level - 1), inst.Payload(payloadId).WeaponDamagePct, 6);
            }
        }

        [Fact]
        public void LevelTable_FollowsCompoundingGrowthFormula()
        {
            // SKILLS 4: min/max(L) = round(base x (1 + growth)^(L-1)), minimum 1.
            foreach (RiteDef r in Db.RitesData.Rites.Where(x => x.BasicAttack == null))
                foreach (RitePayload p in r.Payloads)
                {
                    if (!string.IsNullOrEmpty(p.ScaleOf)) continue;
                    foreach (var pair in new[] { (p.Damage, "damage"), (p.DotPerS, "dot") })
                        foreach (DamageRange d in pair.Item1)
                            foreach (int level in new[] { 1, 10, 20 })
                            {
                                double g = Math.Pow(1 + r.GrowthPctPerLevel / 100.0, level - 1);
                                SkillInstance inst = SkillTestKit.Resolve(r.Id, level);
                                ResolvedPayload rp = inst.Payload(p.Id);
                                DamageType t = GameIds.ParseDamageType(d.Type);
                                double lo = pair.Item2 == "dot" ? rp.DotPerSecond[t] : rp.DamageMin[t];
                                double hi = pair.Item2 == "dot" ? rp.DotPerSecond[t] : rp.DamageMax[t];
                                Assert.True(Math.Abs(Math.Max(1, Math.Round(d.Min * g)) - lo) <= 1, r.Id + "." + p.Id + " L" + level + " min " + lo);
                                if (pair.Item2 != "dot") Assert.True(Math.Abs(Math.Max(1, Math.Round(d.Max * g)) - hi) <= 1, r.Id + "." + p.Id + " L" + level + " max " + hi);
                            }
                }
        }

        public static IEnumerable<object[]> AllRitesAllLevels()
        {
            foreach (RiteDef r in TestData.Db.RitesData.Rites.Where(x => x.BasicAttack == null))
                foreach (int level in new[] { 1, 10, 20 })
                    yield return new object[] { r.Id, level };
        }

        [Theory]
        [MemberData(nameof(AllRitesAllLevels))]
        public void EveryRite_ResolvesAndActivates_AtEveryInsightTier(string riteId, int level)
        {
            foreach (SanityState s in new[] { SanityState.Lucid, SanityState.Unsettled, SanityState.Fractured, SanityState.Mad })
            {
                int charLevel = Math.Max(level, Db.Rites.Get(riteId).UnlockLevel);
                var (rt, user) = SkillTestKit.RuntimeWith(riteId, charLevel, SkillTestKit.SanityFor(s));
                SkillInstance inst = rt.Resolve(0);
                Assert.Equal(charLevel, inst.Level);
                Assert.True(inst.UseTimeS > 0);
                SkillActivation a = rt.TryActivate(0, new Position3(5, 0, 5));
                Assert.Equal(SkillUseResult.Ok, a.Result);
                if (!a.IsChannel) Assert.NotEmpty(a.Spawns);
                Assert.False(string.IsNullOrEmpty(a.AnimClip));
                Assert.Equal(s >= SanityState.Fractured, a.InsightActive);
                foreach (SpawnRequest sp in a.Spawns)
                {
                    Assert.NotNull(sp.Behaviour);
                    Assert.StartsWith(riteId + ".", sp.VfxCue);
                }
                if (a.IsChannel)
                {
                    IReadOnlyList<SkillActivation> ticks = rt.Tick(1.0);
                    Assert.True(ticks.Count > 0, riteId + " no channel ticks at " + s);
                    Assert.All(ticks, t => Assert.True(t.IsChannelTick));
                }
            }
        }

        [Fact]
        public void EveryDataOp_IsHandledOrAStat()
        {
            foreach (RiteDef r in Db.RitesData.Rites.Where(x => x.BasicAttack == null))
                foreach (RiteInsight t in r.Insight)
                    foreach (RiteInsightMod m in t.Mods)
                        Assert.True(Db.Stats.Contains(m.Op) || SkillResolver.KnownBespokeOps.Contains(m.Op), r.Id + " op " + m.Op);
            foreach (GlyphDef g in Db.GlyphsData.Glyphs)
                foreach (GlyphMod m in g.Mods)
                    Assert.True(Db.Stats.Contains(m.Op), g.Id + " op " + m.Op);
            foreach (InsightOpDef op in Db.RitesData.InsightOps)
                Assert.Contains(op.Id, SkillResolver.KnownBespokeOps);
        }

        // ---------------------------------------------------------------- costs, cooldowns, use time

        [Fact]
        public void WillCost_ScalesByLevelAndGlyphMultiplier()
        {
            Assert.Equal(2, SkillTestKit.Resolve("rite_torn_page", 1).WillCost);
            Assert.Equal(6, SkillTestKit.Resolve("rite_torn_page", 20).WillCost);
            // 6 x 1.4 (Glyph of the Many) = 8.4 -> 8
            Assert.Equal(8, SkillTestKit.Resolve("rite_torn_page", 20, 0, null, "glyph_of_the_many").WillCost);
            // 8 x 1.3 x 1.2 = 12.48 -> 12
            Assert.Equal(12, SkillTestKit.Resolve("rite_brine_sigil", 1, 0, null, "glyph_of_the_wide_circle", "glyph_of_quick_hands").WillCost);
            Assert.Equal(10, SkillTestKit.Resolve("rite_unheard_threnody", 1).WillCostPerSecond);
        }

        [Fact]
        public void SanityCost_IsFlat_AndUnquietMindAddsOneUnmultiplied()
        {
            Assert.Equal(12, SkillTestKit.Resolve("rite_open_the_eye", 20).SanityCost);
            Assert.Equal(10, SkillTestKit.Resolve("rite_wrong_coloured_round", 1).SanityCost);
            Assert.Equal(8, SkillTestKit.Resolve("rite_call_the_undertow", 1).SanityCost);
            Assert.Equal(13, SkillTestKit.Resolve("rite_open_the_eye", 1, 0, null, "glyph_of_the_unquiet_mind", "glyph_of_the_wide_circle").SanityCost);
            SkillInstance thr = SkillTestKit.Resolve("rite_unheard_threnody", 11, 2, null, "glyph_of_the_unquiet_mind");
            Assert.Equal(0, thr.SanityCost);
            Assert.Equal(1, thr.SanityCostPerSecond);
        }

        [Fact]
        public void UseTime_UsesCastOrAttackSpeed_AndQuickHands()
        {
            StatCollection st = SkillTestKit.Stats();
            st.AddModifier(new StatModifier("cast_speed_pct", ModifierKind.Flat, 30, "test"));
            Assert.Equal(0.85 / 1.3, SkillTestKit.Resolve("rite_torn_page", 1, 0, st).UseTimeS, 9);
            Assert.Equal(0.85 / (1.3 * 1.2), SkillTestKit.Resolve("rite_torn_page", 1, 0, st, "glyph_of_quick_hands").UseTimeS, 9);
            // attack speed does not touch spells
            StatCollection atk = SkillTestKit.Stats("gunfighter");
            atk.AddModifier(new StatModifier("attack_speed_pct", ModifierKind.Flat, 10, "test"));
            Assert.Equal(0.85, SkillTestKit.Resolve("rite_torn_page", 1, 0, atk).UseTimeS, 9);
            Assert.Equal(0.42 / 1.1, SkillTestKit.Resolve("rite_snap_shot", 1, 0, atk).UseTimeS, 9);
        }

        [Fact]
        public void Cooldowns_InsightAndRecovery()
        {
            Assert.Equal(8, SkillTestKit.Resolve("rite_wrong_coloured_round", 7, 0).CooldownS, 9);
            Assert.Equal(4, SkillTestKit.Resolve("rite_wrong_coloured_round", 7, 3).CooldownS, 9);  // Mad: halved
            Assert.Equal(2, SkillTestKit.Resolve("rite_impossible_angle", 5, 2).CooldownS, 9);    // Fractured: -1 s
            Assert.Equal(2, SkillTestKit.Resolve("rite_leap_of_faith", 5, 3).CooldownS, 9);       // Mad: -2 s
            StatCollection st = SkillTestKit.Stats();
            st.AddModifier(new StatModifier("cooldown_recovery_pct", ModifierKind.Flat, 25, "test"));
            Assert.Equal(8, SkillTestKit.Resolve("rite_open_the_eye", 7, 0, st).CooldownS, 9);
        }

        // ---------------------------------------------------------------- Insight tiers

        [Fact]
        public void TornPage_InsightAtFracturedAndMad()
        {
            ResolvedBehaviour lucid = SkillTestKit.Resolve("rite_torn_page", 5, 0).Behaviour("b_page");
            Assert.Equal(1, lucid.Count);
            Assert.Equal(0, lucid.Pierce);
            ResolvedBehaviour unsettled = SkillTestKit.Resolve("rite_torn_page", 5, 1).Behaviour("b_page");
            Assert.Equal(1, unsettled.Count);
            ResolvedBehaviour fractured = SkillTestKit.Resolve("rite_torn_page", 5, 2).Behaviour("b_page");
            Assert.Equal(3, fractured.Count);
            Assert.Equal(15, fractured.SpreadDeg);
            Assert.Equal(0, fractured.Pierce);
            ResolvedBehaviour mad = SkillTestKit.Resolve("rite_torn_page", 5, 3).Behaviour("b_page");
            Assert.Equal(3, mad.Count);
            Assert.Equal(1, mad.Pierce);
        }

        [Fact]
        public void UnquietMind_ShiftsInsightByOne_ButNotAtZero()
        {
            Assert.Equal(0, SkillTestKit.Resolve("rite_torn_page", 7, 0, null, "glyph_of_the_unquiet_mind").InsightLevel);
            SkillInstance unsettled = SkillTestKit.Resolve("rite_torn_page", 7, 1, null, "glyph_of_the_unquiet_mind");
            Assert.Equal(2, unsettled.InsightLevel);
            Assert.Equal(3, unsettled.Behaviour("b_page").Count);
            SkillInstance fractured = SkillTestKit.Resolve("rite_torn_page", 7, 2, null, "glyph_of_the_unquiet_mind");
            Assert.Equal(1, fractured.Behaviour("b_page").Pierce);
            Assert.Equal(3, SkillTestKit.Resolve("rite_torn_page", 7, 3, null, "glyph_of_the_unquiet_mind").InsightLevel);
        }

        [Fact]
        public void OpenTheEye_NinePillarsAtFractured()
        {
            Assert.Equal(6, SkillTestKit.Resolve("rite_open_the_eye", 7, 1).Behaviour("b_eye").Strikes);
            Assert.Equal(9, SkillTestKit.Resolve("rite_open_the_eye", 7, 2).Behaviour("b_eye").Strikes);
            Assert.True(SkillTestKit.Resolve("rite_open_the_eye", 7, 3).HasOp("area_follows"));
        }

        [Fact]
        public void Threnody_ConeWidensAndDreadAtFractured()
        {
            ResolvedBehaviour cone = SkillTestKit.Resolve("rite_unheard_threnody", 11, 0).Behaviour("b_cone");
            Assert.Equal(50, cone.AngleDeg, 9);
            Assert.Equal(8, cone.LengthM, 9);
            SkillInstance f = SkillTestKit.Resolve("rite_unheard_threnody", 11, 2);
            Assert.Equal(75, f.Behaviour("b_cone").AngleDeg, 9);
            Assert.Equal(10, f.Payload("tick").AilmentChancePct[(int)AilmentType.Dread], 9);
            Assert.Equal(15, f.Payload("tick").AilmentChancePct[(int)AilmentType.Shock], 9);
        }

        [Fact]
        public void CoachGun_MadConvertsAndBurns()
        {
            SkillInstance f = SkillTestKit.Resolve("rite_coach_gun_blast", 5, 2);
            Assert.Equal(10, f.Behaviour("b_pellets").Count);
            SkillInstance m = SkillTestKit.Resolve("rite_coach_gun_blast", 5, 3);
            ResolvedPayload p = m.Payload("pellet");
            Assert.Contains(p.Conversions, c => c.From == DamageType.Physical && c.To == DamageType.Fire && c.Pct == 30);
            Assert.Equal(20, p.AilmentChancePct[(int)AilmentType.Burn], 9);
        }

        [Fact]
        public void HipFlask_And_IronVow_DurationInsight()
        {
            Assert.Equal(8, SkillTestKit.Resolve("rite_hip_flask", 13, 0).Behaviour("b_buff").DurationS, 9);
            Assert.Equal(12, SkillTestKit.Resolve("rite_hip_flask", 13, 3).Behaviour("b_buff").DurationS, 9);
            Assert.Equal(12, SkillTestKit.Resolve("rite_iron_vow", 6, 3).Behaviour("b_vow").DurationS, 9);
            ResolvedPayload vow = SkillTestKit.Resolve("rite_iron_vow", 6, 2).Payload("vow");
            Assert.Contains(vow.Status.Mods, m => m.Stat == "sanity_loss_from_eldritch_reduced_pct" && m.Value == 100);
            Assert.Contains(vow.Status.Mods, m => m.Stat == "armour" && m.Kind == ModifierKind.Increased && m.Value == 40);
        }

        [Fact]
        public void UnwrittenName_StatusScalesPerLevel_AndMadAddsLessDamage()
        {
            ResolvedPayload l1 = SkillTestKit.Resolve("rite_unwritten_name", 4, 0).Payload("main");
            Assert.Equal("status_unwritten_name", l1.Status.StatusId);
            Assert.True(l1.Status.IsCurse);
            Assert.Equal(6.6, l1.Status.DurationS, 6);   // 6 + 0.2 x 3
            Assert.Contains(l1.Status.Mods, m => m.Stat == "damage_taken_pct" && m.Value == 23);
            ResolvedPayload l20 = SkillTestKit.Resolve("rite_unwritten_name", 20, 3).Payload("main");
            Assert.Equal(9.8, l20.Status.DurationS, 6);
            Assert.Contains(l20.Status.Mods, m => m.Stat == "damage_taken_pct" && m.Value == 39);
            Assert.Contains(l20.Status.Mods, m => m.Stat == "damage_pct" && m.Kind == ModifierKind.More && m.Value == -15);
        }

        [Fact]
        public void ThresholdWard_WardFromLevelAndMaxWill_FracturedLarger()
        {
            StatCollection st = SkillTestKit.Stats("occult_scholar", 9);
            double maxWill = st.Get("max_will");
            ResolvedPayload w = SkillTestKit.Resolve("rite_threshold_ward", 9, 0, st).Payload("ward");
            double flat = Db.Rites.Get("rite_threshold_ward").LevelTable[8].Payloads.First(p => p.Payload == "ward").WardFlat.Value;
            Assert.Equal(flat + 0.15 * maxWill, w.WardAmount, 6);
            Assert.Equal((flat + 0.15 * maxWill) * 1.5, SkillTestKit.Resolve("rite_threshold_ward", 9, 2, st).Payload("ward").WardAmount, 6);
            Assert.Equal(50, SkillTestKit.Resolve("rite_threshold_ward", 9, 3, st).Payload("nova").AilmentChancePct[(int)AilmentType.Dread], 9);
        }

        [Fact]
        public void Inkborn_MinionCountByLevel_AndObedience()
        {
            Assert.Equal(2, SkillTestKit.Resolve("rite_inkborn_servitors", 6).Behaviour("b_summon").Count);
            Assert.Equal(3, SkillTestKit.Resolve("rite_inkborn_servitors", 10).Behaviour("b_summon").Count);
            Assert.Equal(4, SkillTestKit.Resolve("rite_inkborn_servitors", 20).Behaviour("b_summon").Count);
            SkillInstance ob = SkillTestKit.Resolve("rite_inkborn_servitors", 6, 0, null, "glyph_of_obedience");
            Assert.Equal(3, ob.Behaviour("b_summon").Count);
            Assert.Equal(Db.Rites.Get("rite_inkborn_servitors").LevelTable[5].MinionLife.Value * 1.2, ob.Behaviour("b_summon").SummonLife, 6);
            SkillInstance f = SkillTestKit.Resolve("rite_inkborn_servitors", 6, 2);
            Assert.Equal(1.3, f.Payload("minion_hit").MoreMultiplier, 9);
            Assert.Equal(15, f.Payload("minion_hit").AilmentChancePct[(int)AilmentType.Dread], 9);
        }

        // ---------------------------------------------------------------- Glyph mods

        [Fact]
        public void WideCircle_ScalesRadiusBySqrt_NarrowWayShrinks()
        {
            Assert.Equal(2.5, SkillTestKit.Resolve("rite_brine_sigil", 2).Behaviour("b_sigil").RadiusM, 9);
            Assert.Equal(2.5 * Math.Sqrt(1.3), SkillTestKit.Resolve("rite_brine_sigil", 2, 0, null, "glyph_of_the_wide_circle").Behaviour("b_sigil").RadiusM, 9);
            Assert.Equal(2.5 * Math.Sqrt(0.75), SkillTestKit.Resolve("rite_brine_sigil", 2, 0, null, "glyph_of_the_narrow_way").Behaviour("b_sigil").RadiusM, 9);
            // Undertow Fractured: +1.5 m after area scaling
            Assert.Equal(4 * Math.Sqrt(1.3) + 1.5, SkillTestKit.Resolve("rite_call_the_undertow", 7, 2, null, "glyph_of_the_wide_circle").Behaviour("b_grasp").RadiusM, 9);
        }

        [Fact]
        public void Passage_AndMany_OnProjectiles()
        {
            ResolvedBehaviour b = SkillTestKit.Resolve("rite_snap_shot", 1, 0, null, "glyph_of_passage", "glyph_of_the_many").Behaviour("b_shot");
            Assert.Equal(3, b.Count);
            Assert.Equal(2, b.Pierce);
            Assert.Equal(90 * 1.2, b.SpeedMps, 9);
            Assert.Equal(30, b.SpreadDeg, 9);   // extra copies fan 15 degrees apart
            // infinite pierce stays infinite
            Assert.Equal(-1, SkillTestKit.Resolve("rite_relic_hurl", 2, 0, null, "glyph_of_passage").Behaviour("b_relic").Pierce);
        }

        [Fact]
        public void Hue_AddsEldritchTag_ConversionAndDread()
        {
            SkillInstance inst = SkillTestKit.Resolve("rite_snap_shot", 5, 0, null, "glyph_of_the_hue");
            Assert.True(inst.Tags.Satisfies(SkillTags.Eldritch));
            ResolvedPayload p = inst.Payload("main");
            Assert.Contains(p.Conversions, c => c.From == DamageType.Physical && c.To == DamageType.Eldritch && c.Pct == 50);
            Assert.Equal(20, p.AilmentChancePct[(int)AilmentType.Dread], 9);
            Assert.Equal(10, p.AilmentChancePct[(int)AilmentType.Bleed], 9);
        }

        [Fact]
        public void Lingering_ExtendsDurations()
        {
            Assert.Equal(5 * 1.4, SkillTestKit.Resolve("rite_colour_blight", 13, 0, null, "glyph_of_lingering").Behaviour("b_blight").DurationS, 9);
            Assert.Equal(8 * 1.4, SkillTestKit.Resolve("rite_hip_flask", 13, 0, null, "glyph_of_lingering").Behaviour("b_buff").DurationS, 9);
        }
    }
}
