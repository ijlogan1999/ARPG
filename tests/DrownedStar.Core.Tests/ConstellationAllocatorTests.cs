using System;
using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.Data;
using DrownedStar.Core.Progression;
using DrownedStar.Core.Save;
using DrownedStar.Core.Stats;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class ConstellationAllocatorTests
    {
        private static GameDatabase Db => TestData.Db;
        private static readonly StatRegistry Registry = StatRegistry.FromDatabase(TestData.Db);

        private static ConstellationAllocator Make(string classId, int points, out StatCollection stats, Func<bool> canRespec = null)
        {
            stats = new StatCollection(Registry);
            return new ConstellationAllocator(Db, classId, stats, () => points, canRespec);
        }

        // CONSTELLATION.md §4 "Reachability (validated)": points to reach each keystone from each class start.
        [Theory]
        [InlineData("occult_scholar", "node_s_start", "node_s_ks", 8)]
        [InlineData("occult_scholar", "node_s_start", "node_sg_ks", 9)]
        [InlineData("occult_scholar", "node_s_start", "node_sz_ks", 9)]
        [InlineData("occult_scholar", "node_s_start", "node_gz_ks", 12)]
        [InlineData("occult_scholar", "node_s_start", "node_g_ks", 13)]
        [InlineData("occult_scholar", "node_s_start", "node_z_ks", 13)]
        [InlineData("gunfighter", "node_g_start", "node_g_ks", 8)]
        [InlineData("gunfighter", "node_g_start", "node_sg_ks", 9)]
        [InlineData("gunfighter", "node_g_start", "node_gz_ks", 9)]
        [InlineData("gunfighter", "node_g_start", "node_sz_ks", 12)]
        [InlineData("gunfighter", "node_g_start", "node_s_ks", 13)]
        [InlineData("gunfighter", "node_g_start", "node_z_ks", 13)]
        [InlineData("zealot", "node_z_start", "node_z_ks", 8)]
        [InlineData("zealot", "node_z_start", "node_gz_ks", 9)]
        [InlineData("zealot", "node_z_start", "node_sz_ks", 9)]
        [InlineData("zealot", "node_z_start", "node_sg_ks", 12)]
        [InlineData("zealot", "node_z_start", "node_s_ks", 13)]
        [InlineData("zealot", "node_z_start", "node_g_ks", 13)]
        public void KeystoneCostsMatchDesignDoc(string classId, string start, string keystone, int cost)
        {
            ConstellationAllocator a = Make(classId, 16, out _);
            Assert.Equal(start, a.StartNode);
            List<string> path = a.PathTo(keystone);
            Assert.NotNull(path);
            Assert.Equal(cost, path.Count);
            Assert.Equal(keystone, path[path.Count - 1]);
            foreach (string n in path) Assert.False(a.IsBlocked(n), "path passes through a blocked start " + n);
        }

        [Theory]
        [InlineData("occult_scholar", "node_s_ks", "keystone_unbound_mind")]
        [InlineData("gunfighter", "node_g_ks", "keystone_dead_mans_hand")]
        [InlineData("zealot", "node_z_ks", "keystone_unbending_vow")]
        public void EachClassReachesItsKeystoneWithEightPointsAndGetsTheFlag(string classId, string keystone, string flag)
        {
            ConstellationAllocator a = Make(classId, 8, out StatCollection stats);
            Assert.False(stats.IsSet(flag));
            Assert.True(a.TryAllocatePath(keystone));
            Assert.Equal(0, a.PointsAvailable);
            Assert.Equal(9, a.Allocated.Count);
            Assert.Equal(new[] { keystone }, a.AllocatedKeystones);
            Assert.Contains(flag, a.KeystoneFlags);
            Assert.True(stats.IsSet(flag));
            // Each step was a legal single allocation: every node is adjacent to an earlier one.
            var seen = new HashSet<string>();
            foreach (string n in a.Allocated)
            {
                if (seen.Count > 0) Assert.Contains(Db.Constellation.Neighbours(n), x => seen.Contains(x));
                seen.Add(n);
            }
        }

        [Fact]
        public void SixteenPointsAreNotEnoughForThirteenPlusEightButAreForTwoNeighbourKeystones()
        {
            ConstellationAllocator a = Make("occult_scholar", 16, out _);
            Assert.True(a.TryAllocatePath("node_s_ks"));
            List<string> second = a.PathTo("node_sg_ks");
            Assert.Equal(5, second.Count); // CONSTELLATION.md §4: two keystones in one build cost 13
            Assert.True(a.TryAllocatePath("node_sg_ks"));
            Assert.Equal(3, a.PointsAvailable);
            Assert.False(a.TryAllocatePath("node_g_ks"), "a third far keystone must not fit in 3 points");
            Assert.Equal(3, a.PointsAvailable);
        }

        [Fact]
        public void InvalidAllocationsAreRejected()
        {
            ConstellationAllocator a = Make("gunfighter", 3, out StatCollection stats);
            Assert.False(a.TryAllocate("node_g_ks"), "not adjacent");
            Assert.False(a.TryAllocate("node_g_start"), "already allocated");
            Assert.False(a.TryAllocate("node_does_not_exist"));
            Assert.False(a.TryAllocate(null));
            Assert.False(a.TryAllocate("node_s_start"), "D62 other start");
            Assert.False(a.TryAllocate("node_z_start"), "D62 other start");
            string first = Db.Constellation.Neighbours("node_g_start").First(n => !a.IsBlocked(n));
            Assert.True(a.TryAllocate(first));
            Assert.False(a.TryAllocate(first), "twice");
            Assert.Equal(2, a.PointsAvailable);
            Assert.True(stats.AllModifiers().All(m => m.Source == first));
        }

        [Fact]
        public void OtherStartsCannotBeAllocatedEvenWhenAdjacent()
        {
            // Walk the scholar toward the gunfighter wedge until a node next to node_g_start is allocated.
            ConstellationAllocator a = Make("occult_scholar", 40, out _);
            string neighbourOfGStart = Db.Constellation.Neighbours("node_g_start").OrderBy(n => a.PathTo(n)?.Count ?? 999).First();
            Assert.True(a.TryAllocatePath(neighbourOfGStart));
            Assert.False(a.CanAllocate("node_g_start"));
            Assert.Null(a.PathTo("node_g_start"));
            Assert.All(Db.ConstellationData.Nodes.Where(n => n.ClassStart != null && n.ClassStart != "occult_scholar"), n => Assert.True(a.IsBlocked(n.Id)));
        }

        [Fact]
        public void OutOfPointsBlocksAllocation()
        {
            int points = 1;
            var stats = new StatCollection(Registry);
            var a = new ConstellationAllocator(Db, "zealot", stats, () => points);
            string[] ns = Db.Constellation.Neighbours("node_z_start").Where(n => !a.IsBlocked(n)).ToArray();
            Assert.True(a.TryAllocate(ns[0]));
            Assert.False(a.CanAllocate(ns[1]));
            points = 2; // level up
            Assert.True(a.TryAllocate(ns[1]));
            Assert.Equal(2, a.PointsSpent);
        }

        [Fact]
        public void RefundsKeepTheTreeConnectedAndRemoveMods()
        {
            ConstellationAllocator a = Make("zealot", 16, out StatCollection stats);
            Assert.True(a.TryAllocatePath("node_z_ks"));
            List<string> chain = a.Allocated.ToList();
            string middle = chain[3];
            Assert.False(a.TryRefund(middle), "would disconnect the keystone");
            Assert.False(a.TryRefund("node_z_start"), "start is never refunded");
            Assert.False(a.TryRefund("node_s_ks"), "not allocated");
            Assert.True(stats.IsSet("keystone_unbending_vow"));
            Assert.True(a.TryRefund("node_z_ks"), "leaf refunds");
            Assert.False(stats.IsSet("keystone_unbending_vow"));
            Assert.DoesNotContain(stats.AllModifiers(), m => m.Source == "node_z_ks");
            Assert.Equal(9, a.PointsAvailable);
            // Peel the chain from the end; each step must be legal.
            for (int i = chain.Count - 2; i >= 1; i--) Assert.True(a.TryRefund(chain[i]), chain[i]);
            Assert.Equal(16, a.PointsAvailable);
            Assert.Empty(stats.AllModifiers());
        }

        [Fact]
        public void RefundOfAJunctionThatHasAnotherRouteIsAllowed()
        {
            // Allocate two branches from the start, then refund one branch's first node only when its child is gone.
            ConstellationAllocator a = Make("gunfighter", 16, out _);
            string[] first = Db.Constellation.Neighbours("node_g_start").Where(n => !a.IsBlocked(n)).ToArray();
            Assert.True(first.Length >= 2);
            Assert.True(a.TryAllocate(first[0]));
            Assert.True(a.TryAllocate(first[1]));
            string child = Db.Constellation.Neighbours(first[0]).First(n => !a.IsAllocated(n) && !a.IsBlocked(n));
            Assert.True(a.TryAllocate(child));
            Assert.Equal(Db.Constellation.Neighbours(child).Any(n => n != first[0] && a.IsAllocated(n)), a.CanRefund(first[0]));
            Assert.True(a.CanRefund(child));
            Assert.True(a.TryRefund(child));
            Assert.True(a.CanRefund(first[0]));
        }

        [Fact]
        public void RespecOnlyInTown()
        {
            bool inTown = false;
            ConstellationAllocator a = Make("occult_scholar", 4, out StatCollection stats, () => inTown);
            Assert.True(a.TryAllocatePath("node_s_ks") == false); // 8 points needed
            string n = Db.Constellation.Neighbours("node_s_start").First(x => !a.IsBlocked(x));
            Assert.True(a.TryAllocate(n), "allocation is allowed anywhere");
            Assert.False(a.TryRefund(n));
            Assert.Throws<InvalidOperationException>(() => a.RefundAll());
            inTown = true;
            a.RefundAll();
            Assert.Equal(new[] { "node_s_start" }, a.Allocated);
            Assert.Equal(4, a.PointsAvailable);
            Assert.Empty(stats.AllModifiers());
        }

        [Fact]
        public void PointBudgetIsSixteenAtLevelFifteenWithBothQuestPoints()
        {
            var rules = new XpRules(Db);
            Assert.Equal(0, PassivePoints.Total(rules, 1, 0));
            Assert.Equal(14, PassivePoints.Total(rules, 15, 0));
            Assert.Equal(16, PassivePoints.Total(rules, 15, 2));
            Assert.Equal(Db.ConstellationData.PointsAvailableInSlice, PassivePoints.Total(rules, rules.SliceCap, 2));
        }

        [Fact]
        public void SaveRoundTripRestoresNodesAndMods()
        {
            ConstellationAllocator a = Make("gunfighter", 16, out StatCollection stats);
            Assert.True(a.TryAllocatePath("node_gz_ks"));
            var save = new SaveGame();
            a.WriteTo(save);
            SaveGame loaded = SaveSerializer.Deserialize(SaveSerializer.Serialize(save));

            ConstellationAllocator b = Make("gunfighter", 16, out StatCollection stats2);
            b.ReadFrom(loaded);
            Assert.Equal(a.Allocated.OrderBy(x => x), b.Allocated.OrderBy(x => x));
            Assert.Equal(a.PointsAvailable, b.PointsAvailable);
            Assert.True(stats2.IsSet("keystone_dry_law"));
            Assert.Equal(stats.Get("life_regen_pct"), stats2.Get("life_regen_pct"));
        }

        [Fact]
        public void BadSavesAreRejected()
        {
            ConstellationAllocator a = Make("gunfighter", 16, out _);
            var save = new SaveGame();
            save.Character.AllocatedNodes = new List<string> { "node_g_start", "node_g_ks" };
            Assert.Throws<InvalidOperationException>(() => a.ReadFrom(save));
            Assert.Equal(new[] { "node_g_start" }, a.Allocated);
            save.Character.AllocatedNodes = new List<string> { "node_g_start", "node_s_start" };
            Assert.Throws<InvalidOperationException>(() => a.ReadFrom(save));
            save.Character.AllocatedNodes = new List<string> { "node_nope" };
            Assert.Throws<InvalidOperationException>(() => a.ReadFrom(save));
            ConstellationAllocator poor = Make("gunfighter", 2, out _);
            ConstellationAllocator rich = Make("gunfighter", 8, out _);
            rich.TryAllocatePath("node_g_ks");
            rich.WriteTo(save);
            Assert.Throws<InvalidOperationException>(() => poor.ReadFrom(save));
        }

        [Fact]
        public void UnknownClassThrows()
        {
            Assert.Throws<ArgumentException>(() => new ConstellationAllocator(Db, "bard", null, () => 0));
        }
    }
}
