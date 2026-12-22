using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Items;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Session;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class QuestRewardTests
    {
        private static GameSession New(string classId = "zealot", int level = 6) => new GameSession(TestData.Db, classId, level, 3, new SimpleAiWorld());

        // Sets everything the quest waits for and hands it in.
        private static void Finish(GameSession s, string questId)
        {
            QuestDef q = TestData.Db.Quests.Get(questId);
            foreach (string before in q.RequiresComplete.Concat(q.RequiresActive))
                if (s.Quests.GetState(before) != QuestState.Complete) Finish(s, before);
            s.Quests.TryStart(questId);
            foreach (QuestObjective o in TestData.Db.Quests.Get(questId).Objectives) s.Quests.CompleteObjective(o.Id);
            s.Quests.TryTurnIn(questId);
            Assert.Equal(QuestState.Complete, s.Quests.GetState(questId));
        }

        [Theory]
        [InlineData("occult_scholar")]
        [InlineData("gunfighter")]
        [InlineData("zealot")]
        public void TheFirstQuestGivesAWeaponTheClassCanUse(string classId)
        {
            GameSession s = New(classId, 2);
            int before = s.Items.Inventory.Items.Count;
            Finish(s, "quest_m01_dead_mans_letter");
            ItemInstance got = s.Items.Inventory.Items.Single(i => i.Item.Kind == ItemKind.Equipment).Item;
            Assert.Equal(before + 1, s.Items.Inventory.Items.Count);
            Assert.Equal(RarityIds.Magic, got.Rarity);
            Assert.True(got.Identified);
            Assert.NotNull(s.Items.Equipment.DefaultSlotFor(got));
        }

        [Fact]
        public void ChoicesWaitThroughASaveUntilSomethingIsTaken()
        {
            GameSession a = New();
            Finish(a, "quest_m01_dead_mans_letter");
            Finish(a, "quest_m02_salt_and_silence");
            Assert.Equal(3, a.PendingRewards[0].Options.Count);
            Assert.Equal(3, a.PendingRewards[0].Options.Select(o => a.Catalog.GetBase(o).ItemClass).Distinct().Count());
            GameSession b = New();
            b.Load(a.Save());
            Assert.Equal(a.PendingRewards.Count, b.PendingRewards.Count);
            Assert.False(b.ChooseReward("nothing"));
            int bag = b.Items.Inventory.Items.Count, open = b.PendingRewards.Count;
            string id = b.PendingRewards[0].Options[1].InstanceId;
            Assert.True(b.ChooseReward(id));
            Assert.Equal(open - 1, b.PendingRewards.Count);
            Assert.Equal(bag + 1, b.Items.Inventory.Items.Count);
            while (b.PendingRewards.Count > 0) Assert.True(b.ChooseReward(b.PendingRewards[0].Options[0].InstanceId));
        }

        [Fact]
        public void TheParishRegisterHelpsForever()
        {
            GameSession a = New();
            double before = a.Player.Stats.Get("sanity_resistance_pct");
            int Reagents(GameSession s) => s.Items.Inventory.Items.Where(i => i.Item.Kind == ItemKind.Reagent).Sum(i => i.Item.StackCount);
            int reagents = Reagents(a);
            Finish(a, "quest_s04_the_parish_register");
            Assert.Equal(before + 5, a.Player.Stats.Get("sanity_resistance_pct"), 6);
            Assert.Equal(reagents + 3, Reagents(a));
            GameSession b = New();
            b.Load(a.Save());
            Assert.Equal(before + 5, b.Player.Stats.Get("sanity_resistance_pct"), 6);
        }

        [Fact]
        public void AdasNailKeepsItsNameAndItsGift()
        {
            GameSession s = New();
            Finish(s, "quest_s03_a_song_for_ada");
            ItemInstance nail = s.Items.Inventory.Items.Single(i => i.Item.GivenName != null).Item;
            Assert.Equal("Ada's Lucky Horseshoe Nail", s.Catalog.DisplayName(nail));
            Assert.Contains(s.Loot.Generator.GetModifiers(nail), m => m.Stat == "sanity_regen_per_sec" && m.Value >= 0.05);
        }

        [Fact]
        public void AFullBagDropsTheRewardAtThePlayersFeet()
        {
            GameSession s = New();
            var rng = new Rng.Pcg32(4);
            Finish(s, "quest_m01_dead_mans_letter");
            Finish(s, "quest_m02_salt_and_silence");
            while (s.Items.TryPickUp(s.Loot.Generator.CreateRite("rite_torn_page", rng))) { }
            int dropped = 0;
            s.Bus.Subscribe<Events.OnItemDropped>(_ => dropped++);
            Finish(s, "quest_s03_a_song_for_ada");
            Assert.Equal(1, dropped);
        }
    }
}
