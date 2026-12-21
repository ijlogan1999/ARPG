using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using Xunit;
using Xunit.Abstractions;

namespace DrownedStar.Core.Tests
{
    /// <summary>Pack planning and spawning, group aggro, monster mods, and the 60 s pack duel.</summary>
    public class AiPackTests
    {
        private readonly ITestOutputHelper _out;
        public AiPackTests(ITestOutputHelper output) { _out = output; }

        private static Position3 P(float x, float z) => new Position3(x, 0, z);

        [Fact]
        public void RareTemplatesGetALeaderWithRarityModsAndAName()
        {
            var spawner = new PackSpawner(TestData.Db);
            MonsterRarityDef rare = TestData.Db.MonsterRarities.Get("rare");
            for (ulong seed = 1; seed <= 20; seed++)
            {
                PackPlan plan = spawner.Plan("rk_rare_dockhand", "z02_saltworks", 6, 0, 0, new Rng.Pcg32(seed, 1));
                Assert.Equal(MonsterRarity.Rare, plan.PackRarity);
                Assert.Equal(4, plan.Members.Count);
                PackMemberPlan leader = plan.Members[0];
                Assert.True(leader.IsLeader);
                Assert.Equal(MonsterRarity.Rare, leader.Rarity);
                Assert.InRange(leader.Mods.Count, (int)rare.RandomModsMin, (int)rare.RandomModsMax);
                Assert.Equal(leader.Mods.Count, new HashSet<MonsterModDef>(leader.Mods).Count);
                Assert.False(string.IsNullOrEmpty(leader.Name));
                foreach (MonsterModDef m in leader.Mods)
                    if (m.MinZone != null)
                        Assert.True(TestData.Db.MonsterModsData.ZoneOrder.IndexOf(m.MinZone) <= TestData.Db.MonsterModsData.ZoneOrder.IndexOf("z02_saltworks"));
            }
        }

        [Fact]
        public void MagicPacksShareOneModAndCapMagicMembers()
        {
            var spawner = new PackSpawner(TestData.Db);
            int cap = (int)TestData.Db.Progression.PackRules.MagicPackMaxMembers;
            PackPlan plan = spawner.Plan("pk_husk_crowd", "z03_hollow_fields", 9, 100, 0, new Rng.Pcg32(4, 1));
            Assert.Equal(MonsterRarity.Magic, plan.PackRarity);
            int magic = 0;
            MonsterModDef shared = null;
            foreach (PackMemberPlan m in plan.Members)
            {
                if (m.Rarity != MonsterRarity.Magic) { Assert.Empty(m.Mods); continue; }
                magic++;
                Assert.Single(m.Mods);
                shared = shared ?? m.Mods[0];
                Assert.Same(shared, m.Mods[0]);
            }
            Assert.Equal(System.Math.Min(cap, plan.Members.Count), magic);
        }

        [Fact]
        public void ForcedRareReplacesOneMemberWithTheLeader()
        {
            var spawner = new PackSpawner(TestData.Db);
            PackPlan normal = spawner.Plan("pk_gutter_spitter", "z02_saltworks", 6, 0, 0, new Rng.Pcg32(5, 1));
            PackPlan rare = spawner.Plan("pk_gutter_spitter", "z02_saltworks", 6, 0, 0, new Rng.Pcg32(5, 1), forceRare: true);
            Assert.Equal(normal.Members.Count, rare.Members.Count);
            Assert.True(rare.Members[0].IsLeader);
            Assert.Equal("enemy_gill_gutter", rare.Members[0].Enemy.Id);
        }

