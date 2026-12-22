using System.Collections.Generic;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Skills
{
    /// <summary>
    /// One behaviour of a resolved Rite with every number Glyphs, Insight and character stats can change already
    /// applied. Fields not listed here are read from <see cref="Def"/> unchanged.
    /// </summary>
    public sealed class ResolvedBehaviour
    {
        /// <summary>Data definition.</summary>
        public RiteBehaviour Def;
        /// <summary>Behaviour id inside the Rite (e.g. <c>b_page</c>).</summary>
        public string Id;
        /// <summary>Type.</summary>
        public BehaviourType Type;
        /// <summary>Payload id it delivers, or null.</summary>
        public string PayloadId;
        /// <summary>Projectiles / minions / strikes-in-one-go count (≥ 1).</summary>
        public int Count = 1;
        /// <summary>Projectile speed (m/s), after projectile speed bonuses.</summary>
        public double SpeedMps;
        /// <summary>Total spread angle (degrees) the <see cref="Count"/> projectiles fan across.</summary>
        public double SpreadDeg;
        /// <summary>Pierce count; -1 = pierces everything.</summary>
        public int Pierce;
        /// <summary>Chain / ricochet count.</summary>
        public int Chain;
        /// <summary>Chain search radius (m), 0 when unused.</summary>
        public double ChainRadiusM;
        /// <summary>Projectile hit radius (m).</summary>
        public double HitRadiusM;
        /// <summary>Max range / dash distance / melee range (m), after range adds.</summary>
        public double RangeM;
        /// <summary>Main radius (m): area radius, trap blast radius or totem pulse radius, after area scaling and radius adds.</summary>
        public double RadiusM;
        /// <summary>Barrage strike radius (m), after area scaling.</summary>
        public double StrikeRadiusM;
        /// <summary>Cone/line length (m), after area scaling.</summary>
        public double LengthM;
        /// <summary>Cone/arc angle (degrees), after area scaling (cap 180 for cones) or Insight overrides.</summary>
        public double AngleDeg;
        /// <summary>Duration (s) of the effect (ground effect, buff, curse, trap, totem, barrage), after duration bonuses; 0 = instant/permanent.</summary>
        public double DurationS;
        /// <summary>Tick interval (s) for channels and ground effects.</summary>
        public double TickS;
        /// <summary>Maximum live instances (traps, totems, ground effects, minions); 0 = unlimited.</summary>
        public int MaxInstances;
        /// <summary>Barrage strike count.</summary>
        public int Strikes;
        /// <summary>Hit / fire time (s) inside the use animation, time-scaled with use speed (0 = at the release event).</summary>
        public double HitAtS;
        /// <summary>Delay (s) before the effect resolves (sigil delay, slam aftershock), not scaled by use speed.</summary>
        public double DelayS;
        /// <summary>Offset (m) between multiple lobbed projectiles (Firebomb Mad tier, Glyph of the Many).</summary>
        public double LobOffsetM;
        /// <summary>Area shape (<c>circle</c>, <c>cone</c>, <c>line</c>), or null.</summary>
        public string Shape;
        /// <summary>Line width (m), 0 when unused.</summary>
        public double WidthM;
        /// <summary>Anchor id (<c>cursor</c>, <c>self</c>, <c>origin</c>, <c>destination</c>, <c>impact</c>, <c>self_forward</c>).</summary>
        public string Anchor;
        /// <summary>Summon life (minions) or totem absolute life, after summoned-life bonuses.</summary>
        public double SummonLife;

        /// <summary>A shallow copy (for synthesized child behaviours).</summary>
        public ResolvedBehaviour Clone() => (ResolvedBehaviour)MemberwiseClone();
    }

    /// <summary>
    /// A timed status: a bundle of <see cref="StatModifier"/>s applied to a target for a duration (curses, buffs,
    /// marks, roots). Modifiers carry <see cref="StatusId"/> as their source. Apply with <see cref="StatusTracker"/>.
    /// </summary>
    public sealed class StatusApplication
    {
        /// <summary>Status id (<c>status_*</c>, or <c>&lt;rite_id&gt;.insight_buff</c> / <c>.insight_status</c> for Insight extras).</summary>
        public string StatusId;
        /// <summary>Rite that applies it.</summary>
        public string RiteId;
        /// <summary>Duration (s).</summary>
        public double DurationS;
        /// <summary>True when it targets enemies (curse, mark, root); false for self buffs.</summary>
        public bool Hostile;
        /// <summary>True for curse-class statuses: one player curse per enemy, newest replaces; bosses take 50 % potency.</summary>
        public bool IsCurse;
        /// <summary>Modifiers (values already include per-level growth).</summary>
        public List<StatModifier> Mods = new List<StatModifier>();
        /// <summary>Modifiers used instead on bosses and unique enemies (Undertow root becomes a slow), or empty.</summary>
        public List<StatModifier> SubstituteMods = new List<StatModifier>();
        /// <summary>Ward granted on application (Threshold Ward), 0 if none.</summary>
        public double WardAmount;
        /// <summary>Taunt duration (s) applied with it, 0 if none.</summary>
        public double TauntS;
        /// <summary>Which enemies it affects (<c>normal_magic</c>) or null for all.</summary>
        public string Affects;
        /// <summary>Maximum enemies carrying it at once (Dead Man's Mark: 1), 0 = unlimited.</summary>
        public int MaxTargets;
        /// <summary>Will refunded to the owner when the target dies (absolute), 0 if none.</summary>
        public double OnDeathWillRefund;
        /// <summary>Sanity restored to the owner when the target dies, 0 if none.</summary>
        public double OnDeathSanityRestore;
        /// <summary>Ailment kept on the target while the status lasts (Dead Man's Mark Mad tier: <c>dread</c>), or null.</summary>
        public string PermanentAilment;
        /// <summary>Stun (s) applied with it, 0 if none.</summary>
        public double StunS;

        /// <summary>Copy with its own modifier lists.</summary>
        public StatusApplication Clone()
        {
            var c = (StatusApplication)MemberwiseClone();
            c.Mods = new List<StatModifier>(Mods);
            c.SubstituteMods = new List<StatModifier>(SubstituteMods);
            return c;
        }
    }

    /// <summary>A payload resolved at a Rite level, with Insight changes applied (SKILLS 5.3 steps 1, 2 and 4).</summary>
    public sealed class ResolvedPayload
    {
        /// <summary>Data definition.</summary>
        public RitePayload Def;
        /// <summary>Payload id.</summary>
        public string Id;
        /// <summary>Kind.</summary>
        public PayloadKind Kind;
        /// <summary>Spell/base/minion damage range at this level, or the attack's added damage range.</summary>
        public DamageByType DamageMin;
        /// <summary>Upper end of <see cref="DamageMin"/>.</summary>
        public DamageByType DamageMax;
        /// <summary>Damage per second for DoT payloads (ground effects), at this level.</summary>
        public DamageByType DotPerSecond;
        /// <summary>Attack payloads: weapon damage % at this level (the damage effectiveness × 100).</summary>
        public double WeaponDamagePct;
        /// <summary>Attack payloads: share of weapon damage converted (Wrong-Coloured Round), or null.</summary>
        public DamageConversion? WeaponConversion;
        /// <summary>Payload-level multiplier from <c>scale_of</c> + <c>damage_more_pct</c> and Insight <c>more</c> ops.</summary>
        public double MoreMultiplier = 1.0;
        /// <summary>The Rite's own conversions (Insight <c>convert</c> ops), before Glyph ones.</summary>
        public List<DamageConversion> Conversions = new List<DamageConversion>();
        /// <summary>Gain-as-extra entries (Insight <c>gain_as_extra</c>).</summary>
        public List<DamageConversion> GainAsExtra = new List<DamageConversion>();
        /// <summary>Flat ailment chances (%), indexed by <see cref="Entities.AilmentType"/>.</summary>
        public double[] AilmentChancePct = new double[6];
        /// <summary>Stagger build-up as % of hit damage (100 = normal), after stagger multipliers.</summary>
        public double StaggerPct;
        /// <summary>Knockback distance (m).</summary>
        public double KnockbackM;
        /// <summary>Knocks targets up.</summary>
        public bool Knockup;
        /// <summary>Stun (s) on hit, 0 if none.</summary>
        public double StunS;
        /// <summary>Always staggers non-boss enemies (Wrong-Coloured Round Fractured tier).</summary>
        public bool GuaranteedStaggerNonBoss;
        /// <summary>Pull distance (m) toward the effect centre, 0 if none.</summary>
        public double PullM;
        /// <summary>Status applied on hit / by the behaviour, or null.</summary>
        public StatusApplication Status;
        /// <summary>Ward granted (ward payloads), after Insight.</summary>
        public double WardAmount;
        /// <summary>Sanity restored to the user on use (Hip Flask), 0 if none.</summary>
        public double SanityRestoreOnUse;
        /// <summary>Life healed per hit as % of the user's maximum Life (Knuckle Sermon Mad tier, third hit), 0 if none.</summary>
        public double LifeOnHitPctOfMax;
        /// <summary>Area-of-effect radius (m) of a payload that explodes on impact (Typewriter tracer), 0 if none.</summary>
        public double ImpactRadiusM;
    }

    /// <summary>
    /// A Rite fully resolved for one use: level row, Glyph mods, active Insight tiers and character stats at use
    /// time (SKILLS 5.3 build order). Immutable once built; the runtime caches it until any input changes.
    /// </summary>
    public sealed class SkillInstance
    {
        /// <summary>Rite definition.</summary>
        public RiteDef Rite;
        /// <summary>Rite level 1–20.</summary>
        public int Level;
        /// <summary>Insight level the Rite sees (state insight + Glyph of the Unquiet Mind, 0–3).</summary>
        public int InsightLevel;
        /// <summary>Highest active Insight tier's <c>insight_level_min</c> (0 = none, 2 = Fractured, 3 = Mad).</summary>
        public int ActiveInsightTier;
        /// <summary>Effective tags (data tags + Glyph-added tags).</summary>
        public SkillTags Tags;
        /// <summary>Active Glyphs.</summary>
        public List<GlyphDef> Glyphs = new List<GlyphDef>();
        /// <summary>Skill-local stats from Glyphs and numeric Insight ops.</summary>
        public SkillLocalStats Local = new SkillLocalStats();
        /// <summary>All active Glyph and Insight ops, for behaviour handlers that implement bespoke ops.</summary>
        public List<ActiveOp> Ops = new List<ActiveOp>();
        /// <summary>Will cost per use.</summary>
        public double WillCost;
        /// <summary>Will cost per second (channels), 0 otherwise.</summary>
        public double WillCostPerSecond;
        /// <summary>Sanity cost per use (flat Rite cost × sanity_cost_pct, plus Glyph adds).</summary>
        public double SanityCost;
        /// <summary>Sanity cost per second while channelling (Glyph of the Unquiet Mind on a channel).</summary>
        public double SanityCostPerSecond;
        /// <summary>Cooldown (s) after use.</summary>
        public double CooldownS;
        /// <summary>Base use time (s) from data (combo step use time for combos).</summary>
        public double BaseUseTimeS;
        /// <summary>Final use time (s) after attack/cast speed.</summary>
        public double UseTimeS;
        /// <summary>Speed multiplier the presentation layer plays the clip at (base / final).</summary>
        public double AnimSpeed = 1.0;
        /// <summary>Rounds consumed per use (firearm Rites), 0 otherwise.</summary>
        public int RoundsPerUse;
        /// <summary>Rounds consumed per channel tick (Typewriter Burst), 0 otherwise.</summary>
        public int RoundsPerTick;
        /// <summary>Data of the combo step this instance was resolved for, or null.</summary>
        public RiteUseCombo Combo;
        /// <summary>Combo step (1-based) this instance was resolved for, 0 for non-combo Rites.</summary>
        public int ComboStep;
        /// <summary>Area factor: sqrt(1 + (Glyph area_pct + character area_of_effect_pct)/100).</summary>
        public double AreaFactor = 1.0;
        /// <summary>Duration increase (%) from Glyphs and character stats.</summary>
        public double DurationPct;
        /// <summary>Flat duration added (s) by Glyphs/Insight.</summary>
        public double DurationAddS;
        /// <summary>Combo step weapon damage multiplier (Knuckle Sermon 0.9 / 1.0 / 1.5), 1 otherwise.</summary>
        public double ComboWeaponDamageMult = 1.0;
        /// <summary>Behaviours in data order.</summary>
        public List<ResolvedBehaviour> Behaviours = new List<ResolvedBehaviour>();
        /// <summary>Payloads by id.</summary>
        public Dictionary<string, ResolvedPayload> Payloads = new Dictionary<string, ResolvedPayload>();

        /// <summary>True when an op is active (from a Glyph or an active Insight tier).</summary>
        public bool HasOp(string op)
        {
            foreach (ActiveOp o in Ops) if (o.Op == op) return true;
            return false;
        }

        /// <summary>The first active op with this id, or null.</summary>
        public ActiveOp Op(string op)
        {
            foreach (ActiveOp o in Ops) if (o.Op == op) return o;
            return null;
        }

        /// <summary>Behaviour by id, or null.</summary>
        public ResolvedBehaviour Behaviour(string id)
        {
            foreach (ResolvedBehaviour b in Behaviours) if (b.Id == id) return b;
            return null;
        }

        /// <summary>Payload by id, or null.</summary>
        public ResolvedPayload Payload(string id) => id != null && Payloads.TryGetValue(id, out ResolvedPayload p) ? p : null;
    }
}
