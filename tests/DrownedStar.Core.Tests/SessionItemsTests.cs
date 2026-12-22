using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Items;
using DrownedStar.Core.Session;
using DrownedStar.Core.Skills;
using Xunit;

namespace DrownedStar.Core.Tests
{
    /// <summary>Items move between the inventory and their place; none is lost or copied.</summary>
    public class SessionItemsTests
    {
        private readonly GameSession _s = new GameSession(TestData.Db, "occult_scholar", 14, 7, new SimpleAiWorld());
        private readonly Rng.Pcg32 _rng = new Rng.Pcg32(5);

        private ItemInstance Carry(ItemInstance i)
        {
            Assert.True(_s.Items.TryPickUp(i));
            return i;
        }

        private bool Carried(ItemInstance i) => _s.Items.Inventory.Find(i.InstanceId) != null;

        [Fact]
        public void SlottingARiteSwapsItWithTheOldOne()
        {
            _s.SlotAvailableRites();
            ItemInstance old = _s.Skills.Panel.RiteItemAt(1);
            string free = TestData.Db.Classes.Get("occult_scholar").RitePool.First(r => _s.Skills.Panel.SlotOf(r) < 0 && TestData.Db.Rites.Get(r).UnlockLevel <= 14);
            ItemInstance rite = Carry(_s.Loot.Generator.CreateRite(free, _rng));
            Assert.Equal(RitePanelResult.Ok, _s.SlotRite(1, rite));
            Assert.Same(rite, _s.Skills.Panel.RiteItemAt(1));
            Assert.False(Carried(rite));
            Assert.True(Carried(old));
        }

        [Fact]
        public void ARefusedRiteStaysInTheInventory()
        {
            ItemInstance foreign = Carry(_s.Loot.Generator.CreateRite(TestData.Db.Classes.Get("zealot").RitePool[0], _rng));
            Assert.Equal(RitePanelResult.WrongClass, _s.SlotRite(0, foreign));
            Assert.True(Carried(foreign));
        }

        [Fact]
        public void GlyphsGoInAndOut()
        {
            _s.SlotAvailableRites();
            GlyphDef def = TestData.Db.Glyphs.First(g => _s.Skills.Panel.CanSetGlyph(0, 0, g.Id) == RitePanelResult.Ok);
            ItemInstance glyph = Carry(_s.Loot.Generator.CreateGlyph(def.Id, _rng));
            Assert.Equal(RitePanelResult.Ok, _s.SocketGlyph(0, 0, glyph));
            Assert.False(Carried(glyph));
            _s.Skills.Panel.SwapLocked = true;
            Assert.False(_s.TakeGlyph(0, 0));
            _s.Skills.Panel.SwapLocked = false;
            Assert.True(_s.TakeGlyph(0, 0));
            Assert.True(Carried(glyph));
            Assert.Null(_s.Skills.Panel.GlyphItemAt(0, 0));
        }

        [Fact]
        public void ATonicReplacesItsOwnKind()
        {
            ItemInstance belt = _s.Items.Equipment.GetTonic(1);
            string kind = TestData.Db.Tonics.Get(belt.DefinitionId).Kind;
            ItemInstance better = Carry(_s.Loot.Generator.CreateTonic(TestData.Db.Tonics.Last(t => t.Kind == kind).Id, RarityIds.Magic, 14, _rng));
            Assert.True(_s.BeltTonic(better));
            Assert.Same(better, _s.Items.Equipment.GetTonic(1));
            Assert.True(Carried(belt));
            Assert.False(Carried(better));
        }

        [Fact]
        public void AReagentIsUsedUpOnlyWhenItWorks()
        {
            ItemInstance item = Carry(_s.Loot.Generator.Create("base_service_revolver", RarityIds.Rare, 9, _rng));
            item.Identified = false;
            Carry(_s.Loot.Generator.CreateReagent("reag_loupe", 2, _rng));
            Assert.True(_s.UseReagent("reag_loupe", item).Success);
            Assert.True(item.Identified);
            Assert.Equal(1, _s.Items.Inventory.CountOf("reag_loupe"));
            Assert.False(_s.UseReagent("reag_loupe", item).Success);
            Assert.Equal(1, _s.Items.Inventory.CountOf("reag_loupe"));
        }
    }
}
