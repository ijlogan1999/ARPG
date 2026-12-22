using System;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Progression;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Actors
{
    /// <summary>
    /// Runtime monster: <c>enemies.json</c> archetype at a level and rarity (MECHANICS 2.7, 6.4, 11), with stagger
    /// rules, hallucination/Unseen flags, monster-mod stat application and attack hit building. AI (what to do)
    /// lives in <c>Core/AI</c>; this class is the body.
    /// </summary>
    public sealed class Monster : CombatActor
    {
        private readonly MonsterScaling _scaling;
        private readonly MonsterRarity _rarity;
        private readonly bool _hallucination;
        private readonly bool _unseen;
        private double _staggerLeft, _staggerImmunity, _sinceBuildup;
        private int _staggerCount;

        /// <summary>Creates a monster from data.</summary>
        /// <param name="db">Loaded data.</param>
        /// <param name="registry">Stat registry.</param>
        /// <param name="enemy">Archetype.</param>
        /// <param name="level">Monster level (the enemy's fixed <c>monster_level</c> is the caller's choice).</param>
        /// <param name="rarity">Rarity (use the enemy's <c>fixed_rarity</c> when it has one).</param>
        /// <param name="entityId">Unique runtime id.</param>
        /// <param name="rng">Seeds the evasion entropy counter (unused for monsters but kept uniform); may be null.</param>
        /// <param name="isHallucination">Hallucination: 1 Life, sanity-only hits, no rewards.</param>
        /// <param name="isUnseen">Unseen enemy.</param>
        public static Monster Create(GameDatabase db, StatRegistry registry, EnemyDef enemy, int level, MonsterRarity rarity,
            string entityId, IRandom rng = null, bool isHallucination = false, bool isUnseen = false)
        {
            if (enemy == null) throw new ArgumentNullException(nameof(enemy));
            var cond = new CombatConditionSource(new ConditionState());
            StatCollection stats = CharacterStatsFactory.CreateMonster(db, registry, enemy, level, rarity, cond);
            if (isHallucination) stats.SetBase("max_life", db.Constants.Sanity.Hallucinations.Life);
            var m = new Monster(db, enemy, level, rarity, stats, entityId, isHallucination, isUnseen || enemy.Tier == "unseen");
            if (rng != null) m.EvasionEntropy = rng.NextInt(0, 100);
            return m;
        }

        /// <summary>Creates a monster over an existing stat sheet (tests, minions built elsewhere).</summary>
        public Monster(GameDatabase db, EnemyDef enemy, int level, MonsterRarity rarity, StatCollection stats, string entityId,
            bool isHallucination = false, bool isUnseen = false)
            : base(db, entityId, Team.Monster, level, stats)
        {
            Enemy = enemy;
            _rarity = rarity;
            _hallucination = isHallucination;
            _unseen = isUnseen;
            _scaling = new MonsterScaling(db);
        }

        /// <summary>Archetype data (null for ad-hoc monsters).</summary>
        public EnemyDef Enemy { get; }

        /// <inheritdoc/>
        public override MonsterRarity Rarity => _rarity;
        /// <inheritdoc/>
        public override bool IsPlayer => false;
        /// <inheritdoc/>
        public override bool IsHallucination => _hallucination;
        /// <inheritdoc/>
        public override bool IsUnseen => _unseen;
        /// <inheritdoc/>
        public override string EnemyId => Enemy?.Id;
        /// <inheritdoc/>
        public override string SourceId => Enemy?.Id ?? EntityId;

        /// <inheritdoc/>
        public override double Accuracy => _scaling.Accuracy(Level);

        /// <summary>
        /// Scripted invulnerability (boss/elite phase transitions, set by <c>Core/AI</c>): hits are ignored while true.
        /// </summary>
        public bool Invulnerable { get; set; }

        /// <inheritdoc/>
        public override bool IsInvulnerable => Invulnerable;

        /// <summary>Ailment-threshold multiplier of the archetype (D114: 1 until the data has the field).</summary>
        public double EnemyAilmentThresholdMult { get; set; } = 1.0;

        /// <inheritdoc/>
        public override double AilmentThreshold => _scaling.AilmentThreshold(Level, _rarity) * EnemyAilmentThresholdMult;

        // ================================================================== stagger (MECHANICS 6.4, enemies)

        /// <inheritdoc/>
        public override bool IsStaggered => _staggerLeft > 0;

        /// <summary>Seconds of stagger left.</summary>
        public double StaggerRemaining => _staggerLeft;

        /// <summary>True while stagger build-up is ignored after a stagger.</summary>
        public bool IsStaggerImmune => _staggerImmunity > 0 || (Enemy?.StaggerImmune ?? false) || Stats.IsSet("stagger_immune");

        /// <summary>Times staggered (bosses grow their threshold by 25 % per stagger).</summary>
        public int StaggerCount => _staggerCount;

        /// <summary>Stagger threshold: <c>max_life × rarity.stagger_threshold_mult × enemy.poise_mult</c> (+25 %/stagger for bosses).</summary>
        public double StaggerThreshold
        {
            get
            {
                double t = Life.Max * RarityDef.StaggerThresholdMult * (Enemy?.PoiseMult ?? 1.0);
                if (_rarity == MonsterRarity.Boss) t *= 1 + _staggerCount * C.Stagger.Enemy.BossThresholdGrowthPctPerStagger / 100.0;
                return t;
            }
        }

        /// <summary>Raised when the monster becomes staggered (AI interrupts its action, boss hit stop).</summary>
        public event Action<Monster> Staggered;

        private MonsterRarityDef RarityDef => Db.MonsterRarities.Get(_rarity.ToId());

        /// <inheritdoc/>
        protected override void AddStagger(double amount)
        {
            if (IsStaggered || IsStaggerImmune) return;
            StaggerBuildup += amount;
            _sinceBuildup = 0;
            double threshold = StaggerThreshold;
            if (threshold > 0 && StaggerBuildup >= threshold) Stagger();
        }

        /// <summary>Adds stagger build-up that does not come from hit damage (Testify against heavy enemies and bosses).</summary>
        public void AddPoiseDamage(double amount)
        {
            if (IsAlive && amount > 0) AddStagger(amount);
        }

        /// <summary>Staggers the monster now (also used by scripted effects and tests).</summary>
        public void Stagger()
        {
            _staggerLeft = RarityDef.StaggerDuration;
            StaggerBuildup = 0;
            _staggerCount++;
            Conditions.Set(ActorConditionIds.Staggered, true);
            Conditions.Set(ConditionIds.TargetStaggered, true);
            Staggered?.Invoke(this);
        }

        /// <summary>Clears stagger build-up without staggering (the boss bar resets at each phase change, ENEMIES.md 7).</summary>
        public void ResetStaggerBuildup()
        {
            StaggerBuildup = 0;
            _sinceBuildup = 0;
        }

        /// <inheritdoc/>
        protected override void TickStagger(double dt)
        {
            if (_staggerLeft > 0)
            {
                _staggerLeft -= dt;
                if (_staggerLeft <= 1e-9)
                {
                    _staggerLeft = 0;
                    _staggerImmunity = C.Stagger.Enemy.ImmunityAfter;
                    Conditions.Set(ActorConditionIds.Staggered, false);
                    Conditions.Set(ConditionIds.TargetStaggered, false);
                }
                return;
            }
            if (_staggerImmunity > 0) _staggerImmunity = Math.Max(0, _staggerImmunity - dt);
            if (StaggerBuildup > 0)
            {
                _sinceBuildup += dt;
                double decayTime = Math.Min(dt, _sinceBuildup - C.Stagger.Enemy.DecayDelay);
                if (decayTime > 0)
                    StaggerBuildup = Math.Max(0, StaggerBuildup - StaggerThreshold * C.Stagger.Enemy.DecayPctOfThresholdPerSec / 100.0 * decayTime);
            }
        }

        // ================================================================== mods and attacks

        /// <summary>Adds a monster mod's stat modifiers (source = mod id). Its <c>effects</c> are handled by the AI layer.</summary>
        public void ApplyMonsterMod(MonsterModDef mod)
        {
            if (mod == null) throw new ArgumentNullException(nameof(mod));
            foreach (StatMod m in mod.Mods) Stats.AddModifier(StatModifier.FromData(m, mod.Id));
            SyncPools();
        }

        /// <summary>Average hit of an attack before the ±20 % spread: <c>monster_damage(L) × rarity × enemy × attack</c>.</summary>
        public double AttackDamage(EnemyAttackDef attack, int hitIndex = 0)
        {
            double mult = 1.0;
            if (attack?.DamageMult != null && attack.DamageMult.Count > 0)
                mult = attack.DamageMult.Values[Math.Min(Math.Max(0, hitIndex), attack.DamageMult.Count - 1)];
            return _scaling.Damage(Level, _rarity, Enemy?.DamageMult ?? 1.0) * mult;
        }

        /// <summary>
        /// Hit tags of an enemy attack from <c>enemies.json attacks[].tags</c> (attack/spell + melee/projectile/area);
        /// <c>attack | melee</c> for a null attack (generic hit).
        /// </summary>
        public static SkillTags AttackTags(EnemyAttackDef attack)
        {
            if (attack == null || attack.Tags == null || attack.Tags.Count == 0) return SkillTags.Attack | SkillTags.Melee;
            SkillTags t = SkillTags.None;
            for (int i = 0; i < attack.Tags.Count; i++) t |= SkillTagIds.Parse(attack.Tags[i]);
            return t;
        }

        /// <summary>
        /// Builds the attack spec for one attack (MECHANICS 2.7): damage rolled within ±20 %, the attack's damage type
        /// (physical when null), crit base 5 % for rare and above only, and the attack's flat ailment chance.
        /// </summary>
        /// <param name="attack">The attack (from <see cref="Enemy"/>), or null for a generic 1.0× physical hit.</param>
        /// <param name="rng">Roll source for the spread.</param>
        /// <param name="tags">Hit tags override, or null (default) for the attack's data <c>tags</c> (<see cref="AttackTags"/>).</param>
        /// <param name="hitIndex">Index into a multi-hit <c>damage_mult</c> list.</param>
        public HitSpec BuildAttackSpec(EnemyAttackDef attack, IRandom rng, SkillTags? tags = null, int hitIndex = 0)
        {
            if (rng == null) throw new ArgumentNullException(nameof(rng));
            SkillTags hitTags = tags ?? AttackTags(attack);
            double avg = AttackDamage(attack, hitIndex);
            double dmg = avg * rng.Range(0.8, 1.2);
            DamageType type = attack?.DamageType != null ? GameIds.ParseDamageType(attack.DamageType) : DamageType.Physical;
            double baseCrit = _rarity >= MonsterRarity.Rare ? 5.0 : 0.0;
            HitSpec spec = HitSpec.Create(DamageByType.Of(type, dmg), hitTags, baseCrit);
            if (attack?.Ailment != null && attack.AilmentChancePct.HasValue)
                spec = spec.WithAilmentChance(GameIds.ParseAilment(attack.Ailment), attack.AilmentChancePct.Value);
            return spec;
        }

        /// <summary>
        /// Player respawned (MECHANICS 9): a living monster heals to full and clears stagger; the caller moves it
        /// back to its spawn point and clears its ailments.
        /// </summary>
        public void ResetForPlayerRespawn()
        {
            if (!IsAlive) return;
            RestoreFull();
            _staggerLeft = 0;
            _staggerImmunity = 0;
            if (_rarity == MonsterRarity.Boss) _staggerCount = 0;
            Conditions.Set(ActorConditionIds.Staggered, false);
            Conditions.Set(ConditionIds.TargetStaggered, false);
        }
    }
}
