using DrownedStar.Core.Entities;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Combat
{
    /// <summary>
    /// Attacker-side output of MECHANICS 2.2: per-type damage after base, conversion, added, increased, more and
    /// crit, ready for the defender side.
    /// </summary>
    public struct Hit
    {
        /// <summary>Who is hitting (skill, trap, monster attack).</summary>
        public IDamageSource Source;
        /// <summary>Per-type damage, attacker side.</summary>
        public DamageByType Damage;
        /// <summary>Raw physical before mitigation (armour formula input).</summary>
        public double RawPhysical;
        /// <summary>Whether the crit roll succeeded.</summary>
        public bool IsCrit;
        /// <summary>Skill tags of the hit (attack, spell, projectile, ...).</summary>
        public SkillTags Tags;
        /// <summary>Flat ailment chances carried by the skill, indexed by <see cref="AilmentType"/> (null = none).</summary>
        public double[] AilmentFlatChancePct;
        /// <summary>The crit chance that was rolled against, in percent (tooltips, tests).</summary>
        public double CritChancePct;
        /// <summary>Stagger multiplier of the skill (1.0 default, 2.5 for <c>heavy</c>; MECHANICS 6.4).</summary>
        public double StaggerMultiplier;
        /// <summary>The attacker is a hallucination: the hit deals no Life damage and only drains sanity (MECHANICS 5.5).</summary>
        public bool IsHallucination;
        /// <summary>Attacker accuracy for the evasion roll (0 = derive from the owner's level).</summary>
        public double AttackerAccuracy;
    }

    /// <summary>Final defender-side outcome of one hit or DoT tick (MECHANICS 2.3). Passed to <see cref="IDamageable.ApplyDamage"/>.</summary>
    public struct DamageResult
    {
        /// <summary>Who dealt it.</summary>
        public IDamageSource Source;
        /// <summary>Who took it.</summary>
        public IDamageable Target;
        /// <summary>Per-type damage after armour, resistances and damage-taken modifiers.</summary>
        public DamageByType Damage;
        /// <summary>Per-type damage after armour and resistances, before damage-taken modifiers ("dealt", used for ailments).</summary>
        public DamageByType Dealt;
        /// <summary>The hit crit.</summary>
        public bool IsCrit;
        /// <summary>Ignored because of i-frames.</summary>
        public bool Ignored;
        /// <summary>Evaded (no damage, no ailments).</summary>
        public bool Evaded;
        /// <summary>Blocked (no damage, no ailments; still adds stagger).</summary>
        public bool Blocked;
        /// <summary>This was a damage-over-time tick, not a hit.</summary>
        public bool IsDot;
        /// <summary>Absorbed by Ward.</summary>
        public double WardAbsorbed;
        /// <summary>Removed from Life.</summary>
        public double LifeLost;
        /// <summary>Sanity lost from Eldritch damage (player only; computed before Ward).</summary>
        public double SanityLost;
        /// <summary>Tags of the hit.</summary>
        public SkillTags Tags;
        /// <summary>The hit reduced Life to 0.</summary>
        public bool Killed;
        /// <summary>Attacker-side per-type damage of the hit (after crit, before mitigation); bleed/burn magnitude reads this.</summary>
        public DamageByType HitDamage;
        /// <summary>Flat ailment chances carried by the hit (indexed by <see cref="AilmentType"/>), or null.</summary>
        public double[] AilmentFlatChancePct;
        /// <summary>Stagger build-up this hit adds to the target (MECHANICS 6.4); applied by <see cref="IDamageable.ApplyDamage"/>.</summary>
        public double StaggerBuildup;
        /// <summary>Total damage after all mitigation and before Ward (= <c>Damage.Total</c>).</summary>
        public double TotalTaken => Damage.Total;
    }

    /// <summary>
    /// Computes and applies hits and DoT ticks per MECHANICS section 2, then publishes <c>OnDamageDealt</c> /
    /// <c>OnEntityKilled</c> and hands ailment rolls to the <see cref="IAilmentSystem"/>.
    /// </summary>
    /// <remarks>Implemented by <see cref="DamagePipeline"/>.</remarks>
    public interface IDamagePipeline
    {
        /// <summary>Attacker side (2.2): rolls base damage, applies conversion, added, increased, more and crit.</summary>
        Hit BuildHit(IDamageSource source, DamageByType baseDamage, double damageEffectiveness, SkillTags tags, double baseCritChancePct);

        /// <summary>Attacker side with the full set of options (skill conversion, flat ailment chances, stagger multiplier, target conditions).</summary>
        Hit BuildHit(IDamageSource source, in HitSpec spec);

        /// <summary>Defender side (2.3): i-frames, evasion, block, armour, resistances, damage taken, sanity, Ward, Life, ailments.</summary>
        DamageResult Resolve(in Hit hit, IDamageable target);

        /// <summary>Applies one DoT tick (ignores evasion, block, armour and i-frames; reads resistances live).</summary>
        DamageResult ResolveDot(IDamageSource source, IDamageable target, DamageType type, double amount);
    }
}
