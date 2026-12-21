using System;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Progression
{
    /// <summary>
    /// Builds the base stat sheet for a player class at a level, or a monster at a level and rarity. Gear,
    /// passives, statuses and sanity modifiers are added afterwards by their owners, each under its own source.
    /// </summary>
    public static class CharacterStatsFactory
    {
        /// <summary>Modifier source prefix used for class base mods (<c>class:&lt;id&gt;</c>).</summary>
        public const string ClassSourcePrefix = "class:";

        /// <summary>
        /// Player sheet: attributes = starting + per_level × (L−1) (D28); <c>max_life</c> base = base_life +
        /// life_per_level × (L−1); <c>max_will</c> likewise; <c>max_sanity</c> = base_sanity; plus class base_mods.
        /// Attribute bonuses (MECHANICS 1.3) come from the registry rules automatically.
        /// </summary>
        public static StatCollection CreatePlayer(GameDatabase db, StatRegistry registry, string classId, int level, IConditionSource conditions = null)
        {
            if (level < 1) throw new ArgumentOutOfRangeException(nameof(level));
            ClassDef c = db.Classes.Get(classId);
            var stats = new StatCollection(registry, conditions);
            ApplyClassBase(stats, c, level);
            return stats;
        }

        /// <summary>Re-applies level-dependent bases (call on level up; base_mods are unchanged).</summary>
        public static void ApplyLevel(StatCollection stats, ClassDef c, int level)
        {
            int n = level - 1;
            stats.SetBase("str", c.StartingAttributes.Str + c.AttributesPerLevel.Str * n);
            stats.SetBase("dex", c.StartingAttributes.Dex + c.AttributesPerLevel.Dex * n);
            stats.SetBase("int", c.StartingAttributes.Int + c.AttributesPerLevel.Int * n);
            stats.SetBase("max_life", c.BaseLife + c.LifePerLevel * n);
            stats.SetBase("max_will", c.BaseWill + c.WillPerLevel * n);
        }

        private static void ApplyClassBase(StatCollection stats, ClassDef c, int level)
        {
            ApplyLevel(stats, c, level);
            stats.SetBase("max_sanity", c.BaseSanity);
            string source = ClassSourcePrefix + c.Id;
            foreach (StatMod m in c.BaseMods) stats.AddModifier(StatModifier.FromData(m, source));
        }

        /// <summary>
        /// Monster sheet: <c>max_life</c> from <see cref="MonsterScaling"/>; fire/cold/lightning/eldritch resistances
        /// from the enemy's <c>resistances</c>; the enemy's <c>physical</c> entry becomes
        /// <c>physical_damage_reduction_pct</c> (armour is not modelled per enemy yet). Monster mods are added by the spawner.
        /// </summary>
        public static StatCollection CreateMonster(GameDatabase db, StatRegistry registry, EnemyDef enemy, int level, MonsterRarity rarity, IConditionSource conditions = null)
        {
            var scaling = new MonsterScaling(db);
            var stats = new StatCollection(registry, conditions);
            stats.SetBase("max_life", scaling.Life(level, rarity, enemy.LifeMult));
            ResistanceSet r = enemy.Resistances;
            stats.SetBase("fire_res_pct", r.Fire);
            stats.SetBase("cold_res_pct", r.Cold);
            stats.SetBase("lightning_res_pct", r.Lightning);
            stats.SetBase("eldritch_res_pct", r.Eldritch);
            stats.SetBase("physical_damage_reduction_pct", r.Physical);
            return stats;
        }
    }
}
