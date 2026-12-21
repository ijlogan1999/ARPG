using System.Linq;
using DrownedStar.Core.Data;
using DrownedStar.Core.Items;
using DrownedStar.Core.Save;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;
using Xunit;

namespace DrownedStar.Core.Tests
{
    /// <summary>Rite panel (D40, D41) and Glyph compatibility.</summary>
    public class RitePanelTests
    {
        private static GameDatabase Db => SkillTestKit.Db;

        [Fact]
        public void RiteLevel_IsCharacterLevelPlusGear_Cap20()
        {
            Assert.Equal(1, RiteRules.RiteLevel(1, 0));
            Assert.Equal(12, RiteRules.RiteLevel(10, 2));
            Assert.Equal(20, RiteRules.RiteLevel(19, 3));
            Assert.Equal(1, RiteRules.RiteLevel(1, -5));
            var stats = SkillTestKit.Stats("occult_scholar");
            var panel = new RitePanel(Db, "occult_scholar") { CharacterLevel = 15 };
            Assert.Equal(15, panel.RiteLevel);
            panel.OwnerStats = stats;
            stats.AddModifier(new StatModifier("rite_level_add", ModifierKind.Flat, 2, "it_test_amulet"));
            Assert.Equal(17, panel.RiteLevel);
            stats.AddModifier(new StatModifier("rite_level_add", ModifierKind.Flat, 7, "it_test_ring"));
            Assert.Equal(20, panel.RiteLevel);
            stats.RemoveModifiersFromSource("it_test_ring");
            Assert.Equal(17, panel.RiteLevel);
        }

        [Fact]
        public void ClassLock_AndUnlockLevel()
        {
            var panel = new RitePanel(Db, "occult_scholar") { CharacterLevel = 1 };
            Assert.Equal(RitePanelResult.WrongClass, panel.SetRite(0, "rite_snap_shot"));
            Assert.Equal(RitePanelResult.LevelTooLow, panel.SetRite(1, "rite_brine_sigil"));
            Assert.Equal(RitePanelResult.Ok, panel.SetRite(0, "rite_torn_page"));
            panel.CharacterLevel = 2;
            Assert.Equal(RitePanelResult.Ok, panel.SetRite(1, "rite_brine_sigil"));
            Assert.Equal(RitePanelResult.AlreadySlotted, panel.SetRite(2, "rite_brine_sigil"));
            Assert.Equal(RitePanelResult.InvalidSlot, panel.SetRite(6, "rite_torn_page"));
            Assert.Equal(RitePanelResult.UnknownItem, panel.SetRite(3, "rite_nope"));
        }

        [Fact]
        public void SixSlots_ThreeSockets()
        {
            Assert.Equal(RitePanel.SlotCount, (int)Db.RitesData.Rules.RiteSlots);
            Assert.Equal(RitePanel.SocketCount, (int)Db.RitesData.Rules.GlyphSocketsPerRite);
            var panel = new RitePanel(Db, "gunfighter") { CharacterLevel = 20 };
            panel.SetRite(0, "rite_snap_shot");
            Assert.Equal(RitePanelResult.Ok, panel.SetGlyph(0, 0, "glyph_of_the_many"));
            Assert.Equal(RitePanelResult.Ok, panel.SetGlyph(0, 1, "glyph_of_passage"));
            Assert.Equal(RitePanelResult.Ok, panel.SetGlyph(0, 2, "glyph_of_quick_hands"));
            Assert.Equal(RitePanelResult.InvalidSlot, panel.SetGlyph(0, 3, "glyph_of_the_hue"));
            Assert.Equal(3, panel.ActiveGlyphs(0).Count);
        }

        [Fact]
        public void Glyph_TagFit_Exclusion_Any_AndDuplicates()
        {
            var panel = new RitePanel(Db, "occult_scholar") { CharacterLevel = 20 };
            panel.SetRite(0, "rite_torn_page");
            panel.SetRite(1, "rite_unheard_threnody");
            panel.SetRite(2, "rite_inkborn_servitors");
            Assert.Equal(RitePanelResult.GlyphIncompatible, panel.SetGlyph(0, 0, "glyph_of_the_heavy_hand")); // needs melee
            Assert.Equal(RitePanelResult.GlyphIncompatible, panel.SetGlyph(1, 0, "glyph_of_quick_hands"));    // excludes channel
            Assert.Equal(RitePanelResult.Ok, panel.SetGlyph(1, 0, "glyph_of_the_wide_circle"));
            Assert.Equal(RitePanelResult.Ok, panel.SetGlyph(2, 0, "glyph_of_obedience"));
            Assert.Equal(RitePanelResult.GlyphIncompatible, panel.SetGlyph(0, 1, "glyph_of_obedience"));
            Assert.Equal(RitePanelResult.Ok, panel.SetGlyph(0, 0, "glyph_of_quick_hands"));
            Assert.Equal(RitePanelResult.GlyphDuplicate, panel.SetGlyph(0, 1, "glyph_of_quick_hands"));
            Assert.Equal(RitePanelResult.NoRite, panel.SetGlyph(5, 0, "glyph_of_quick_hands"));
        }

