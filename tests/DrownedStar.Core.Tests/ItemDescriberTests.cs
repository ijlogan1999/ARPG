using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Items;
using DrownedStar.Core.Session;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class ItemDescriberTests
    {
        private readonly GameSession _s = new GameSession(TestData.Db, "gunfighter", 9, 3, new SimpleAiWorld());
        private readonly Rng.Pcg32 _rng = new Rng.Pcg32(4);
        private ItemDescriber Describer => new ItemDescriber(_s.Catalog, _s.Items, () => _s.Player.Level);

        [Fact]
        public void EveryKindOfItemHasATextWithoutHoles()
        {
            ItemGenerator g = _s.Loot.Generator;
            var items = TestData.Db.ItemBasesData.Bases.Select(b => g.Create(b.Id, RarityIds.Rare, 12, _rng))
                .Concat(TestData.Db.Uniques.Select(u => g.CreateUnique(u.Id, 12, _rng)))
                .Concat(TestData.Db.Tonics.Select(t => g.CreateTonic(t.Id, RarityIds.Magic, 12, _rng)))
                .Concat(TestData.Db.Reagents.Select(r => g.CreateReagent(r.Id, 1, _rng)))
                .Concat(TestData.Db.Rites.Select(r => g.CreateRite(r.Id, _rng)))
                .Concat(TestData.Db.Glyphs.Select(x => g.CreateGlyph(x.Id, _rng))).ToList();
            foreach (ItemInstance i in items)
            {
                i.Identified = true;
                var lines = Describer.Describe(i);
                Assert.True(lines.Count >= 2, i.DefinitionId);
                Assert.All(lines, l => Assert.False(l.Text.Contains('{') || (l.Text.Length == 0 && l.Tone != TextTone.Divider), i.DefinitionId + ": " + l.Text));
            }
        }

        [Fact]
        public void ABetterWeaponIsShownAsBetter()
        {
            ItemInstance worn = _s.Items.Equipment.Get(Entities.EquipmentSlot.MainHand);
            // A revolver goes into a free hand first, so both hands hold one here.
            if (_s.Items.Equipment.Get(Entities.EquipmentSlot.OffHand) == null) _s.Items.Equipment.Equip(worn.Clone("second"), Entities.EquipmentSlot.OffHand, 9);
            ItemInstance other = worn.Clone("other");
            Assert.DoesNotContain(Describer.Compare(other), l => l.Text.StartsWith("Weapon damage"));
            other.Affixes.Add(new AffixRoll { AffixId = TestData.Db.Affixes.First(a => a.Tiers[0].Stats.Any(x => x.Stat == "local_physical_damage_pct")).Id, Tier = 1, Values = { 80 } });
            Assert.Contains(Describer.Compare(other), l => l.Text.StartsWith("Weapon damage") && l.Tone == TextTone.Good);
            Assert.Empty(Describer.Compare(worn));
        }

        [Fact]
        public void RequirementsNotMetAreMarked()
        {
            ItemBaseDef heavy = TestData.Db.ItemBasesData.Bases.OrderByDescending(b => b.LevelReq).First();
            Assert.Contains(Describer.Describe(_s.Loot.Generator.Create(heavy.Id, RarityIds.Common, 20, _rng)), l => l.Text.StartsWith("Requires") && l.Tone == TextTone.Bad);
        }

        [Fact]
        public void AnUnidentifiedItemHidesItsBonuses()
        {
            ItemInstance i = _s.Loot.Generator.Create("base_service_revolver", RarityIds.Rare, 9, _rng);
            i.Identified = false;
            Assert.DoesNotContain(Describer.Describe(i), l => l.Detail != null);
            Assert.Contains(Describer.Describe(i), l => l.Text.StartsWith("Unidentified"));
        }
    }
}
