using DrownedStar.Core.Entities;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Combat
{
    /// <summary>
    /// Everything the attacker side of the pipeline needs for one hit (MECHANICS 2.2). Build with
    /// <see cref="Create"/> so <see cref="DamageEffectiveness"/> starts at 1.
    /// </summary>
    public struct HitSpec
    {
        /// <summary>
        /// Base damage per type, already rolled (weapon roll for attacks, the Rite's base for spells, the monster's
        /// hit for monsters). For hits tagged <c>attack</c> it is multiplied by <see cref="DamageEffectiveness"/>.
        /// </summary>
        public DamageByType BaseDamage;
        /// <summary>Damage effectiveness (1.2 = 120 %). Scales attack base damage and all added damage.</summary>
        public double DamageEffectiveness;
        /// <summary>Skill tags of the hit.</summary>
        public SkillTags Tags;
        /// <summary>Skill or weapon base crit chance in percent (spells default to 5, monsters below rare use 0).</summary>
        public double BaseCritChancePct;
        /// <summary>
        /// Extra conversion granted by the skill: 25 entries indexed <c>[(int)from * 5 + (int)to]</c> in percent
        /// (null = none). Added to the attacker's <c>&lt;from&gt;_to_&lt;to&gt;_pct</c> stats. Only forward
        /// conversions along <see cref="GameIds.ConversionOrder"/> are honoured.
        /// </summary>
        public double[] ConversionPct;
        /// <summary>Flat ailment chances carried by the skill, indexed by <see cref="AilmentType"/> (null = none).</summary>
        public double[] AilmentFlatChancePct;
        /// <summary>Skill stagger multiplier; 0 = default (1.0, or 2.5 when tagged <c>heavy</c>).</summary>
        public double StaggerMultiplier;
        /// <summary>
        /// The target this hit is built for (or null). Lets <c>target_*</c> conditional modifiers on the attacker
        /// (e.g. "more damage against chilled targets") and <c>damage_vs_unseen_pct</c> apply.
        /// </summary>
        public IDamageable Target;
        /// <summary>
        /// True when <see cref="BaseDamage"/> already went through steps 1 and 2 (weapon effectiveness and conversion,
        /// done by <c>SkillHitBuilder</c>): the pipeline then uses effectiveness only for added damage and does not convert.
        /// </summary>
        public bool BasePrepared;
        /// <summary>Forces the crit roll result (null = roll normally).</summary>
        public bool? ForceCrit;

        /// <summary>A spec with effectiveness 1 and no extras.</summary>
        public static HitSpec Create(DamageByType baseDamage, SkillTags tags, double baseCritChancePct = 0, double damageEffectiveness = 1.0)
        {
            return new HitSpec
            {
                BaseDamage = baseDamage,
                Tags = tags,
                BaseCritChancePct = baseCritChancePct,
                DamageEffectiveness = damageEffectiveness,
            };
        }

        /// <summary>Sets one skill conversion entry (allocates the table on first use). Returns the spec for chaining.</summary>
        public HitSpec WithConversion(DamageType from, DamageType to, double pct)
        {
            if (ConversionPct == null) ConversionPct = new double[25];
            ConversionPct[(int)from * 5 + (int)to] += pct;
            return this;
        }

        /// <summary>Sets one flat ailment chance (allocates on first use). Returns the spec for chaining.</summary>
        public HitSpec WithAilmentChance(AilmentType ailment, double pct)
        {
            if (AilmentFlatChancePct == null) AilmentFlatChancePct = new double[6];
            AilmentFlatChancePct[(int)ailment] += pct;
            return this;
        }
    }
}
