using System;
using System.Collections.Generic;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Skills
{
    /// <summary>Inputs for <see cref="SkillResolver.Resolve"/>.</summary>
    public struct SkillResolveInput
    {
        /// <summary>The Rite.</summary>
        public RiteDef Rite;
        /// <summary>Rite level 1–20.</summary>
        public int Level;
        /// <summary>Active Glyphs (already filtered for fit and duplicates), or null.</summary>
        public IReadOnlyList<GlyphDef> Glyphs;
        /// <summary>Insight level of the user's sanity state (0–3; 0 in Breakdown and Shattered, and for enemies).</summary>
        public int StateInsightLevel;
        /// <summary>The user's stat sheet (speed, area, duration, cost stats), or null for none (tests, enemy reuse without stats).</summary>
        public StatCollection Stats;
        /// <summary>Combo step (1-based) for combo Rites; 0 = first step.</summary>
        public int ComboStep;
    }

    /// <summary>
    /// Builds a <see cref="SkillInstance"/> from a Rite definition in SKILLS 5.3 order: (1) base definition,
    /// (2) <c>level_table</c> row, (3) Glyph mods, (4) active Insight mods, (5) character stats that act on the skill
    /// itself (use speed, area, duration, projectile speed/count, costs, cooldown recovery). Character damage stats
    /// are applied later by the damage pipeline. Stateless and deterministic.
    /// </summary>
    public sealed class SkillResolver
    {
        private readonly GameDatabase _db;

        /// <summary>Creates a resolver over the game data.</summary>
        public SkillResolver(GameDatabase db)
        {
            _db = db ?? throw new ArgumentNullException(nameof(db));
        }

        /// <summary>Insight op ids the resolver folds into numbers or that behaviour handlers read from <see cref="SkillInstance.Ops"/>.</summary>
        public static readonly IReadOnlyCollection<string> KnownBespokeOps = new HashSet<string>(StringComparer.Ordinal)
        {
            // folded into the resolved numbers / spawns here or in SkillRuntime
            "convert", "gain_as_extra", "ailment_add", "ailment_chance_add", "angle_deg_set", "hit_radius_set_m",
            "chain_radius_m", "on_end_spawn", "on_end_spawn_delayed", "add_payload", "extra_area_at", "self_buff",
            "status_add", "ward_more_pct", "nova_ailment_add", "minion_more_damage_pct", "minion_ailment_add",
            "combo_step_spawn", "combo_step_ailment", "combo_step_heal_pct_max_life", "every_nth", "channel_ramp",
            "lob_offset_m", "guaranteed_stagger", "stun_s", "pull", "on_trigger_spawn", "on_kill_reset_cooldown",
            // passed through in SkillInstance.Ops for the behaviour layer (engine-side targeting/movement)
            "area_follows", "direct_target_chance_pct", "chain_detonate_radius_m", "chain_more_damage_pct",
            "ground_effect_seek_mps", "mark_jump_on_death_radius_m", "minion_on_death_area", "on_kill_spawn",
            "on_kill_spread_radius_m", "on_return_hit_pull_m",
        };

        /// <summary>Resolves a Rite. Throws when the level row or a referenced payload is missing.</summary>
        public SkillInstance Resolve(in SkillResolveInput input)
        {
            RiteDef rite = input.Rite ?? throw new ArgumentNullException(nameof(input.Rite));
            int level = Math.Max(1, Math.Min(input.Level, rite.LevelTable.Count));
            RiteLevelRow row = rite.LevelTable[level - 1];
            if (row.Level != level) throw new InvalidOperationException(rite.Id + ": level_table row " + (level - 1) + " is level " + row.Level);
            StatCollection st = input.Stats;

            var inst = new SkillInstance { Rite = rite, Level = level };
            if (input.Glyphs != null) inst.Glyphs.AddRange(input.Glyphs);
            inst.Tags = RiteRules.EffectiveTags(rite, inst.Glyphs);

            // (3) Glyph mods
            double costMult = 1.0;
            foreach (GlyphDef g in inst.Glyphs)
            {
                costMult *= g.CostMultPct / 100.0;
                foreach (GlyphMod m in g.Mods)
                {
                    inst.Ops.Add(new ActiveOp(m.Op, m.Value, null, m.Params, "glyph:" + g.Id));
                    if (m.Value.HasValue) inst.Local.Add(m.Op, m.Value.Value);
                }
            }

            // (4) Insight: tiers active at insight_level >= min; Unquiet Mind adds only when insight is already > 0
            int insight = Math.Max(0, input.StateInsightLevel);
            if (insight > 0) insight += (int)inst.Local.Get("insight_level_add");
            inst.InsightLevel = Math.Min(3, insight);
            foreach (RiteInsight tier in rite.Insight)
            {
                if (inst.InsightLevel < tier.InsightLevelMin) continue;
                inst.ActiveInsightTier = Math.Max(inst.ActiveInsightTier, tier.InsightLevelMin);
                foreach (RiteInsightMod m in tier.Mods)
                {
                    inst.Ops.Add(new ActiveOp(m.Op, m.Value, m.Ref, m.Params, "insight:" + tier.InsightLevelMin, m.Mods));
                    if (m.Value.HasValue && _db.Stats.Contains(m.Op)) inst.Local.Add(m.Op, m.Value.Value);
                }
            }

            // combo step
            RiteUseCombo combo = null;
            if (rite.Use.Combo != null && rite.Use.Combo.Count > 0)
            {
                int step = input.ComboStep <= 0 ? 1 : Math.Min(input.ComboStep, rite.Use.Combo.Count);
                combo = rite.Use.Combo[step - 1];
                inst.Combo = combo;
                inst.ComboStep = step;
                inst.ComboWeaponDamageMult = combo.WeaponDamagePctMult;
            }

            // (5) character stats acting on the skill
            SkillTags tags = inst.Tags;
            double Stat(string id) => st != null ? st.Get(id, tags) : 0.0;

            // costs
            inst.WillCost = RoundCost((row.CostWill ?? rite.Use.CostWill) * costMult * (1 + Stat("will_cost_pct") / 100.0));
            double perS = row.CostWillPerS ?? rite.Use.CostWillPerS ?? 0;
            inst.WillCostPerSecond = perS > 0 ? RoundCost(perS * costMult * (1 + Stat("will_cost_pct") / 100.0)) : 0;
            double sanityBase = rite.Use.CostSanity > 0 ? rite.Use.CostSanity * (1 + Stat("sanity_cost_pct") / 100.0) : 0;
            bool isChannel = HasBehaviour(rite, "channel");
            if (isChannel) { inst.SanityCost = sanityBase; inst.SanityCostPerSecond = inst.Local.Get("sanity_cost_add"); }
            else inst.SanityCost = sanityBase + inst.Local.Get("sanity_cost_add");

            // cooldown: (base + add) x more / (1 + recovery)
            double cd = rite.Use.CooldownS;
            if (cd > 0 || inst.Local.Get("cooldown_add_s") > 0)
            {
                cd = (cd + inst.Local.Get("cooldown_add_s")) * inst.Local.Multiplier("cooldown_more_pct");
                cd /= 1 + Stat("cooldown_recovery_pct") / 100.0;
            }
            inst.CooldownS = Math.Max(0, cd);

            // use time
            inst.BaseUseTimeS = combo != null ? combo.UseTimeS : rite.Use.UseTimeS;
            double speedPct = rite.Use.Type == "attack" ? Stat("attack_speed_pct") : rite.Use.Type == "spell" ? Stat("cast_speed_pct") : 0;
            double div = Math.Max(0.05, (1 + speedPct / 100.0) * inst.Local.Multiplier("use_speed_more_pct") * (1 + Stat("action_speed_pct") / 100.0));
            inst.UseTimeS = inst.BaseUseTimeS / div;
            inst.AnimSpeed = div;

            inst.RoundsPerUse = (int)Math.Round(rite.Use.RoundsPerUse ?? 0);
            inst.RoundsPerTick = (int)Math.Round(rite.Use.RoundsPerTick ?? 0);

            // durations, area
            double durPctBase = inst.Local.Get("duration_pct") + Stat("skill_duration_pct");
            double durAdd = inst.Local.Get("duration_add_s");
            double areaPct = inst.Local.Get("area_pct") + Stat("area_of_effect_pct");
            double areaFactor = Math.Sqrt(Math.Max(0.0, 1 + areaPct / 100.0));
            inst.AreaFactor = areaFactor;
            inst.DurationPct = durPctBase;
            inst.DurationAddS = durAdd;

            // payloads (level row + Insight)
            foreach (RitePayload pd in rite.Payloads)
                inst.Payloads[pd.Id] = ResolvePayload(rite, pd, row, level, inst, combo, st, durPctBase, durAdd);
            ApplyPayloadOps(rite, inst, durPctBase, durAdd);

            // behaviours
            foreach (RiteBehaviour bd in rite.Behaviours)
                inst.Behaviours.Add(ResolveBehaviour(rite, bd, row, level, inst, st, areaFactor, durPctBase, durAdd));

            return inst;
        }

        // ------------------------------------------------------------------ payloads

        private ResolvedPayload ResolvePayload(RiteDef rite, RitePayload pd, RiteLevelRow row, int level, SkillInstance inst,
            RiteUseCombo combo, StatCollection st, double durPct, double durAdd)
        {
            var p = new ResolvedPayload { Def = pd, Id = pd.Id, Kind = SkillIds.ParsePayloadKind(pd.Kind) };
            RitePayload src = pd;
            if (!string.IsNullOrEmpty(pd.ScaleOf))
            {
                src = FindPayload(rite, pd.ScaleOf);
                p.MoreMultiplier *= 1 + (pd.DamageMorePct ?? 0) / 100.0;
            }
            RiteLevelPayload lp = FindRowPayload(row, src.Id);

            List<DamageRange> dmg = lp != null && lp.Damage.Count > 0 ? lp.Damage : src.Damage;
            ToRange(dmg, out p.DamageMin, out p.DamageMax);
            List<DamageRange> dot = lp != null && lp.DotPerS.Count > 0 ? lp.DotPerS : src.DotPerS;
            ToRange(dot, out p.DotPerSecond, out _);

            if (p.Kind == PayloadKind.Attack || src.WeaponDamagePct.HasValue)
            {
                double pct = lp?.WeaponDamagePct ?? (src.WeaponDamagePct ?? 0) + (src.WeaponDamagePctPerLevel ?? 0) * (level - 1);
                p.WeaponDamagePct = pct;
            }
            if (src.WeaponDamageConvert != null)
                p.WeaponConversion = new DamageConversion(DamageType.Physical, GameIds.ParseDamageType(src.WeaponDamageConvert.To), src.WeaponDamageConvert.Pct);

            foreach (RitePayloadAilment a in src.Ailments)
                p.AilmentChancePct[(int)GameIds.ParseAilment(a.Ailment)] += a.ChancePct;

            double stagger = src.StaggerPct ?? 0;
            stagger *= inst.Local.Multiplier("stagger_more_pct");
            if (combo != null && combo.StaggerMorePct.HasValue) stagger *= 1 + combo.StaggerMorePct.Value / 100.0;
            p.StaggerPct = stagger;
            p.KnockbackM = src.KnockbackM ?? 0;
            p.Knockup = src.Knockup ?? false;
            if (pd.Pull != null) p.PullM = pd.Pull.DistanceM;
            p.ImpactRadiusM = pd.AreaRadiusM ?? 0;

            // Ward
            if (p.Kind == PayloadKind.Ward)
            {
                double flat = lp?.WardFlat ?? pd.WardFlat ?? 0;
                double pctWill = lp?.WardPctOfMaxWill ?? pd.WardPctOfMaxWill ?? 0;
                double maxWill = st != null ? st.Get("max_will") : 0;
                p.WardAmount = flat + pctWill / 100.0 * maxWill;
            }
            if (pd.OnUse != null) p.SanityRestoreOnUse = pd.OnUse.RestoreSanity;

            // Statuses
            if (pd.Status != null)
            {
                RitePayloadStatus s = pd.Status;
                var app = new StatusApplication
                {
                    StatusId = s.Status, RiteId = rite.Id, Hostile = true,
                    IsCurse = HasTag(rite, "curse"),
                    DurationS = ScaleDuration(s.DurationS, durPct, durAdd),
                    MaxTargets = (int)(s.MaxMarked ?? 0),
                };
                foreach (StatMod m in s.Mods) app.Mods.Add(StatModifier.FromData(m, s.Status, level - 1));
                foreach (StatMod m in s.SubstituteMods) app.SubstituteMods.Add(StatModifier.FromData(m, s.Status, level - 1));
                if (s.OnDeath != null)
                {
                    app.OnDeathWillRefund = inst.WillCost * s.OnDeath.RefundWillPctOfCost / 100.0;
                    app.OnDeathSanityRestore = s.OnDeath.RestoreSanity;
                }
                p.Status = app;
            }
            else if (pd.StatusMods.Count > 0 || p.Kind == PayloadKind.Ward)
            {
                RiteBehaviour owner = StatusBehaviourFor(rite, pd.Id);
                if (owner != null)
                {
                    double baseDur = owner.DurationS ?? 0;
                    if (owner.DurationPerLevelS.HasValue) baseDur = row.DurationS ?? baseDur + owner.DurationPerLevelS.Value * (level - 1);
                    double pctForType = durPct + (owner.Type == "curse" && st != null ? st.Get("curse_duration_pct") : 0);
                    var app = new StatusApplication
                    {
                        StatusId = owner.Status, RiteId = rite.Id, Hostile = owner.Type == "curse",
                        IsCurse = owner.Type == "curse",
                        DurationS = ScaleDuration(baseDur, pctForType, durAdd),
                        WardAmount = p.WardAmount, Affects = pd.Affects,
                    };
                    foreach (StatMod m in pd.StatusMods) app.Mods.Add(StatModifier.FromData(m, owner.Status, level - 1));
                    p.Status = app;
                }
            }
            if (pd.TauntS.HasValue)
            {
                p.Status = p.Status ?? new StatusApplication { StatusId = rite.Id + ".taunt", RiteId = rite.Id, Hostile = true, DurationS = pd.TauntS.Value, Affects = pd.Affects };
                p.Status.TauntS = pd.TauntS.Value;
            }
            return p;
        }

        private void ApplyPayloadOps(RiteDef rite, SkillInstance inst, double durPct, double durAdd)
        {
            foreach (ActiveOp op in inst.Ops)
            {
                switch (op.Op)
                {
                    case "convert":
                    case "gain_as_extra":
                    {
                        var c = new DamageConversion(GameIds.ParseDamageType(op.ParamText("from")), GameIds.ParseDamageType(op.ParamText("to")), op.Param("pct"));
                        foreach (ResolvedPayload p in inst.Payloads.Values)
                            if (Damaging(p)) (op.Op == "convert" ? p.Conversions : p.GainAsExtra).Add(c);
                        break;
                    }
                    case "ailment_add":
                    case "ailment_chance_add":
                        foreach (ResolvedPayload p in inst.Payloads.Values)
                            if (Damaging(p) || p.PullM > 0) AddAilments(p, op);
                        break;
                    case "minion_ailment_add":
                        foreach (ResolvedPayload p in inst.Payloads.Values) if (p.Kind == PayloadKind.Minion) AddAilments(p, op);
                        break;
                    case "minion_more_damage_pct":
                        foreach (ResolvedPayload p in inst.Payloads.Values) if (p.Kind == PayloadKind.Minion) p.MoreMultiplier *= 1 + (op.Value ?? 0) / 100.0;
                        break;
                    case "nova_ailment_add":
                        foreach (RiteBehaviour b in rite.Behaviours)
                            if (b.Trigger == "on_buff_broken" && inst.Payload(b.Payload) != null) AddAilments(inst.Payload(b.Payload), op);
                        break;
                    case "ward_more_pct":
                        foreach (ResolvedPayload p in inst.Payloads.Values)
                            if (p.Kind == PayloadKind.Ward)
                            {
                                p.WardAmount *= 1 + (op.Value ?? 0) / 100.0;
                                if (p.Status != null) p.Status.WardAmount = p.WardAmount;
                            }
                        break;
                    case "guaranteed_stagger":
                        foreach (ResolvedPayload p in inst.Payloads.Values) if (Damaging(p)) p.GuaranteedStaggerNonBoss = true;
                        break;
                    case "stun_s":
                        foreach (ResolvedPayload p in inst.Payloads.Values)
                        {
                            if (p.Status != null) p.Status.StunS = op.Value ?? 0;
                            p.StunS = op.Value ?? 0;
                        }
                        break;
                    case "pull":
                        foreach (RiteBehaviour b in rite.Behaviours)
                            if (b.Type == "ground_effect" && inst.Payload(b.Payload) != null) inst.Payload(b.Payload).PullM = op.Param("distance_m", op.Value ?? 0);
                        break;
                    case "status_add":
                        ApplyStatusAdd(rite, inst, op, durPct, durAdd);
                        break;
                    case "combo_step_ailment":
                        if (inst.ComboStep == (int)op.Param("step"))
                            foreach (ResolvedPayload p in inst.Payloads.Values) if (Damaging(p)) AddAilments(p, op);
                        break;
                    case "combo_step_heal_pct_max_life":
                        if (inst.ComboStep == (int)op.Param("step"))
                            foreach (ResolvedPayload p in inst.Payloads.Values) if (Damaging(p)) p.LifeOnHitPctOfMax += op.Param("pct");
                        break;
                }
            }
            // Glyph conversion to eldritch (after the Rite's own conversions)
            double toEld = inst.Local.Get("convert_to_eldritch_pct");
            if (toEld > 0)
                foreach (ResolvedPayload p in inst.Payloads.Values)
                    if (Damaging(p))
                        foreach (DamageType t in new[] { DamageType.Physical, DamageType.Lightning, DamageType.Cold, DamageType.Fire })
                            p.Conversions.Add(new DamageConversion(t, DamageType.Eldritch, toEld));
        }

        private static void ApplyStatusAdd(RiteDef rite, SkillInstance inst, ActiveOp op, double durPct, double durAdd)
        {
            ResolvedPayload target = null;
            foreach (RitePayload pd in rite.Payloads)
            {
                ResolvedPayload p = inst.Payloads[pd.Id];
                if (p.Status != null && p.Status.StatusId.StartsWith("status_", StringComparison.Ordinal)) { target = p; break; }
            }
            string permanent = op.ParamText("permanent_ailment");
            if (target != null)
            {
                foreach (StatMod m in op.Mods) target.Status.Mods.Add(StatModifier.FromData(m, target.Status.StatusId, inst.Level - 1));
                if (permanent != null) target.Status.PermanentAilment = permanent;
                return;
            }
            // No status on the Rite: an on-hit status on every damaging payload (Driftwood Saint's slow)
            string id = rite.Id + ".insight_status";
            foreach (ResolvedPayload p in inst.Payloads.Values)
            {
                if (!Damaging(p)) continue;
                var app = new StatusApplication { StatusId = id, RiteId = rite.Id, Hostile = true, DurationS = ScaleDuration(op.Param("duration_s", 1), durPct, durAdd), PermanentAilment = permanent };
                foreach (StatMod m in op.Mods) app.Mods.Add(StatModifier.FromData(m, id, inst.Level - 1));
                p.Status = app;
            }
        }

        // ------------------------------------------------------------------ behaviours

        private ResolvedBehaviour ResolveBehaviour(RiteDef rite, RiteBehaviour bd, RiteLevelRow row, int level, SkillInstance inst,
            StatCollection st, double areaFactor, double durPct, double durAdd)
        {
            SkillTags tags = inst.Tags;
            double Stat(string id) => st != null ? st.Get(id, tags) : 0.0;
            SkillLocalStats L = inst.Local;
            var b = new ResolvedBehaviour
            {
                Def = bd, Id = bd.Id, Type = SkillIds.ParseBehaviour(bd.Type), PayloadId = bd.Payload, Anchor = bd.Anchor, Shape = bd.Shape,
                TickS = bd.TickS ?? 0, DelayS = bd.DelayS ?? 0,
            };

            // counts
            b.Count = (int)Math.Round(bd.Count ?? 1);
            if (b.Type == BehaviourType.Projectile)
                b.Count += (int)L.Get("projectile_count_add") + (int)Math.Round(Stat("projectile_count"));
            if (b.Type == BehaviourType.Summon)
                b.Count = (int)Math.Round(row.MinionCount ?? bd.Count ?? 1) + (int)L.Get("max_instances_add") + (int)Math.Round(Stat("minion_count"));
            if (b.Count < 1) b.Count = 1;

            // projectiles
            b.SpeedMps = (bd.SpeedMps ?? 0) * (1 + (L.Get("projectile_speed_pct") + Stat("projectile_speed_pct")) / 100.0);
            double? spreadSet = L.GetSet("spread_deg_set");
            b.SpreadDeg = spreadSet ?? bd.SpreadDeg ?? 0;
            if (b.Type == BehaviourType.Projectile && b.Count > 1 && b.SpreadDeg <= 0 && bd.Subtype != "lobbed")
                b.SpreadDeg = 15.0 * (b.Count - 1);
            int pierce = (int)Math.Round(bd.Pierce ?? 0);
            b.Pierce = pierce < 0 ? -1 : pierce + (int)L.Get("pierce_add");
            b.Chain = (int)Math.Round(bd.Chain ?? 0) + (int)L.Get("chain_add");
            ActiveOp chainR = inst.Op("chain_radius_m");
            b.ChainRadiusM = chainR?.Value ?? 0;
            ActiveOp hitR = inst.Op("hit_radius_set_m");
            b.HitRadiusM = hitR?.Value ?? bd.HitRadiusM ?? 0;
            if (bd.Subtype == "lobbed" && b.Count > 1)
                b.LobOffsetM = inst.Op("lob_offset_m")?.Value ?? 2.5;

            // range
            double range = bd.MaxRangeM ?? bd.RangeM ?? bd.MaxDistanceM ?? 0;
            b.RangeM = range > 0 ? range + L.Get("range_add_m") : 0;

            // area
            double radius = bd.RadiusM ?? bd.BlastRadiusM ?? bd.PulseRadiusM ?? 0;
            b.RadiusM = radius > 0 ? radius * areaFactor + L.Get("radius_add_m") : 0;
            b.StrikeRadiusM = (bd.StrikeRadiusM ?? 0) * areaFactor;
            b.LengthM = (bd.LengthM ?? 0) * areaFactor;
            double? angleSet = inst.Op("angle_deg_set")?.Value;
            if (bd.AngleDeg.HasValue) b.AngleDeg = angleSet ?? Math.Min(180.0, bd.AngleDeg.Value * areaFactor);
            else b.AngleDeg = bd.ArcDeg ?? 0;

            // duration
            double baseDur = bd.DurationS ?? 0;
            if (bd.DurationPerLevelS.HasValue) baseDur = row.DurationS ?? baseDur + bd.DurationPerLevelS.Value * (level - 1);
            double pct = durPct + (b.Type == BehaviourType.Curse && st != null ? st.Get("curse_duration_pct") : 0);
            b.DurationS = ScaleDuration(baseDur, pct, durAdd);

            // instances, strikes
            int maxInst = (int)Math.Round(bd.MaxInstances ?? 0);
            if (maxInst > 0) maxInst += (int)L.Get("max_instances_add");
            b.MaxInstances = maxInst;
            b.Strikes = bd.Strikes.HasValue ? (int)Math.Round(bd.Strikes.Value) + (int)L.Get("strikes_add") : 0;

            // timing inside the animation scales with use speed
            double at = bd.HitAtS ?? bd.FireAtS ?? 0;
            b.HitAtS = at / Math.Max(1e-6, inst.AnimSpeed);

            // summons and totems
            double lifePct = L.Get("summoned_life_pct") + Stat("minion_life_pct");
            if (b.Type == BehaviourType.Summon)
                b.SummonLife = (row.MinionLife ?? rite.Minion?.Life ?? 0) * (1 + lifePct / 100.0);
            else if (b.Type == BehaviourType.Totem)
                b.SummonLife = (bd.LifePctOfOwnerMax ?? 0) / 100.0 * (st != null ? st.Get("max_life") : 0) * (1 + L.Get("summoned_life_pct") / 100.0);
            return b;
        }

        // ------------------------------------------------------------------ helpers

        /// <summary>Rounds a cost to the nearest whole (half away from zero).</summary>
        public static double RoundCost(double v) => Math.Round(v, MidpointRounding.AwayFromZero);

        /// <summary>base × (1 + pct/100) + add, or 0 when base is 0.</summary>
        public static double ScaleDuration(double baseDur, double pct, double add) =>
            baseDur > 0 ? baseDur * (1 + pct / 100.0) + add : 0;

        private static bool Damaging(ResolvedPayload p) =>
            p.DamageMax.Total > 0 || p.DotPerSecond.Total > 0 || p.WeaponDamagePct > 0;

        private static void AddAilments(ResolvedPayload p, ActiveOp op)
        {
            if (op.Params == null) return;
            foreach (var kv in op.Params)
            {
                if (kv.Key == "step" || kv.Key == "pct") continue;
                if (kv.Value.Type != Newtonsoft.Json.Linq.JTokenType.Integer && kv.Value.Type != Newtonsoft.Json.Linq.JTokenType.Float) continue;
                p.AilmentChancePct[(int)GameIds.ParseAilment(kv.Key)] += (double)kv.Value;
            }
        }

        private static void ToRange(List<DamageRange> list, out DamageByType min, out DamageByType max)
        {
            min = new DamageByType();
            max = new DamageByType();
            if (list == null) return;
            foreach (DamageRange r in list)
            {
                DamageType t = GameIds.ParseDamageType(r.Type);
                min[t] += r.Min;
                max[t] += r.Max;
            }
        }

        private static RitePayload FindPayload(RiteDef rite, string id)
        {
            foreach (RitePayload p in rite.Payloads) if (p.Id == id) return p;
            throw new KeyNotFoundException(rite.Id + ": payload '" + id + "' not found");
        }

        private static RiteLevelPayload FindRowPayload(RiteLevelRow row, string id)
        {
            foreach (RiteLevelPayload p in row.Payloads) if (p.Payload == id) return p;
            return null;
        }

        private static RiteBehaviour StatusBehaviourFor(RiteDef rite, string payloadId)
        {
            foreach (RiteBehaviour b in rite.Behaviours)
                if (b.Status != null && (b.Payload == payloadId || b.Payload == null)) return b;
            return null;
        }

        private static bool HasBehaviour(RiteDef rite, string type)
        {
            foreach (RiteBehaviour b in rite.Behaviours) if (b.Type == type) return true;
            return false;
        }

        private static bool HasTag(RiteDef rite, string tag)
        {
            foreach (string t in rite.Tags) if (t == tag) return true;
            return false;
        }
    }
}
