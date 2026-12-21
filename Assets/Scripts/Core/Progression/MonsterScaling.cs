using System;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;

namespace DrownedStar.Core.Progression
{
    /// <summary>
    /// Monster numbers: <c>progression.monster_scaling[level] × monster_rarities[rarity] × enemy archetype mult</c>
    /// (DATA_SCHEMA progression.json, MECHANICS 2.7, 3.1, 11).
    /// </summary>
    public sealed class MonsterScaling
    {
        private readonly GameDatabase _db;

        /// <summary>Creates the rules over loaded data.</summary>
        public MonsterScaling(GameDatabase db) { _db = db ?? throw new ArgumentNullException(nameof(db)); }

        private MonsterRarityDef R(MonsterRarity r) => _db.MonsterRarities.Get(r.ToId());

        /// <summary>Maximum Life.</summary>
        public double Life(int level, MonsterRarity rarity, double enemyLifeMult = 1.0) =>
            _db.GetMonsterScaling(level).Life * R(rarity).LifeMult * enemyLifeMult;

        /// <summary>Average hit before the attack's own <c>damage_mult</c> and the ±20 % spread.</summary>
        public double Damage(int level, MonsterRarity rarity, double enemyDamageMult = 1.0) =>
            _db.GetMonsterScaling(level).Damage * R(rarity).DamageMult * enemyDamageMult;

        /// <summary>One attack's average hit: <c>Damage(level, rarity, enemy) × attack.damage_mult</c>.</summary>
        public double AttackDamage(int level, MonsterRarity rarity, EnemyDef enemy, double attackDamageMult) =>
            Damage(level, rarity, enemy.DamageMult) * attackDamageMult;

        /// <summary>Accuracy (evasion formula input).</summary>
        public double Accuracy(int level) => _db.GetMonsterScaling(level).Accuracy;

        /// <summary>Reference armour for the level (armoured archetypes scale it; no per-enemy field exists yet).</summary>
        public double ArmourRef(int level) => _db.GetMonsterScaling(level).ArmourRef;

        /// <summary>Ailment threshold: <c>table × rarity.ailment_threshold_mult</c> (MECHANICS 3.1).</summary>
        public double AilmentThreshold(int level, MonsterRarity rarity) =>
            _db.GetMonsterScaling(level).AilmentThreshold * R(rarity).AilmentThresholdMult;

        /// <summary>Ailment duration multiplier for the rarity (normal 1.0 … boss 0.5).</summary>
        public double AilmentDurationMult(MonsterRarity rarity) => R(rarity).AilmentDurationMult;
    }
}
