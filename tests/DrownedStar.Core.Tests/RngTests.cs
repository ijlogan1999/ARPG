using System;
using System.Linq;
using DrownedStar.Core.Rng;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class RngTests
    {
        [Fact]
        public void MatchesPcg32ReferenceOutput()
        {
            // pcg32-demo (pcg-c-basic): pcg32_srandom_r(&rng, 42u, 54u)
            var rng = new Pcg32(42, 54);
            uint[] expected = { 0xa15c02b7, 0x7b47f409, 0xba1d3330, 0x83d2f293, 0xbfa4784b, 0xcbed606e };
            foreach (uint e in expected) Assert.Equal(e, rng.NextUInt());
        }

        [Fact]
        public void SameSeedSameSequence_StateRoundTrips()
        {
            var a = new Pcg32(1234);
            var b = new Pcg32(1234);
            for (int i = 0; i < 100; i++) Assert.Equal(a.NextUInt(), b.NextUInt());
            RandomState s = a.GetState();
            double x1 = a.NextDouble();
            var c = new Pcg32(s);
            Assert.Equal(x1, c.NextDouble());
        }

        [Fact]
        public void BoundsAreRespected()
        {
            var rng = new Pcg32(7);
            for (int i = 0; i < 10000; i++)
            {
                int n = rng.NextInt(-3, 4);
                Assert.InRange(n, -3, 3);
                double d = rng.NextDouble();
                Assert.True(d >= 0 && d < 1);
                double r = rng.Range(12, 14.5);
                Assert.InRange(r, 12, 14.5);
            }
            Assert.Equal(5.0, rng.Range(5, 5));
            Assert.False(rng.ChancePct(0));
            Assert.True(rng.ChancePct(100));
            Assert.Throws<ArgumentException>(() => rng.NextInt(3, 3));
        }

        [Fact]
        public void WeightedIndexFollowsWeights()
        {
            var rng = new Pcg32(99);
            var counts = new int[3];
            double[] w = { 1, 0, 3 };
            for (int i = 0; i < 40000; i++) counts[rng.WeightedIndex(w)]++;
            Assert.Equal(0, counts[1]);
            Assert.InRange(counts[2] / (double)counts[0], 2.8, 3.2);
            Assert.Throws<ArgumentException>(() => rng.WeightedIndex(new double[] { 0, -1 }));
        }

        [Fact]
        public void ForkedStreamsAreIndependentAndDeterministic()
        {
            var a = new Pcg32(5).Fork(1);
            var b = new Pcg32(5).Fork(1);
            var c = new Pcg32(5).Fork(2);
            var sa = Enumerable.Range(0, 8).Select(_ => a.NextUInt()).ToArray();
            Assert.Equal(sa, Enumerable.Range(0, 8).Select(_ => b.NextUInt()).ToArray());
            Assert.NotEqual(sa, Enumerable.Range(0, 8).Select(_ => c.NextUInt()).ToArray());
        }

        [Fact]
        public void ShuffleIsAPermutation()
        {
            var list = Enumerable.Range(0, 50).ToList();
            new Pcg32(3).Shuffle(list);
            Assert.Equal(Enumerable.Range(0, 50), list.OrderBy(x => x));
            Assert.NotEqual(Enumerable.Range(0, 50), list);
        }
    }
}