        [Fact]
        public void UnquietMind_FitsEveryRite_HeavyHandOnlyMelee()
        {
            GlyphDef any = Db.Glyphs.Get("glyph_of_the_unquiet_mind");
            GlyphDef heavy = Db.Glyphs.Get("glyph_of_the_heavy_hand");
            foreach (RiteDef r in Db.RitesData.Rites)
            {
                Assert.True(RiteRules.GlyphFits(any, r), r.Id);
                Assert.Equal(r.Tags.Contains("melee"), RiteRules.GlyphFits(heavy, r));
            }
            // Quick Hands fits every attack/spell Rite except channels
            GlyphDef quick = Db.Glyphs.Get("glyph_of_quick_hands");
            Assert.False(RiteRules.GlyphFits(quick, Db.Rites.Get("rite_typewriter_burst")));
            Assert.True(RiteRules.GlyphFits(quick, Db.Rites.Get("rite_snap_shot")));
            Assert.False(RiteRules.GlyphFits(quick, Db.Rites.Get("rite_hip_flask"))); // buff, no attack/spell tag
        }

        [Fact]
        public void ReplacingRite_KeepsGlyphs_InvalidOnesIgnored()
        {
            var panel = new RitePanel(Db, "zealot") { CharacterLevel = 20 };
            panel.SetRite(0, "rite_knuckle_sermon");
            panel.SetGlyph(0, 0, "glyph_of_the_heavy_hand");
            panel.SetGlyph(0, 1, "glyph_of_quick_hands");
            Assert.Equal(RitePanelResult.Ok, panel.SetRite(0, "rite_relic_hurl")); // projectile: heavy hand no longer fits
            Assert.NotNull(panel.GlyphAt(0, 0));
            Assert.False(panel.IsGlyphActive(0, 0));
            Assert.True(panel.IsGlyphActive(0, 1));
            Assert.Single(panel.ActiveGlyphs(0));
        }

        [Fact]
        public void SwapLocked_BlocksChanges()
        {
            var panel = new RitePanel(Db, "zealot") { CharacterLevel = 5 };
            panel.SetRite(0, "rite_knuckle_sermon");
            panel.SwapLocked = true;
            Assert.Equal(RitePanelResult.Locked, panel.SetRite(1, "rite_relic_hurl"));
            Assert.Equal(RitePanelResult.Locked, panel.SetGlyph(0, 0, "glyph_of_the_heavy_hand"));
            Assert.Null(panel.RemoveRite(0));
            Assert.Equal(RitePanelResult.Locked, panel.SwapSlots(0, 1));
        }

        [Fact]
        public void AutoPlace_UsesDefaultSlotThenFirstEmpty()
        {
            var panel = new RitePanel(Db, "gunfighter") { CharacterLevel = 20 };
            foreach (RiteDef r in Db.RitesData.Rites.Where(r => r.ClassId == "gunfighter"))
                panel.AutoPlace(new ItemInstance { InstanceId = "it_" + r.Id, Kind = ItemKind.Rite, DefinitionId = r.Id });
            Assert.Equal("rite_snap_shot", panel.RiteAt(0).Id);         // LMB
            Assert.Equal("rite_coach_gun_blast", panel.RiteAt(1).Id);   // RMB
            Assert.Equal("rite_wrong_coloured_round", panel.RiteAt(5).Id); // F
            Assert.Equal(-1, panel.FirstEmptySlot());
        }

        [Fact]
        public void SaveRoundTrip_KeepsRitesAndGlyphs()
        {
            var panel = new RitePanel(Db, "occult_scholar") { CharacterLevel = 9 };
            panel.SetRite(0, "rite_torn_page");
            panel.SetGlyph(0, 2, "glyph_of_the_many");
            panel.SetRite(4, "rite_threshold_ward");
            var save = new SaveGame();
            save.Character.Level = 9;
            panel.WriteTo(save);
            string json = SaveSerializer.Serialize(save);
            SaveGame loaded = SaveSerializer.Deserialize(json);
            var back = new RitePanel(Db, "occult_scholar");
            back.ReadFrom(loaded);
            Assert.Equal("rite_torn_page", back.RiteAt(0).Id);
            Assert.Equal("glyph_of_the_many", back.GlyphAt(0, 2).Id);
            Assert.Null(back.GlyphAt(0, 0));
            Assert.Equal("rite_threshold_ward", back.RiteAt(4).Id);
            Assert.Equal(9, back.CharacterLevel);
        }
    }
}
