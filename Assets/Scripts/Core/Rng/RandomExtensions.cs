using System;
using System.Collections.Generic;

namespace DrownedStar.Core.Rng
{
    /// <summary>Convenience helpers on <see cref="IRandom"/>.</summary>
    public static class RandomExtensions
    {
        /// <summary>Picks one element uniformly.</summary>
        public static T Pick<T>(this IRandom rng, IReadOnlyList<T> items)
        {
            if (items == null || items.Count == 0) throw new ArgumentException("cannot pick from an empty list");
            return items[rng.NextInt(0, items.Count)];
        }

        /// <summary>Picks one element with probability proportional to <paramref name="weightOf"/>.</summary>
        public static T PickWeighted<T>(this IRandom rng, IReadOnlyList<T> items, Func<T, double> weightOf)
        {
            var w = new double[items.Count];
            for (int i = 0; i < w.Length; i++) w[i] = weightOf(items[i]);
            return items[rng.WeightedIndex(w)];
        }

        /// <summary>Uniform integer in [<paramref name="min"/>, <paramref name="max"/>], both inclusive.</summary>
        public static int RangeInclusive(this IRandom rng, int min, int max) => rng.NextInt(min, max + 1);

        /// <summary>Fisher–Yates shuffle in place.</summary>
        public static void Shuffle<T>(this IRandom rng, IList<T> list)
        {
            for (int i = list.Count - 1; i > 0; i--)
            {
                int j = rng.NextInt(0, i + 1);
                T tmp = list[i]; list[i] = list[j]; list[j] = tmp;
            }
        }
    }
}
