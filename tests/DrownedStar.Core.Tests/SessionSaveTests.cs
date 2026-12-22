using System;
using System.IO;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;
using DrownedStar.Core.Save;
using DrownedStar.Core.Session;
using DrownedStar.Core.Skills;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class SessionSaveTests : IDisposable
    {
        private readonly string _folder = Path.Combine(Path.GetTempPath(), "ds_saves_" + Guid.NewGuid().ToString("N"));

        public void Dispose() { if (Directory.Exists(_folder)) Directory.Delete(_folder, true); }

        private static GameSession New(string classId, int level) => new GameSession(TestData.Db, classId, level, 7, new SimpleAiWorld());

        [Theory]
        [InlineData("occult_scholar")]
        [InlineData("gunfighter")]
        [InlineData("zealot")]
        public void EverythingComesBackAfterSavingAndLoading(string classId)
        {
            GameSession a = New(classId, 9);
            a.SlotAvailableRites();
            a.CharacterName = "Eleanor Pryce";
            a.World.StartNewGame();
            a.Progression.AddXp(500);
            a.Items.Wallet.Add(1240);
            string node = TestData.Db.ConstellationData.Nodes.First(n => a.Constellation.CanAllocate(n.Id)).Id;
            Assert.True(a.Constellation.TryAllocate(node));
            var rng = new Rng.Pcg32(5);
            ItemInstance rare = a.Loot.Generator.Create("base_service_revolver", RarityIds.Rare, 9, rng);
            Assert.True(a.Items.TryPickUp(rare));
            a.Items.StashTabs[0].TryAutoPlace(a.Loot.Generator.CreateReagent("reag_loupe", 3, rng));
            a.TickSystems(1);
            a.Player.Life.Set(33);
            a.Player.SanitySystem.Lose(30, "test");

            var store = new SaveStore(_folder);
            string id = SaveStore.NewId();
            store.Write(id, a.Save());
            GameSession b = New(classId, 1);
            b.Load(store.Read(id));

            Assert.Equal("Eleanor Pryce", b.CharacterName);
            Assert.Equal(a.Progression.TotalXp, b.Progression.TotalXp);
            Assert.Equal(a.Player.Level, b.Player.Level);
            Assert.Equal(a.Items.Wallet.Dollars, b.Items.Wallet.Dollars);
            Assert.True(b.Constellation.IsAllocated(node));
            Assert.Equal(a.World.CurrentZone, b.World.CurrentZone);
            Assert.Equal(a.PlayTimeSeconds, b.PlayTimeSeconds, 6);
            Assert.Equal(33, b.Player.Life.Current, 6);
            Assert.Equal(a.Player.SanitySystem.Value, b.Player.SanitySystem.Value, 6);
            foreach (string stat in new[] { "max_life", "max_will", "armour", "evasion", "str", "dex", "int" })
                if (TestData.Db.Stats.Contains(stat)) Assert.Equal(a.Player.Stats.Get(stat), b.Player.Stats.Get(stat), 6);
            Assert.Equal(a.Player.Life.Max, b.Player.Life.Max, 6);
            Assert.Equal(rare.Affixes.Count, b.Items.Inventory.Find(rare.InstanceId).Item.Affixes.Count);
            Assert.Equal(3, b.Items.StashTabs[0].CountOf("reag_loupe"));
            for (int i = 0; i < RitePanel.SlotCount; i++) Assert.Equal(a.Skills.Panel.RiteAt(i)?.Id, b.Skills.Panel.RiteAt(i)?.Id);
            Assert.Equal(a.Skills.MainHand?.ItemClass, b.Skills.MainHand?.ItemClass);
            for (int i = 0; i < b.Items.Equipment.TonicSlotCount; i++) Assert.Equal(a.Player.Tonics.Slots[i].Tonic?.Id, b.Player.Tonics.Slots[i].Tonic?.Id);

            // A second round trip changes nothing: no bonus is applied twice.
            SaveGame first = b.Save(), second;
            GameSession c = New(classId, 1);
            c.Load(SaveSerializer.Deserialize(SaveSerializer.Serialize(first)));
            second = c.Save();
            second.SavedAtUtc = first.SavedAtUtc;
            Assert.Equal(SaveSerializer.Serialize(first), SaveSerializer.Serialize(second));
        }

        [Fact]
        public void ASaveOfAnotherClassIsRefused() =>
            Assert.Throws<SaveLoadException>(() => New("zealot", 1).Load(New("gunfighter", 3).Save()));

        [Fact]
        public void ABrokenFileFallsBackToTheVersionBefore()
        {
            var store = new SaveStore(_folder);
            GameSession s = New("zealot", 3);
            s.CharacterName = "First";
            store.Write("abc", s.Save());
            s.CharacterName = "Second";
            store.Write("abc", s.Save());
            Assert.Equal("Second", store.Read("abc").Character.Name);
            File.WriteAllText(Path.Combine(_folder, "abc.save.json"), "{ broken");
            Assert.Equal("First", store.Read("abc").Character.Name);
            File.WriteAllText(Path.Combine(_folder, "abc.save.json.bak"), "");
            SaveEntry e = Assert.Single(store.List());
            Assert.Null(e.Save);
            Assert.NotNull(e.Error);
            store.Delete("abc");
            Assert.Empty(store.List());
        }

        [Fact]
        public void TheStashIsSharedBetweenCharacters()
        {
            var store = new SaveStore(_folder);
            GameSession a = New("zealot", 3), b = New("gunfighter", 3);
            store.Write("b", b.Save());
            a.Items.StashTabs[1].TryAutoPlace(a.Loot.Generator.CreateReagent("reag_loupe", 2, new Rng.Pcg32(1)));
            store.Write("a", a.Save());
            b.Load(store.Read("b"));
            Assert.Equal(2, b.Items.StashTabs[1].CountOf("reag_loupe"));
        }

        [Fact]
        public void SettingsSurvive()
        {
            var store = new SaveStore(_folder);
            Assert.Null(store.ReadSettings());
            SettingsSave s = SettingsSave.CreateDefault(TestData.Db);
            s.Audio.Music = 0.3;
            s.Keybinds["dodge"] = new KeybindSetting { Primary = "<Keyboard>/c" };
            store.WriteSettings(s);
            Assert.Equal(0.3, store.ReadSettings().Audio.Music);
            Assert.Equal("<Keyboard>/c", store.ReadSettings().Keybinds["dodge"].Primary);
        }

        [Fact]
        public void TheShopSellsBuysAndIdentifies()
        {
            GameSession s = New("gunfighter", 5);
            VendorShop shop = s.Shop;
            Assert.Contains(shop.Stock, i => i.Kind == ItemKind.Rite);
            Assert.All(shop.Stock, i => Assert.True(shop.Pricing.BuyPrice(i) > 0, i.DefinitionId));
            ItemInstance gun = shop.Stock.First(i => i.Kind == ItemKind.Equipment);
            Assert.Equal(DealOutcome.NotEnoughMoney, shop.Buy(gun));
            long price = shop.Pricing.BuyPrice(gun);
            s.Items.Wallet.Set(price + 100);
            int before = s.Items.Inventory.Items.Count, stock = shop.Stock.Count;
            Assert.Equal(DealOutcome.Done, shop.Buy(gun));
            Assert.Equal(100, s.Items.Wallet.Dollars);
            Assert.Equal(stock - 1, shop.Stock.Count);
            Assert.Equal(before + 1, s.Items.Inventory.Items.Count);

            ItemInstance mine = s.Items.Inventory.Items.Last().Item;
            long paid = shop.Pricing.SellPrice(mine);
            Assert.True(paid < price);
            Assert.Equal(DealOutcome.Done, shop.Sell(mine.InstanceId));
            Assert.Equal(100 + paid, s.Items.Wallet.Dollars);
            Assert.Equal(DealOutcome.Done, shop.BuyBack(0));
            Assert.Equal(100, s.Items.Wallet.Dollars);
            Assert.True(s.Items.Inventory.Contains(mine.InstanceId));

            mine.Identified = false;
            Assert.Equal(DealOutcome.Done, shop.IdentifyAll(out _));
            Assert.True(mine.Identified);
            Assert.Equal(DealOutcome.NotForSale, shop.IdentifyAll(out _));
        }
    }
}
