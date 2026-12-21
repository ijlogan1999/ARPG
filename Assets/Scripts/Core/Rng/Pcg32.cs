using System;
using System.Collections.Generic;

namespace DrownedStar.Core.Rng
{
    /// <summary>
    /// PCG32 (XSH-RR, 64-bit state, selectable stream) by M. E. O'Neill, pcg-random.org.
    /// Small, fast, statistically strong and identical on every platform, which makes it suitable
    /// for saves and replays. Output matches the reference <c>pcg32_srandom_r(seed, seq)</c>.
    /// </summary>
    public sealed class Pcg32 : IRandom
    {
        private const ulong Multiplier = 6364136223846793005UL;
        private ulong _state;
        private ulong _inc;

        /// <summary>Seeds the generator. Same (seed, stream) gives the same sequence everywhere.</summary>
        public Pcg32(ulong seed, ulong stream = 0xda3e39cb94b95bdbUL)
        {
            Seed(seed, stream);
        }

        /// <summary>Creates a generator from a saved state.</summary>
        public Pcg32(RandomState state)
        {
            SetState(state);
        }

        private void Seed(ulong seed, ulong stream)
        {
            _state = 0UL;
            _inc = (stream << 1) | 1UL;
            NextUInt();
            _state += seed;
            NextUInt();
        }

        /// <inheritdoc/>
        public uint NextUInt()
        {
            ulong old = _state;
            _state = unchecked(old * Multiplier + _inc);
            uint xorshifted = (uint)(((old >> 18) ^ old) >> 27);
            int rot = (int)(old >> 59);
            return (xorshifted >> rot) | (xorshifted << ((-rot) & 31));
        }

        /// <summary>Uniform integer in [0, <paramref name="bound"/>) without modulo bias.</summary>
        public uint NextUInt(uint bound)
        {
            if (bound == 0) throw new ArgumentOutOfRangeException(nameof(bound), "bound must be > 0");
            uint threshold = unchecked((uint)-bound) % bound;
            while (true)
            {
                uint r = NextUInt();
                if (r >= threshold) return r % bound;
            }
        }

        /// <inheritdoc/>
        public int NextInt(int minInclusive, int maxExclusive)
        {
            if (maxExclusive <= minInclusive)
                throw new ArgumentException("maxExclusive (" + maxExclusive + ") must be greater than minInclusive (" + minInclusive + ")");
            uint span = (uint)((long)maxExclusive - minInclusive);
            return (int)(minInclusive + (long)NextUInt(span));
        }

        /// <inheritdoc/>
        public double NextDouble()
        {
            // 53 random bits -> [0, 1)
            ulong hi = NextUInt();
            ulong lo = NextUInt();
            ulong bits = ((hi << 32) | lo) >> 11;
            return bits * (1.0 / 9007199254740992.0);
        }

        /// <inheritdoc/>
        public double Range(double min, double max)
        {
            if (max < min) throw new ArgumentException("max (" + max + ") < min (" + min + ")");
            if (max == min) return min;
            // Closed interval: draw 53 bits over 2^53 - 1 so both ends are reachable.
            ulong hi = NextUInt();
            ulong lo = NextUInt();
            ulong bits = ((hi << 32) | lo) >> 11;
            double t = bits * (1.0 / 9007199254740991.0);
            return min + (max - min) * t;
        }

        /// <inheritdoc/>
        public bool ChancePct(double percent)
        {
            if (percent <= 0) return false;
            if (percent >= 100) return true;
            return NextDouble() * 100.0 < percent;
        }

        /// <inheritdoc/>
        public int WeightedIndex(IReadOnlyList<double> weights)
        {
            if (weights == null) throw new ArgumentNullException(nameof(weights));
            double total = 0;
            for (int i = 0; i < weights.Count; i++) if (weights[i] > 0) total += weights[i];
            if (total <= 0) throw new ArgumentException("WeightedIndex needs at least one positive weight");
            double roll = NextDouble() * total;
            int last = -1;
            for (int i = 0; i < weights.Count; i++)
            {
                if (weights[i] <= 0) continue;
                last = i;
                roll -= weights[i];
                if (roll < 0) return i;
            }
            return last; // floating-point edge
        }

        /// <inheritdoc/>
        public IRandom Fork(ulong stream)
        {
            ulong seed = ((ulong)NextUInt() << 32) | NextUInt();
            return new Pcg32(seed, stream);
        }

        /// <inheritdoc/>
        public RandomState GetState() => new RandomState { State = _state, Increment = _inc };

        /// <inheritdoc/>
        public void SetState(RandomState state)
        {
            if ((state.Increment & 1UL) == 0) throw new ArgumentException("PCG32 increment must be odd (corrupt RandomState)");
            _state = state.State;
            _inc = state.Increment;
        }
    }
}
