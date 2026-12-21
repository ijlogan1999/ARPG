using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;
using DrownedStar.Core.Progression;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Save;
using DrownedStar.Core.Stats;
using Newtonsoft.Json;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class ItemSaveTests
    {
        private static readonly StatRegistry Registry = StatRegistry.FromDatabase(TestData.Db);

        [Fact]
        public void InventoryEquipmentStashWallet_RoundTripThroughSaveSerializer()
        {
            var gen = ItemFixtures.Gen;
            var rng = new Pcg32(77);
            StatCollection stats = CharacterStatsFactory.CreatePlayer(TestData.Db, Registry, "gunfighter", 12);
            var pi = new PlayerItems(ItemFixtures.Catalog, stats);
            pi.Wallet.Add(1234);

            ItemInstance gun = gen.CreateFromBase(TestData.Db.ItemBases.Get("base_service_revolver"), RarityIds.Rare, 12, rng);
            gun.Identified = true;
            ItemInstance uniq = gen.CreateUnique("uniq_the_undertakers_frock", 12, rng);
            uniq.Identified = true;
            uniq.HueTouched = true;
            uniq.HueImplicit = new AffixRoll { AffixId = "reag_hue_shard", Tier = 2, Values = { 10 } };
            Assert.True(pi.Equipment.Equip(gun, EquipmentSlot.MainHand, 12).Success);
            Assert.True(pi.Equipment.Equip(uniq, EquipmentSlot.Body, 12).Success);
            pi.Equipment.SetTonic(0, gen.CreateTonic("base_tonic_restorative_small", RarityIds.Magic, 5, rng));
            pi.Inventory.TryPlace(gen.CreateReagent("reag_loupe", 17, rng), 3, 1);
            pi.Inventory.TryPlace(gen.CreateFromBase(TestData.Db.ItemBases.Get("base_railway_sledge"), RarityIds.Magic, 9, rng), 10, 0);
            pi.Inventory.TryAutoPlace(gen.CreateRite("rite_coach_gun_blast", rng));
            pi.StashTabs[2].TryPlace(gen.CreateUnique("uniq_keepers_prism", 4, rng), 11, 11);
            double lifeBefore = stats.Get("max_life"), armourBefore = stats.Get("armour");

            var save = new SaveGame();
            pi.WriteTo(save);
            string json = SaveSerializer.Serialize(save);
            SaveGame loaded = SaveSerializer.Deserialize(json);

            StatCollection stats2 = CharacterStatsFactory.CreatePlayer(TestData.Db, Registry, "gunfighter", 12);
            var pi2 = new PlayerItems(ItemFixtures.Catalog, stats2);
            pi2.ReadFrom(loaded);

            Assert.Equal(1234, pi2.Wallet.Dollars);
            Assert.Equal(JsonConvert.SerializeObject(pi.Inventory.Snapshot()), JsonConvert.SerializeObject(pi2.Inventory.Snapshot()));
            Assert.Equal(JsonConvert.SerializeObject(pi.Equipment.SnapshotSlots()), JsonConvert.SerializeObject(pi2.Equipment.SnapshotSlots()));
            Assert.Equal(JsonConvert.SerializeObject(pi.Equipment.SnapshotTonics()), JsonConvert.SerializeObject(pi2.Equipment.SnapshotTonics()));
            Assert.Equal(4, pi2.StashTabs.Count);
            Assert.Equal("uniq_keepers_prism", pi2.StashTabs[2].GetAt(11, 11).UniqueId);
            Assert.Equal(17, pi2.Inventory.GetAt(3, 1).StackCount);
            Assert.True(pi2.Equipment.Get(EquipmentSlot.Body).HueTouched);
            Assert.Equal(10, pi2.Equipment.Get(EquipmentSlot.Body).HueImplicit.Values[0]);
            // Modifiers re-applied on load.
            Assert.Equal(lifeBefore, stats2.Get("max_life"), 6);
            Assert.Equal(armourBefore, stats2.Get("armour"), 6);
            // Re-saving gives identical JSON.
            var save2 = new SaveGame();
            pi2.WriteTo(save2);
            Assert.Equal(JsonConvert.SerializeObject(save.Character), JsonConvert.SerializeObject(save2.Character));
            Assert.Equal(JsonConvert.SerializeObject(save.Stash), JsonConvert.SerializeObject(save2.Stash));
        }

        [Fact]
        public void CorruptPlacement_FailsLoudly()
        {
            var gen = ItemFixtures.Gen;
            var rng = new Pcg32(1);
            var save = new SaveGame();
            ItemInstance a = gen.CreateFromBase(TestData.Db.ItemBases.Get("base_dockers_pea_coat"), RarityIds.Common, 1, rng);
            ItemInstance b = gen.CreateFromBase(TestData.Db.ItemBases.Get("base_iron_ring"), RarityIds.Common, 1, rng);
            save.Character.Inventory.Add(new GridPlacement { X = 0, Y = 0, Item = a });
            save.Character.Inventory.Add(new GridPlacement { X = 1, Y = 1, Item = b });
            var pi = new PlayerItems(ItemFixtures.Catalog, null);
            var ex = Assert.Throws<System.InvalidOperationException>(() => pi.ReadFrom(save));
            Assert.Contains(b.InstanceId, ex.Message);
            save.Character.Inventory.Clear();
            save.Character.Equipment["off_hand"] = gen.CreateFromBase(TestData.Db.ItemBases.Get("base_police_nightstick"), RarityIds.Common, 1, rng);
            Assert.Throws<System.InvalidOperationException>(() => pi.ReadFrom(save));
        }
    }
}
