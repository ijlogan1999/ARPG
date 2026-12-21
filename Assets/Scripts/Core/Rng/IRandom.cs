using System.Collections.Generic;

namespace DrownedStar.Core.Rng
{
    /// <summary>
    /// The only source of randomness in the game. Every roll (damage ranges, crits, ailments, loot,
    /// affixes, pack spawns, hallucinations) goes through an <see cref="IRandom"/> so that tests are
    /// deterministic and a seed reproduces a run. Never use <c>System.Random</c> or
    /// <c>UnityEngine.Random</c> for gameplay.
    /// </summary>
    public interface IRandom
    {
        /// <summary>Next raw 32 random bits.</summary>
        uint NextUInt();

        /// <summary>Uniform integer in [<paramref name="minInclusive"/>, <paramref name="maxExclusive"/>). Unbiased.</summary>
        int NextInt(int minInclusive, int maxExclusive);

        /// <summary>Uniform double in [0, 1).</summary>
        double NextDouble();

        /// <summary>Uniform double in [<paramref name="min"/>, <paramref name="max"/>] (MECHANICS: inclusive float rolls).</summary>
        double Range(double min, double max);

        /// <summary>True with probability <paramref name="percent"/>/100 (values ≤ 0 never, ≥ 100 always).</summary>
        bool ChancePct(double percent);

        /// <summary>Picks an index with probability proportional to its weight. Weights ≤ 0 are never picked.</summary>
        /// <exception cref="System.ArgumentException">No positive weight.</exception>
        int WeightedIndex(IReadOnlyList<double> weights);

        /// <summary>
        /// Creates an independent generator derived from this one's next output and <paramref name="stream"/>.
        /// Use one stream per system (loot, combat, AI) so adding a roll in one system does not shift the others.
        /// </summary>
        IRandom Fork(ulong stream);

        /// <summary>Snapshot of the full generator state (for saves and replays).</summary>
        RandomState GetState();

        /// <summary>Restores a state captured with <see cref="GetState"/>.</summary>
        void SetState(RandomState state);
    }

    /// <summary>Serializable generator state.</summary>
    public struct RandomState
    {
        /// <summary>Internal 64-bit state.</summary>
        public ulong State;

        /// <summary>Stream increment (always odd).</summary>
        public ulong Increment;
    }
}
