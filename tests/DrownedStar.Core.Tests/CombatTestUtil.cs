using System;
using System.Collections.Generic;
using DrownedStar.Core.Actors;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Tests
{
    /// <summary>IRandom that returns queued NextDouble values first, then falls back to a seeded PCG32.</summary>
    internal sealed class ScriptedRandom : IRandom
    {
        private readonly Queue<double> _doubles = new Queue<double>();
        private readonly Pcg32 _fallback;

        public ScriptedRandom(ulong seed = 7, params double[] doubles)
        {
            _fallback = new Pcg32(seed);
            foreach (double d in doubles) _doubles.Enqueue(d);
        }

        public int Consumed { get; private set; }
        public void Enqueue(params double[] values) { foreach (double v in values) _doubles.Enqueue(v); }

        public uint NextUInt() => _fallback.NextUInt();
        public int NextInt(int minInclusive, int maxExclusive)
        {
            if (_doubles.Count == 0) return _fallback.NextInt(minInclusive, maxExclusive);
            Consumed++;
            return minInclusive + (int)Math.Floor(_doubles.Dequeue() * (maxExclusive - minInclusive));
        }
        public double NextDouble()
        {
            Consumed++;
            return _doubles.Count > 0 ? _doubles.Dequeue() : _fallback.NextDouble();
        }
        public double Range(double min, double max) => max == min ? min : min + (max - min) * NextDouble();
        public bool ChancePct(double percent)
        {
            if (percent <= 0) return false;
            if (percent >= 100) return true;
            return NextDouble() * 100.0 < percent;
        }
        public int WeightedIndex(IReadOnlyList<double> weights) => _fallback.WeightedIndex(weights);
        public IRandom Fork(ulong stream) => _fallback.Fork(stream);
        public RandomState GetState() => _fallback.GetState();
        public void SetState(RandomState state) => _fallback.SetState(state);
    }

    /// <summary>Shared builders for combat, sanity and actor tests.</summary>
    internal static class CombatTestUtil
    {
        private static readonly Lazy<StatRegistry> _registry = new Lazy<StatRegistry>(() => StatRegistry.FromDatabase(TestData.Db));
        public static StatRegistry Registry => _registry.Value;

        public static StatModifier M(string stat, ModifierKind kind, double v, string src = "test", SkillTags tags = SkillTags.None)
            => new StatModifier(stat, kind, v, src, tags);

        /// <summary>A bare player (no class) with the given base stats; pools full.</summary>
        public static Character BarePlayer(int level = 10, params (string stat, double value)[] bases)
        {
            var stats = new StatCollection(Registry);
            foreach (var (stat, value) in bases) stats.SetBase(stat, value);
            return new Character(TestData.Db, stats, level);
        }

        public static Monster Monster(int level, MonsterRarity rarity, string enemyId = "enemy_tidebound_dockhand", string id = "m1", bool hallucination = false)
            => Actors.Monster.Create(TestData.Db, Registry, TestData.Db.Enemies.Get(enemyId), level, rarity, id, null, hallucination);

        /// <summary>A monster with all resistances zeroed (clean arithmetic).</summary>
        public static Monster CleanMonster(int level, MonsterRarity rarity, string id = "m1")
        {
            Monster m = Monster(level, rarity, id: id);
            foreach (string s in new[] { "fire_res_pct", "cold_res_pct", "lightning_res_pct", "eldritch_res_pct", "physical_damage_reduction_pct" })
                m.Stats.SetBase(s, 0);
            return m;
        }

        public static CombatSystems NewCombat(IRandom rng, IEventBus bus = null) => new CombatSystems(TestData.Db, rng, bus ?? new EventBus());
    }
}