        [Fact]
        public void SpawnedPackAppliesModsAndEscortLeashAndAggroesTogether()
        {
            var k = new AiTestKit(21, "z02_saltworks");
            k.World.PlayerPosition = P(0, 40);
            PackPlan plan = k.Director.Packs.Plan("rk_rare_dockhand", "z02_saltworks", 6, 0, 0, new Rng.Pcg32(6, 1));
            AiPack pack = k.Director.SpawnPack(plan, P(0, 0));
            Assert.Equal(12, pack.EscortLeash, 6);
            Assert.Same(pack.Leader, pack.Members[0]);
            Assert.Equal(plan.Members[0].Mods.Count, pack.Leader.Mods.Count);
            Assert.Equal(MonsterRarity.Rare, pack.Leader.Monster.Rarity);
            k.Run(1);
            foreach (AiAgent a in pack.Members) Assert.Equal(AiState.Dormant, a.State);

            // Hitting one wakes the pack (call radius 10 m).
            k.World.PlayerPosition = P(0, 25);
            k.Director.NotifyMonsterHit(pack.Members[2]);
            k.Run(3);
            foreach (AiAgent a in pack.Members) Assert.True(a.Engaged, a + " should have joined");
            Assert.True(pack.Aggroed);
        }

        [Fact]
        public void KindredAuraBuffsNearbyPackmates()
        {
            var k = new AiTestKit(22, "z02_saltworks");
            k.World.PlayerPosition = P(0, 40);
            PackPlan plan = k.Director.Packs.Plan("pk_dockhand_shamble", "z02_saltworks", 6, 0, 0, new Rng.Pcg32(7, 1));
            plan.Members[0].Rarity = MonsterRarity.Magic;
            plan.Members[0].Mods.Add(TestData.Db.MonsterMods.Get("mod_kindred"));
            AiPack pack = k.Director.SpawnPack(plan, P(0, 0));
            k.Run(0.5);
            for (int i = 1; i < pack.Members.Count; i++) Assert.True(pack.HasKindred(pack.Members[i]));
            Assert.False(pack.HasKindred(pack.Members[0]));
            Assert.True(pack.Members[1].Monster.Stats.Get("damage_pct") > 0);
        }

        [Fact]
        public void EliteAndFixedZonePacksPlanFromZoneData()
        {
            var spawner = new PackSpawner(TestData.Db);
            int planned = 0;
            foreach (ZoneDef z in TestData.Db.Zones)
            {
                if (z.FixedPacks != null)
                    foreach (ZoneFixedPack f in z.FixedPacks) { Assert.NotEmpty(spawner.PlanFixed(z, f, new Rng.Pcg32(1, 1)).Members); planned++; }
                if (z.ElitePacks != null)
                    foreach (ZoneElitePack e in z.ElitePacks)
                    {
                        PackPlan p = spawner.PlanElite(z, e, new Rng.Pcg32(1, 1));
                        Assert.Equal(MonsterRarity.Rare, p.PackRarity);
                        planned++;
                    }
            }
            _out.WriteLine("planned " + planned + " zone packs");
            Assert.True(planned > 0);
        }

        [Fact]
        public void NormalPackVersusReferencePlayerFor60SecondsIsStableAndDeterministic()
        {
            AiHarnessStats a = Duel(1234), b = Duel(1234);
            _out.WriteLine(a.ToString());
            Assert.Equal(a.ToString(), b.ToString());
            Assert.True(a.Telegraphs > 0 && a.AttackRequests > 0, "the pack fought");
            Assert.True(a.Kills >= 4, "the reference player kills a normal pack within 60 s: " + a);
            Assert.True(a.HitsLanded > 0);
        }

        private static AiHarnessStats Duel(ulong seed)
        {
            var h = new AiCombatHarness(TestData.Db, CombatTestUtil.Registry, "gunfighter", 5, seed);
            h.Director.ZoneId = "z01_rail_cut";
            var audit = new TelegraphAudit();
            PackPlan plan = h.Director.Packs.Plan("pk_dockhand_spitter", "z01_rail_cut", 5, 0, 0, new Rng.Pcg32(seed, 9));
            AiPack pack = h.Director.SpawnPack(plan, P(0, 9));
            for (int i = 0; i < 1200; i++)
            {
                h.Step(0.05);
                audit.Record(h.Director);
            }
            audit.AssertClean();
            Assert.Equal(plan.Members.Count, pack.Members.Count);
            return h.Stats;
        }
    }
}
