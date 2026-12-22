using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Progression;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Combat
{
    /// <summary>
    /// The damage pipeline of MECHANICS section 2. Attacker side: base → conversion → added × effectiveness →
    /// increased → more (incl. the sanity threshold bonus) → crit. Defender side: i-frames → evasion (entropy,
    /// player only) → block → armour → resistances/penetration → damage-taken modifiers → Eldritch sanity loss
    /// (before Ward) → Ward → Life, plus stagger build-up. Publishes <see cref="OnDamageDealt"/> for every
    /// resolved hit or tick (including evaded/blocked/ignored ones, flagged on the result) and
    /// <see cref="OnEntityKilled"/>, then hands surviving hits to <see cref="Ailments"/>.
    /// </summary>
    /// <remarks>
    /// All numbers come from stat queries on the attacker's <see cref="IDamageSource.SourceStats"/> and the
    /// defender's <see cref="IEntity.Stats"/>, and from <c>constants.json</c>. All rolls use the injected
    /// <see cref="IRandom"/> (fork a "combat" stream for it). Per-hit paths do not allocate.
    /// </remarks>
    public sealed class DamagePipeline : IDamagePipeline
    {
        private static readonly DamageType[] Types = { DamageType.Physical, DamageType.Fire, DamageType.Cold, DamageType.Lightning, DamageType.Eldritch };
        private static readonly string[] TypeDamageStat = { "physical_damage_pct", "fire_damage_pct", "cold_damage_pct", "lightning_damage_pct", "eldritch_damage_pct" };
        private static readonly string[] PenStat = { null, "fire_pen_pct", "cold_pen_pct", "lightning_pen_pct", "eldritch_pen_pct" };
        private static readonly string[] TypeTakenStat = { "physical_damage_taken_pct", "fire_damage_taken_pct", "cold_damage_taken_pct", "lightning_damage_taken_pct", "eldritch_damage_taken_pct" };
        private static readonly string[] AttackAddedMin = MakeAdded("attack", "min");
        private static readonly string[] AttackAddedMax = MakeAdded("attack", "max");
        private static readonly string[] SpellAddedMin = MakeAdded("spell", "min");
        private static readonly string[] SpellAddedMax = MakeAdded("spell", "max");

        private static readonly (SkillTags tag, string stat)[] TagStats =
        {
            (SkillTags.Attack, "attack_damage_pct"), (SkillTags.Spell, "spell_damage_pct"), (SkillTags.Melee, "melee_damage_pct"),
            (SkillTags.Projectile, "projectile_damage_pct"), (SkillTags.Area, "area_damage_pct"), (SkillTags.Minion, "minion_damage_pct"),
            (SkillTags.Trap, "trap_damage_pct"), (SkillTags.Dot, "damage_over_time_pct"),
        };

        private readonly GameDatabase _db;
        private readonly IRandom _rng;
        private readonly IEventBus _bus;
        private readonly MonsterScaling _scaling;
        private readonly ConstantsFile _c;
        private readonly string[] _conversionStats = new string[25]; // [(from*5)+to] stat id or null
        private readonly bool[] _hasTakenStat = new bool[5];
        private readonly double[] _conv = new double[25];

        /// <summary>Creates the pipeline. Set <see cref="Ailments"/> afterwards (or use <see cref="CombatSystems"/>).</summary>
        public DamagePipeline(GameDatabase db, IRandom rng, IEventBus bus)
        {
            _db = db ?? throw new ArgumentNullException(nameof(db));
            _rng = rng ?? throw new ArgumentNullException(nameof(rng));
            _bus = bus;
            _c = db.Constants;
            _scaling = new MonsterScaling(db);
            foreach (DamageType from in Types)
                foreach (DamageType to in Types)
                {
                    string id = from.ToId() + "_to_" + to.ToId() + "_pct";
                    if (db.Stats.Contains(id)) _conversionStats[(int)from * 5 + (int)to] = id;
                }
            for (int i = 0; i < 5; i++) _hasTakenStat[i] = db.Stats.Contains(TypeTakenStat[i]);
        }

        /// <summary>Receives surviving hits for ailment rolls (may be null: no ailments).</summary>
        public IAilmentSystem Ailments { get; set; }

        // ================================================================== attacker side

        /// <inheritdoc/>
        public Hit BuildHit(IDamageSource source, DamageByType baseDamage, double damageEffectiveness, SkillTags tags, double baseCritChancePct)
        {
            HitSpec spec = HitSpec.Create(baseDamage, tags, baseCritChancePct, damageEffectiveness);
            return BuildHit(source, spec);
        }

        /// <inheritdoc/>
        public Hit BuildHit(IDamageSource source, in HitSpec spec)
        {
            if (source == null) throw new ArgumentNullException(nameof(source));
            StatCollection s = source.SourceStats ?? throw new ArgumentException("Damage source '" + source.SourceId + "' has no stat sheet.");
            SkillTags tags = spec.Tags;
            double eff = spec.DamageEffectiveness;
            bool isAttack = (tags & SkillTags.Attack) != 0;
            bool isSpell = (tags & SkillTags.Spell) != 0;

            // Let target_* conditional modifiers see the target for the duration of this hit.
            var ccs = s.Conditions as CombatConditionSource;
            IConditionSource previousTarget = ccs?.Target;
            if (ccs != null && spec.Target is ICombatant tc) ccs.Target = tc.Conditions;

            try
            {
                // 1. Base.
                DamageByType d = isAttack && !spec.BasePrepared ? spec.BaseDamage.Scaled(eff) : spec.BaseDamage;

                // 2. Conversion (forward only, single pass in conversion order, capped at 100 % per source type).
                for (int i = 0; i < 25; i++)
                {
                    string id = _conversionStats[i];
                    _conv[i] = (id != null ? s.Get(id, tags) : 0) + (spec.ConversionPct != null ? spec.ConversionPct[i] : 0);
                }
                IReadOnlyList<DamageType> order = GameIds.ConversionOrder;
                for (int i = 0; i < order.Count - 1 && !spec.BasePrepared; i++)
                {
                    int from = (int)order[i];
                    double amount = d[order[i]];
                    if (amount <= 0) continue;
                    double total = 0;
                    for (int j = i + 1; j < order.Count; j++) total += Math.Max(0, _conv[from * 5 + (int)order[j]]);
                    if (total <= 0) continue;
                    double scale = total > _c.Damage.ConversionCapPct ? _c.Damage.ConversionCapPct / total : 1.0;
                    double moved = 0;
                    for (int j = i + 1; j < order.Count; j++)
                    {
                        double pct = Math.Max(0, _conv[from * 5 + (int)order[j]]) * scale;
                        if (pct <= 0) continue;
                        double m = amount * pct / 100.0;
                        d[order[j]] += m;
                        moved += m;
                    }
                    d[order[i]] = amount - moved;
                }

                // 3. Added damage (not converted), × effectiveness.
                if (isAttack || isSpell)
                {
                    string[] mins = isAttack ? AttackAddedMin : SpellAddedMin;
                    string[] maxs = isAttack ? AttackAddedMax : SpellAddedMax;
                    for (int t = 0; t < 5; t++)
                    {
                        double lo = s.Get(mins[t], tags), hi = s.Get(maxs[t], tags);
                        if (lo <= 0 && hi <= 0) continue;
                        if (hi < lo) hi = lo;
                        double roll = hi > lo ? _rng.Range(lo, hi) : lo;
                        d[Types[t]] += roll * eff;
                    }
                }

                // 4–5. Increased and more, per type.
                bool vsUnseen = spec.Target is ICombatActor ta && ta.IsUnseen;
                for (int t = 0; t < 5; t++)
                {
                    double v = d[Types[t]];
                    if (v <= 0) continue;
                    double inc = 0, more = 1.0;
                    Accumulate(s, "damage_pct", tags, ref inc, ref more);
                    Accumulate(s, TypeDamageStat[t], tags, ref inc, ref more);
                    if (t == (int)DamageType.Fire || t == (int)DamageType.Cold || t == (int)DamageType.Lightning)
                        Accumulate(s, "elemental_damage_pct", tags, ref inc, ref more);
                    for (int k = 0; k < TagStats.Length; k++)
                        if ((tags & TagStats[k].tag) != 0) Accumulate(s, TagStats[k].stat, tags, ref inc, ref more);
                    if (vsUnseen && s.Registry.Contains("damage_vs_unseen_pct")) inc += s.Get("damage_vs_unseen_pct", tags);
                    d[Types[t]] = Math.Max(0, v * (1.0 + inc / 100.0)) * more;
                }

                // 6. Crit.
                double critInc = s.Get("crit_chance_pct", tags);
                if (isSpell && s.Registry.Contains("spell_crit_chance_pct")) critInc += s.Get("spell_crit_chance_pct", tags);
                double chance = Clamp((spec.BaseCritChancePct + s.Get("crit_chance_base", tags)) * (1.0 + critInc / 100.0), 0, 100);
                bool crit = spec.ForceCrit ?? (chance > 0 && _rng.ChancePct(chance));
                if (crit) d = d.Scaled(s.Get("crit_multiplier_pct", tags) / 100.0);

                var owner = source.Owner as ICombatActor;
                double stagger = spec.StaggerMultiplier > 0 ? spec.StaggerMultiplier
                    : (tags & SkillTags.Heavy) != 0 ? _c.Stagger.Enemy.SkillStaggerMultHeavy : _c.Stagger.Enemy.SkillStaggerMultDefault;
                return new Hit
                {
                    Source = source,
                    Damage = d,
                    RawPhysical = d.Physical,
                    IsCrit = crit,
                    Tags = tags,
                    AilmentFlatChancePct = spec.AilmentFlatChancePct,
                    CritChancePct = chance,
                    StaggerMultiplier = stagger,
                    IsHallucination = owner != null && owner.IsHallucination,
                    AttackerAccuracy = owner != null ? owner.Accuracy : 0,
                };
            }
            finally
            {
                if (ccs != null) ccs.Target = previousTarget;
            }
        }

        private static void Accumulate(StatCollection s, string stat, SkillTags tags, ref double inc, ref double more)
        {
            inc += s.Get(stat, tags);
            more *= s.GetMoreMultiplier(stat, tags);
        }

        // ================================================================== defender side

        /// <inheritdoc/>
        public DamageResult Resolve(in Hit hit, IDamageable target)
        {
            if (target == null) throw new ArgumentNullException(nameof(target));
            var r = new DamageResult
            {
                Source = hit.Source,
                Target = target,
                IsCrit = hit.IsCrit,
                Tags = hit.Tags,
                HitDamage = hit.Damage,
                AilmentFlatChancePct = hit.AilmentFlatChancePct,
            };
            if (!target.IsAlive) { r.Ignored = true; return r; }

            // 1. I-frames.
            if (target.IsInvulnerable) { r.Ignored = true; Publish(r); return r; }

            var defender = target as ICombatActor;
            bool isPlayer = defender != null ? defender.IsPlayer : target.Team == Team.Player;
            StatCollection ts = target.Stats;
            SkillTags tags = hit.Tags;
            bool isAttack = (tags & SkillTags.Attack) != 0;
            bool isSpell = (tags & SkillTags.Spell) != 0;
            bool isDot = (tags & SkillTags.Dot) != 0;

            // 2. Evasion (player defender, attacks only; spells, ground AoE and DoT can't be evaded).
            if (isPlayer && isAttack && !isSpell && !isDot && (tags & SkillTags.Area) == 0)
            {
                double accuracy = hit.AttackerAccuracy > 0 ? hit.AttackerAccuracy : _scaling.Accuracy(Math.Max(1, hit.Source?.Owner?.Level ?? 1));
                if (!RollEvasion(target, ts.Get("evasion"), accuracy))
                {
                    r.Evaded = true;
                    Publish(r);
                    return r;
                }
            }

            // 3. Block (attacks, or projectile spells).
            bool blockable = isAttack || (isSpell && (tags & SkillTags.Projectile) != 0);
            if (blockable && !isDot)
            {
                double chance = Math.Min(ts.Get("block_chance_pct"), ts.Get("max_block_chance_pct"));
                if (chance > 0 && _rng.ChancePct(chance)) r.Blocked = true;
            }

            StatCollection attacker = hit.Source?.SourceStats;
            bool staggered = defender != null && defender.IsStaggered;

            // Hallucinations: their hits deal no Life damage, apply no ailments and only drain sanity.
            if (hit.IsHallucination)
            {
                if (!r.Blocked && isPlayer && target.Sanity != null)
                    r.SanityLost = HallucinationSanity(hit.Source?.Owner as IDamageable) * (1 - SanityResist(ts) / 100.0);
                target.ApplyDamage(r);
                Publish(r);
                return r;
            }

            // 4–6. Armour, resistances, damage-taken.
            Mitigate(hit.Damage, hit.RawPhysical, attacker, tags, ts, staggered, false, OwnerAttackTakenPct(hit, ts), out r.Dealt, out r.Damage);

            double staggerMult;
            if (isPlayer) staggerMult = (tags & SkillTags.Heavy) != 0 ? 1.5 : 1.0;
            else staggerMult = (hit.StaggerMultiplier > 0 ? hit.StaggerMultiplier : 1.0) * (1.0 + (attacker != null ? attacker.Get("stagger_damage_pct", tags) : 0) / 100.0);

            if (r.Blocked)
            {
                r.StaggerBuildup = 0.25 * r.Damage.Total * staggerMult;
                r.Dealt = default;
                r.Damage = default;
                target.ApplyDamage(r);
                Publish(r);
                return r;
            }

            r.StaggerBuildup = r.Damage.Total * staggerMult;
            FinishDamage(ref r, target, isPlayer);
            return r;
        }

        /// <inheritdoc/>
        public DamageResult ResolveDot(IDamageSource source, IDamageable target, DamageType type, double amount)
        {
            if (target == null) throw new ArgumentNullException(nameof(target));
            var r = new DamageResult { Source = source, Target = target, IsDot = true, Tags = SkillTags.Dot };
            if (!target.IsAlive || amount <= 0) { r.Ignored = true; return r; }
            var defender = target as ICombatActor;
            bool isPlayer = defender != null ? defender.IsPlayer : target.Team == Team.Player;
            var raw = DamageByType.Of(type, amount);
            r.HitDamage = raw;
            Mitigate(raw, 0, source?.SourceStats, SkillTags.Dot, target.Stats, defender != null && defender.IsStaggered, true, 0, out r.Dealt, out r.Damage);
            FinishDamage(ref r, target, isPlayer);
            return r;
        }

        /// <summary>
        /// The evasion roll with the entropy counter (MECHANICS 2.3 step 2, worked example C). Returns true when
        /// the attack hits. Advances <see cref="IDamageable.EvasionEntropy"/>.
        /// </summary>
        public bool RollEvasion(IDamageable defender, double evasion, double attackerAccuracy)
        {
            double denom = evasion + _c.Damage.EvasionK * attackerAccuracy;
            double evade = denom > 0 ? Clamp(evasion / denom, 0, _c.PlayerBase.EvadeCapPct / 100.0) : 0;
            double hitPct = 100.0 * (1.0 - evade);
            double entropy = defender.EvasionEntropy + hitPct;
            bool hits = entropy >= 100.0;
            if (hits) entropy -= 100.0;
            defender.EvasionEntropy = entropy;
            return hits;
        }

        private void Mitigate(DamageByType d, double rawPhysical, StatCollection attacker, SkillTags tags, StatCollection ts,
            bool staggered, bool dot, double extraTakenPct, out DamageByType dealt, out DamageByType taken)
        {
            dealt = default;
            double pdr = ts.Get("physical_damage_reduction_pct") / 100.0;
            double drCap = _c.PlayerBase.ArmourDrCapPct / 100.0;

            // Armour: physical portion only. DoTs (bleed) are mitigated only by physical damage reduction.
            if (d.Physical > 0)
            {
                double drTotal;
                if (dot) drTotal = Math.Min(pdr, drCap);
                else
                {
                    double armour = ts.Get("armour");
                    double raw = rawPhysical > 0 ? rawPhysical : d.Physical;
                    double dr = armour > 0 ? armour / (armour + _c.Damage.ArmourK * raw) : 0;
                    drTotal = Math.Min(dr + pdr, drCap);
                }
                dealt.Physical = d.Physical * (1.0 - Math.Max(drTotal, -1.0));
            }

            // Resistances and penetration.
            for (int t = 1; t < 5; t++)
            {
                double v = d[Types[t]];
                if (v <= 0) continue;
                double pen = attacker != null ? attacker.Get(PenStat[t], tags) : 0;
                double eff = Clamp(ts.GetEffectiveResistance(Types[t].ToId()) - pen, _c.PlayerBase.ResFloorPct, _c.PlayerBase.ResHardCapPct);
                dealt[Types[t]] = v * (1.0 - eff / 100.0);
            }

            // Damage-taken modifiers (shock is a flat damage_taken_pct modifier; sanity penalty and Breakdown are more).
            double m = (1.0 + (ts.Get("damage_taken_pct") + extraTakenPct) / 100.0) * ts.GetMoreMultiplier("damage_taken_pct");
            if (staggered) m *= 1.0 + _c.Damage.StaggeredDamageTakenMorePct / 100.0;
            if (m < 0) m = 0;
            taken = default;
            for (int t = 0; t < 5; t++)
            {
                double v = dealt[Types[t]];
                if (v <= 0) continue;
                double typeM = _hasTakenStat[t] ? Math.Max(0, 1.0 + ts.Get(TypeTakenStat[t]) / 100.0) : 1.0;
                taken[Types[t]] = v * m * typeM;
            }
        }

        // Dead Man's Mark: the marked target takes more from the marking player's attacks (statuses only come from the player).
        private static double OwnerAttackTakenPct(in Hit hit, StatCollection ts) =>
            (hit.Tags & SkillTags.Attack) != 0 && hit.Source?.Owner is ICombatActor owner && owner.IsPlayer
            && ts.Registry.Contains("damage_taken_from_owner_attacks_pct") ? ts.Get("damage_taken_from_owner_attacks_pct") : 0;

        private void FinishDamage(ref DamageResult r, IDamageable target, bool isPlayer)
        {
            StatCollection ts = target.Stats;

            // 7. Sanity loss from Eldritch damage, before Ward (player only).
            if (isPlayer && target.Sanity != null && r.Damage.Eldritch > 0)
                r.SanityLost = EldritchSanityLoss(ts, r.Damage.Eldritch);

            // 8. Ward, 9. Life.
            double total = r.Damage.Total;
            double absorbed = Math.Min(target.Ward != null ? target.Ward.Current : 0, total);
            r.WardAbsorbed = absorbed;
            r.LifeLost = total - absorbed;
            r.Killed = target.Life.Current - r.LifeLost <= 0;

            target.ApplyDamage(r);
            if (r.Killed && target.IsAlive) r.Killed = false; // e.g. an implementation that prevents death
            Publish(r);

            var attacker = r.Source?.Owner as ICombatActor;
            if (r.Killed)
            {
                var victim = target as ICombatActor;
                _bus?.Publish(new OnEntityKilled(target, r.Source?.Owner, target.Rarity, victim?.EnemyId,
                    victim != null && victim.IsHallucination, victim != null && victim.IsUnseen));
            }
            if (attacker != null && !ReferenceEquals(attacker, target)) attacker.OnDealtDamage(r);

            // 10. Ailments use the "dealt" values; DoT ticks never roll ailments.
            if (!r.IsDot && !r.Killed && target.IsAlive) Ailments?.OnHitResolved(r);
        }

        /// <summary>
        /// Sanity lost from Eldritch damage taken: <c>20 × taken / max_life × (1 + eldritch_sanity_ratio_pct/100) ×
        /// (1 − sanity_resistance_pct/100)</c> (resistance capped at 75; MECHANICS 2.3 step 7, 5.2).
        /// </summary>
        public double EldritchSanityLoss(StatCollection player, double eldritchTaken)
        {
            double maxLife = player.Get("max_life");
            if (maxLife <= 0) return 0;
            double loss = _c.Sanity.Drains.EldritchDamage.EldritchRatio * eldritchTaken / maxLife
                          * (1.0 + player.Get("eldritch_sanity_ratio_pct") / 100.0)
                          * (1.0 - SanityResist(player) / 100.0);
            if (player.Registry.Contains("sanity_loss_from_eldritch_reduced_pct"))
                loss *= Math.Max(0, 1.0 - player.Get("sanity_loss_from_eldritch_reduced_pct") / 100.0);
            return Math.Max(0, loss);
        }

        private double SanityResist(StatCollection s) => Math.Min(s.Get("sanity_resistance_pct"), _c.Sanity.ResistanceCapPct);

        private double HallucinationSanity(IDamageable attacker)
        {
            var h = _c.Sanity.Drains.HallucinationHit;
            switch (attacker != null ? attacker.Rarity : MonsterRarity.Normal)
            {
                case MonsterRarity.Magic: return h.Magic;
                case MonsterRarity.Normal: return h.Normal;
                default: return h.Rare;
            }
        }

        private void Publish(in DamageResult r) => _bus?.Publish(new OnDamageDealt(r));

        private static double Clamp(double v, double lo, double hi) => v < lo ? lo : v > hi ? hi : v;

        private static string[] MakeAdded(string kind, string bound)
        {
            var a = new string[5];
            for (int i = 0; i < 5; i++) a[i] = kind + "_added_" + ((DamageType)i).ToId() + "_" + bound;
            return a;
        }
    }
}
