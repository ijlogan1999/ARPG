using DrownedStar.Core.Items;
using DrownedStar.Core.Rng;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class InventoryTests
    {
        private static ItemGenerator Gen => ItemFixtures.Gen;
        private readonly Pcg32 _rng = new Pcg32(99);

        private ItemInstance Base(string id) => Gen.CreateFromBase(TestData.Db.ItemBases.Get(id), RarityIds.Common, 5, _rng);
        private ItemInstance Reagent(string id, int n) => Gen.CreateReagent(id, n, _rng);
        private static InventoryGrid Inv() => InventoryGrid.CreateInventory(ItemFixtures.Catalog);

        [Fact]
        public void Sizes_ComeFromCanon()
        {
            InventoryGrid inv = Inv();
            Assert.Equal(12, inv.Width);
            Assert.Equal(5, inv.Height);
            InventoryGrid stash = InventoryGrid.CreateStashTab(ItemFixtures.Catalog);
            Assert.Equal(12, stash.Width);
            Assert.Equal(12, stash.Height);
            Assert.Equal((2, 4), ItemFixtures.Catalog.SizeOf(Base("base_railway_sledge")));
            Assert.Equal((1, 2), ItemFixtures.Catalog.SizeOf(Gen.CreateTonic("base_tonic_laudanum", RarityIds.Common, 3, _rng)));
            Assert.Equal((1, 1), ItemFixtures.Catalog.SizeOf(Reagent("reag_loupe", 1)));
            Assert.Equal((1, 1), ItemFixtures.Catalog.SizeOf(Gen.CreateRite("rite_snap_shot", _rng)));
        }

        [Fact]
        public void PlaceRemoveMove_RespectShapes()
        {
            InventoryGrid inv = Inv();
            ItemInstance maul = Base("base_railway_sledge"); // 2x4
            Assert.False(inv.CanPlace(maul, 11, 0));         // leaves the grid
            Assert.False(inv.CanPlace(maul, 0, 2));          // 4 tall from row 2 > 5 rows
            Assert.True(inv.TryPlace(maul, 0, 0));
            Assert.Same(maul, inv.GetAt(1, 3));
            ItemInstance ring = Base("base_iron_ring");
            Assert.False(inv.TryPlace(ring, 1, 1));
            Assert.True(inv.TryPlace(ring, 2, 0));
            Assert.True(inv.TryMove(maul.InstanceId, 0, 1)); // overlapping its own cells is fine
            Assert.Same(maul, inv.GetAt(0, 4));
            Assert.Null(inv.GetAt(0, 0));
            Assert.False(inv.TryMove(maul.InstanceId, 1, 0)); // would cover the ring
            Assert.Same(ring, inv.Remove(ring.InstanceId));
            Assert.Null(inv.Remove(ring.InstanceId));
            Assert.Equal(60 - 8, inv.FreeCells);
        }

        [Fact]
        public void AutoPlace_RowMajor_UntilFull()
        {
            InventoryGrid inv = Inv();
            int placed = 0;
            while (inv.TryAutoPlace(Base("base_battered_fedora"))) placed++; // 2x2
            Assert.Equal(6 * 2, placed); // 12x5 holds 6 columns x 2 rows of 2x2
            Assert.Equal(12, inv.FreeCells);
            Assert.True(inv.TryAutoPlace(Base("base_iron_ring")));
            Assert.Equal(0, inv.Items[inv.Items.Count - 1].X);
            Assert.Equal(4, inv.Items[inv.Items.Count - 1].Y);
            Assert.False(inv.TryAutoPlace(Base("base_coach_gun"))); // 1x4 can't fit
        }

        [Fact]
        public void Drop_SwapsOnSingleOverlap_BlocksOnTwo()
        {
            InventoryGrid inv = Inv();
            ItemInstance a = Base("base_iron_ring"), b = Base("base_coral_ring"), coat = Base("base_dockers_pea_coat");
            inv.TryPlace(a, 0, 0);
            inv.TryPlace(b, 1, 0);
            GridDropResult r = inv.Drop(coat, 0, 0); // 2x3 covers both rings
            Assert.Equal(GridDropOutcome.Blocked, r.Outcome);
            Assert.Same(coat, r.Held);
            r = inv.Drop(coat, 1, 0); // covers only ring b
            Assert.Equal(GridDropOutcome.Swapped, r.Outcome);
            Assert.Same(b, r.Held);
            Assert.Same(coat, inv.GetAt(2, 2));
            r = inv.Drop(b, 5, 0);
            Assert.Equal(GridDropOutcome.Placed, r.Outcome);
            Assert.Null(r.Held);
            Assert.Equal(GridDropOutcome.Blocked, inv.Drop(Base("base_coach_gun"), 11, 2).Outcome); // out of bounds
        }

        [Fact]
        public void Stacks_MergeOnAutoPlaceAndDrop_SplitAndConsume()
        {
            InventoryGrid inv = Inv();
            ItemInstance s1 = Reagent("reag_loupe", 38);
            Assert.True(inv.TryAutoPlace(s1));
            ItemInstance s2 = Reagent("reag_loupe", 5);
            Assert.True(inv.TryAutoPlace(s2)); // 2 top up to 40, 3 start a new stack
            Assert.Equal(40, s1.StackCount);
            Assert.Equal(3, s2.StackCount);
            Assert.Equal(2, inv.Items.Count);
            Assert.Equal(43, inv.CountOf("reag_loupe"));

            ItemInstance s3 = Reagent("reag_loupe", 10);
            GridDropResult r = inv.Drop(s3, inv.Find(s2.InstanceId).X, inv.Find(s2.InstanceId).Y);
            Assert.Equal(GridDropOutcome.Merged, r.Outcome);
            Assert.Equal(13, s2.StackCount);

            ItemInstance ink = Reagent("reag_quickening_ink", 1);
            r = inv.Drop(ink, inv.Find(s2.InstanceId).X, inv.Find(s2.InstanceId).Y); // different reagent: swap
            Assert.Equal(GridDropOutcome.Swapped, r.Outcome);
            Assert.Same(s2, r.Held);
            inv.TryAutoPlace(s2);

            ItemInstance part = inv.SplitStack(s1.InstanceId, 15, "it_split");
            Assert.Equal(15, part.StackCount);
            Assert.Equal(25, s1.StackCount);
            Assert.Null(inv.SplitStack(s1.InstanceId, 25, "it_x"));
            Assert.True(inv.TryConsume("reag_loupe", 30)); // empties one stack, takes from the other
            Assert.Equal(25 + 13 - 30, inv.CountOf("reag_loupe"));
            Assert.False(inv.TryConsume("reag_loupe", 100));
        }

        [Fact]
        public void AutoPlace_IsAtomic_WhenFull()
        {
            InventoryGrid inv = new InventoryGrid(ItemFixtures.Catalog, 1, 1);
            ItemInstance s = Reagent("reag_witch_glass", 19);
            inv.TryAutoPlace(s);
            ItemInstance more = Reagent("reag_witch_glass", 3);
            Assert.False(inv.TryAutoPlace(more)); // only room for 1 more
            Assert.Equal(19, s.StackCount);
            Assert.Equal(3, more.StackCount);
            Assert.True(inv.TryAutoPlace(Reagent("reag_witch_glass", 1)));
            Assert.Equal(20, s.StackCount);
        }

        [Fact]
        public void PlayerItems_EquipFromInventory_ReturnsDisplacedToGrid()
        {
            var stats = Progression.CharacterStatsFactory.CreatePlayer(TestData.Db, Stats.StatRegistry.FromDatabase(TestData.Db), "gunfighter", 5);
            var pi = new PlayerItems(ItemFixtures.Catalog, stats);
            ItemInstance old = Base("base_battered_fedora"), neu = Base("base_battered_fedora");
            pi.Equipment.Equip(old, Entities.EquipmentSlot.Head, 5);
            pi.Inventory.TryPlace(neu, 4, 2);
            InventoryEquipResult r = pi.EquipFromInventory(neu.InstanceId, 5);
            Assert.True(r.Success);
            Assert.Same(neu, pi.Equipment.Get(Entities.EquipmentSlot.Head));
            Assert.Same(old, pi.Inventory.GetAt(4, 2)); // swapped into the freed cells
            Assert.Empty(r.Overflow);
            Assert.True(pi.UnequipToInventory(Entities.EquipmentSlot.Head));
            Assert.Null(pi.Equipment.Get(Entities.EquipmentSlot.Head));
        }
    }
}
