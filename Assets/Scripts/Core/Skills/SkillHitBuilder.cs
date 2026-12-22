using System;
using System.Collections.Generic;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Skills
{
    /// <summary>
    /// Everything needed to turn one delivery of a payload (a projectile impact, an area resolving, a channel tick,
    /// a ground-effect tick) into a <see cref="Hit"/>: damage ranges, weapon snapshot, conversions, skill-local
    /// "more" multiplier, ailment chances, stagger and on-hit extras. Produced by <see cref="SkillRuntime"/> inside
    /// <see cref="SpawnRequest.Hit"/>; turned into a <see cref="Hit"/> by <see cref="SkillHitBuilder.Build"/> when the
    /// presentation layer reports contact. Plain data; <see cref="Clone"/> before changing a shared one.
    /// </summary>
    public sealed class HitTemplate
    {
        /// <summary>Rite id (the hit's source id).</summary>
        public string RiteId;
        /// <summary>Payload id.</summary>
        public string PayloadId;
        /// <summary>Payload kind.</summary>
        public PayloadKind Kind;
        /// <summary>Tags of the hit query (Rite tags, plus <c>dot</c> for DoT, <c>minion</c> for minion hits).</summary>
        public SkillTags Tags;
        /// <summary>Spell/base/minion damage range, or an attack's added damage range.</summary>
        public DamageByType DamageMin;
        /// <summary>Upper end of <see cref="DamageMin"/>.</summary>
        public DamageByType DamageMax;
        /// <summary>Attacks: the weapon used (null = no weapon component).</summary>
        public WeaponProfile Weapon;
        /// <summary>Attacks: weapon damage effectiveness (weapon_damage_pct/100, combo multiplier included); 1 for others.</summary>
        public double DamageEffectiveness = 1.0;
        /// <summary>Attacks: weapon damage conversion applied to the weapon portion only (all types to <see cref="DamageConversion.To"/>), or null.</summary>
        public DamageConversion? WeaponConversion;
        /// <summary>Conversions on base damage: Rite's own, then Glyph, then Inscribed (summed per source type, capped at 100 %).</summary>
        public List<DamageConversion> Conversions = new List<DamageConversion>();
        /// <summary>Gain-as-extra entries, applied after conversion.</summary>
        public List<DamageConversion> GainAsExtra = new List<DamageConversion>();
        /// <summary>Product of every skill-local "more" multiplier for this delivery (Glyphs, Insight, scale_of, echo, Inscribed).</summary>
        public double MoreMultiplier = 1.0;
        /// <summary>Flat ailment chances (%), indexed by <see cref="AilmentType"/>.</summary>
        public double[] AilmentChancePct = new double[6];
        /// <summary>Base crit chance (%): weapon crit for attacks, constants default (5) otherwise.</summary>
        public double BaseCritChancePct = 5;
        /// <summary>Crit constraint (Dead Man's Hand).</summary>
        public CritPolicy Crit;
        /// <summary>Stagger build-up as % of hit damage.</summary>
        public double StaggerPct;
        /// <summary>Knockback (m).</summary>
        public double KnockbackM;
        /// <summary>Extra hit stop of the combo step (s).</summary>
        public double HitStopAddS;
        /// <summary>Screen shake preset of the combo step, or null.</summary>
        public string HitShake;
        /// <summary>Knock-up.</summary>
        public bool Knockup;
        /// <summary>Stun (s), 0 if none.</summary>
        public double StunS;
        /// <summary>Always staggers non-boss enemies.</summary>
        public bool GuaranteedStaggerNonBoss;
        /// <summary>Pull toward the effect centre (m), 0 if none.</summary>
        public double PullM;
        /// <summary>Status to apply to each target hit, or null.</summary>
        public StatusApplication OnHitStatus;
        /// <summary>Heal the user by this % of maximum Life per hit, 0 if none.</summary>
        public double LifeOnHitPctOfMax;
        /// <summary>Explosion radius at impact (m), 0 if none.</summary>
        public double ImpactRadiusM;
        /// <summary>DoT payloads: damage per second per type (use <see cref="SkillHitBuilder.DotTick"/>).</summary>
        public DamageByType DotPerSecond;
        /// <summary>True for DoT deliveries (ground effects): no hit is built, ticks go to <see cref="IDamagePipeline.ResolveDot"/>.</summary>
        public bool IsDot;
        /// <summary>Conditional stat modifiers that come with the hit (Salt-Cut <c>damage_vs_hue_touched_pct</c>); the combat layer applies them when their condition holds.</summary>
        public List<StatModifier> ConditionalMods = new List<StatModifier>();
        /// <summary>This hit is an Inscribed round (Gunfighter).</summary>
        public bool Inscribed;

        /// <summary>A copy with its own lists and arrays.</summary>
        public HitTemplate Clone()
        {
            var c = (HitTemplate)MemberwiseClone();
            c.Conversions = new List<DamageConversion>(Conversions);
            c.GainAsExtra = new List<DamageConversion>(GainAsExtra);
            c.AilmentChancePct = (double[])AilmentChancePct.Clone();
            c.ConditionalMods = new List<StatModifier>(ConditionalMods);
            c.OnHitStatus = OnHitStatus?.Clone();
            return c;
        }
    }

    /// <summary>
    /// Turns a <see cref="HitTemplate"/> into a <see cref="Hit"/> through <see cref="IDamagePipeline.BuildHit(IDamageSource, DamageByType, double, SkillTags, double)"/>
    /// (MECHANICS 2.2). Skills own step 1 (base roll) and step 2 (conversion) for Rite hits; the pipeline owns added
    /// damage, increased, more (character), and crit.
    /// </summary>
    /// <remarks>
    /// Contract with the pipeline (Gameplay): <c>baseDamage</c> passed to <c>BuildHit</c> is the final step-1/2 base
    /// (for attacks: weapon roll × effectiveness + the Rite's added damage, already converted), marked with
    /// <see cref="HitSpec.BasePrepared"/> so the pipeline neither scales nor converts it again;
    /// <c>damageEffectiveness</c> then only scales step 3 (gear added damage). Conversion here includes the
    /// character's <c>physical_to_eldritch_pct</c> (Hymn from Below) with the single 100 % cap.
    /// Skill-local "more" multipliers are applied to the pipeline's output (equivalent to step 5, before crit is
    /// irrelevant because both multiply). Crit policy: <see cref="CritPolicy.Always"/> passes a base crit of
    /// +1000 % and <see cref="CritPolicy.Never"/> −1000 %, relying on the 0–100 clamp of MECHANICS 2.2 step 6.
    /// </remarks>
    public sealed class SkillHitBuilder
    {
        /// <summary>Base crit passed to force a crit.</summary>
        public const double ForceCritBase = 1000;
        /// <summary>Base crit passed to forbid a crit.</summary>
        public const double ForbidCritBase = -1000;

        /// <summary>When true (default) the character's <c>physical_to_eldritch_pct</c> is folded into the Rite's conversion.</summary>
        public bool IncludeCharacterConversion { get; set; } = true;

        /// <summary>Rolls the template and builds a hit through the pipeline.</summary>
        /// <remarks><paramref name="target"/> lets <c>target_*</c> conditions and damage against Unseen apply; may be null.</remarks>
        public Hit Build(HitTemplate t, IDamageSource source, IDamagePipeline pipeline, IRandom rng, IDamageable target = null)
        {
            if (t == null) throw new ArgumentNullException(nameof(t));
            if (pipeline == null) throw new ArgumentNullException(nameof(pipeline));
            DamageByType baseDamage = RollBase(t, source?.SourceStats, rng);
            double baseCrit = t.Crit == CritPolicy.Always ? ForceCritBase : t.Crit == CritPolicy.Never ? ForbidCritBase : t.BaseCritChancePct;
            double eff = t.Kind == PayloadKind.Attack ? t.DamageEffectiveness : 1.0;
            HitSpec spec = HitSpec.Create(baseDamage, t.Tags, baseCrit, eff);
            spec.BasePrepared = true;
            spec.Target = target;
            if (t.StaggerPct > 0) spec.StaggerMultiplier = t.StaggerPct / 100.0;
            Hit hit = pipeline.BuildHit(source, spec);
            if (t.MoreMultiplier != 1.0)
            {
                hit.Damage = hit.Damage.Scaled(t.MoreMultiplier);
                hit.RawPhysical *= t.MoreMultiplier;
            }
            double[] chances = hit.AilmentFlatChancePct ?? new double[6];
            if (chances.Length < 6) Array.Resize(ref chances, 6);
            for (int i = 0; i < 6; i++) chances[i] += t.AilmentChancePct[i];
            hit.AilmentFlatChancePct = chances;
            hit.Tags |= t.Tags;
            return hit;
        }

        /// <summary>
        /// Steps 1–2 of MECHANICS 2.2 for a Rite: roll the base (and the weapon for attacks), convert (single forward
        /// pass, per-source sum capped at 100 %), then gain-as-extra. Rolls types in damage-type order for determinism.
        /// </summary>
        public DamageByType RollBase(HitTemplate t, StatCollection sourceStats, IRandom rng)
        {
            if (rng == null) throw new ArgumentNullException(nameof(rng));
            DamageByType d = Roll(t.DamageMin, t.DamageMax, rng);
            if (t.Kind == PayloadKind.Attack && t.Weapon != null)
            {
                DamageByType w = Roll(t.Weapon.Min, t.Weapon.Max, rng);
                if (t.WeaponConversion.HasValue)
                {
                    DamageConversion wc = t.WeaponConversion.Value;
                    double moved = 0;
                    foreach (DamageType ty in GameIds.DamageTypes)
                    {
                        if (ty == wc.To) continue;
                        double m = w[ty] * wc.Pct / 100.0;
                        w[ty] -= m;
                        moved += m;
                    }
                    w[wc.To] += moved;
                }
                d = Add(d, w.Scaled(t.DamageEffectiveness));
            }
            double charPhysToEld = IncludeCharacterConversion && sourceStats != null && sourceStats.Registry.Contains("physical_to_eldritch_pct")
                ? sourceStats.Get("physical_to_eldritch_pct", t.Tags) : 0;
            d = Convert(d, t.Conversions, charPhysToEld);
            if (t.GainAsExtra.Count > 0)
            {
                DamageByType extra = new DamageByType();
                foreach (DamageConversion g in t.GainAsExtra) extra[g.To] += d[g.From] * g.Pct / 100.0;
                d = Add(d, extra);
            }
            return d;
        }

        /// <summary>
        /// Applies conversions in one forward pass over <see cref="GameIds.ConversionOrder"/> (physical → lightning →
        /// cold → fire → eldritch). Per source type the percentages are summed and scaled down proportionally when
        /// over 100. Backward conversions (e.g. eldritch → fire) are ignored.
        /// </summary>
        public static DamageByType Convert(DamageByType d, IReadOnlyList<DamageConversion> conversions, double extraPhysicalToEldritchPct = 0)
        {
            if ((conversions == null || conversions.Count == 0) && extraPhysicalToEldritchPct <= 0) return d;
            var pct = new double[5, 5];
            if (conversions != null)
                foreach (DamageConversion c in conversions)
                    if (OrderIndex(c.To) > OrderIndex(c.From) && c.Pct > 0) pct[(int)c.From, (int)c.To] += c.Pct;
            if (extraPhysicalToEldritchPct > 0) pct[(int)DamageType.Physical, (int)DamageType.Eldritch] += extraPhysicalToEldritchPct;
            foreach (DamageType from in GameIds.ConversionOrder)
            {
                double sum = 0;
                for (int to = 0; to < 5; to++) sum += pct[(int)from, to];
                if (sum <= 0) continue;
                double scale = sum > 100 ? 100.0 / sum : 1.0;
                double amount = d[from];
                for (int to = 0; to < 5; to++)
                {
                    double moved = amount * pct[(int)from, to] * scale / 100.0;
                    if (moved == 0) continue;
                    d[(DamageType)to] += moved;
                    d[from] -= moved;
                }
            }
            return d;
        }

        /// <summary>DoT damage for one tick of <paramref name="tickSeconds"/>: per-second damage × tick × more multiplier, after conversion.</summary>
        public DamageByType DotTick(HitTemplate t, double tickSeconds, StatCollection sourceStats = null)
        {
            double charPhysToEld = IncludeCharacterConversion && sourceStats != null && sourceStats.Registry.Contains("physical_to_eldritch_pct")
                ? sourceStats.Get("physical_to_eldritch_pct", t.Tags) : 0;
            DamageByType d = Convert(t.DotPerSecond, t.Conversions, charPhysToEld);
            return d.Scaled(tickSeconds * t.MoreMultiplier);
        }

        private static int OrderIndex(DamageType t)
        {
            for (int i = 0; i < GameIds.ConversionOrder.Count; i++) if (GameIds.ConversionOrder[i] == t) return i;
            return -1;
        }

        private static DamageByType Roll(DamageByType min, DamageByType max, IRandom rng)
        {
            var d = new DamageByType();
            foreach (DamageType t in GameIds.DamageTypes)
            {
                double lo = min[t], hi = max[t];
                if (hi <= 0 && lo <= 0) continue;
                d[t] = hi > lo ? rng.Range(lo, hi) : lo;
            }
            return d;
        }

        private static DamageByType Add(DamageByType a, DamageByType b) => new DamageByType
        {
            Physical = a.Physical + b.Physical, Fire = a.Fire + b.Fire, Cold = a.Cold + b.Cold,
            Lightning = a.Lightning + b.Lightning, Eldritch = a.Eldritch + b.Eldritch,
        };
    }
}
