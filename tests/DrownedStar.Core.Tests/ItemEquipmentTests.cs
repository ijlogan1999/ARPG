using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;
using DrownedStar.Core.Progression;
using DrownedStar.Core.Rng;
using DrownedStar.Core.Stats;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class ItemEquipmentTests
    {
        private static ItemGenerator Gen => ItemFixtures.Gen;
        private static readonly StatRegistry Registry = StatRegistry.FromDatabase(TestData.Db);
        private readonly ItemStatCalculator _calc = new ItemStatCalculator(ItemFixtures.Catalog);

        private static StatCollection Player(string cls, int level) => CharacterStatsFactory.CreatePlayer(TestData.Db, Registry, cls, level);

        private static ItemInstance Make(string baseId, string rarity = RarityIds.Common, int ilvl = 15, ulong seed = 1)
        {
            var it = Gen.CreateFromBase(TestData.Db.ItemBases.Get(baseId), rarity, ilvl, new Pcg32(seed));
            it.Affixes.Clear();
            it.Identified = true;
            return it;
        }

        [Fact]
        public void BandolierImplicit_OnlyAddsToFirearmAttacks()
        {
            ItemInstance it = Make("base_shell_bandolier");
            var stats = Player("gunfighter", 5);
            stats.AddModifiers(_calc.GetModifiers(it));
            Assert.All(_calc.GetModifiers(it), m => Assert.Equal(SkillTags.Firearm, m.TagsRequired));
            Assert.Equal(0, stats.Get("attack_added_physical_max", SkillTags.Attack | SkillTags.Melee), 9);
            Assert.Equal(3, stats.Get("attack_added_physical_max", SkillTags.Attack | SkillTags.Projectile | SkillTags.Firearm), 9);
            Assert.Equal(1, stats.Get("attack_added_physical_min", SkillTags.Attack | SkillTags.Projectile | SkillTags.Firearm), 9);
            // Firearm Rites carry the firearm tag on their hits; others do not.
            var db = TestData.Db;
            Assert.True(Skills.RiteRules.EffectiveTags(db.Rites.Get("rite_snap_shot"), null).HasFlag(SkillTags.Firearm));
            Assert.False(Skills.RiteRules.EffectiveTags(db.Rites.Get("rite_torn_page"), null).HasFlag(SkillTags.Firearm));
        }

        [Fact]
        public void LocalWeaponMods_FoldIntoWeapon_InOrder_AddedIncreasedConversion()
        {
            ItemInstance it = Make("base_police_nightstick", RarityIds.Rare);
            it.Affixes.Add(new AffixRoll { AffixId = "affix_local_added_phys", Tier = 3, Values = { 4, 9 } });
            it.Affixes.Add(new AffixRoll { AffixId = "affix_local_phys_pct", Tier = 3, Values = { 50 } });
            it.Affixes.Add(new AffixRoll { AffixId = "affix_phys_to_eldritch", Tier = 3, Values = { 20 } });
            it.Affixes.Add(new AffixRoll { AffixId = "affix_local_attack_speed", Tier = 3, Values = { 10 } });
            it.Affixes.Add(new AffixRoll { AffixId = "affix_local_crit_chance", Tier = 3, Values = { 20 } });
            it.Affixes.Add(new AffixRoll { AffixId = "affix_local_added_fire", Tier = 3, Values = { 5, 10 } });
            ItemProperties p = _calc.Compute(it);
            WeaponProperties w = p.Weapon;
            Assert.NotNull(w);
            // base 4-9 phys, +4-9 added = 8-18, x1.5 = 12-27, 20% to eldritch.
            Assert.Equal(9.6, w.MinDamage.Physical, 6);
            Assert.Equal(2.4, w.MinDamage.Eldritch, 6);
            Assert.Equal(21.6, w.MaxDamage.Physical, 6);
            Assert.Equal(5.4, w.MaxDamage.Eldritch, 6);
            Assert.Equal(5, w.MinDamage.Fire);
            Assert.Equal(10, w.MaxDamage.Fire);
            Assert.Equal(1.35 * 1.1, w.AttacksPerSecond, 6);
            Assert.Equal(6.0, w.CritChancePct, 6);
            // No item-local stat reaches the sheet; the implicit (20% increased Stagger) is global.
            Assert.DoesNotContain(p.Modifiers, m => m.Stat.StartsWith("local_"));
            Assert.Contains(p.Modifiers, m => m.Stat == "stagger_damage_pct" && m.Value == 20 && m.Source == it.InstanceId);
        }

        [Fact]
        public void LocalDefences_BecomeFlatGlobalDefences()
        {
            ItemInstance it = Make("base_dockers_pea_coat", RarityIds.Rare);
            it.Affixes.Add(new AffixRoll { AffixId = "affix_local_armour", Tier = 5, Values = { 10 } });
            it.Affixes.Add(new AffixRoll { AffixId = "affix_local_armour_pct", Tier = 5, Values = { 30 } });
            it.Affixes.Add(new AffixRoll { AffixId = "affix_local_def_life", Tier = 5, Values = { 20, 7 } });
            it.Affixes.Add(new AffixRoll { AffixId = "affix_fire_res", Tier = 5, Values = { 9 } });
            ItemProperties p = _calc.Compute(it);
            Assert.Equal(System.Math.Round((32 + 10) * 1.5), p.Armour); // 30% + 20% increased
            Assert.Null(p.Weapon);
            Assert.Contains(p.Modifiers, m => m.Stat == "armour" && m.Kind == ModifierKind.Flat && m.Value == 63);
            Assert.Contains(p.Modifiers, m => m.Stat == "max_life" && m.Value == 7);
            Assert.Contains(p.Modifiers, m => m.Stat == "fire_res_pct" && m.Value == 9);
            Assert.DoesNotContain(p.Modifiers, m => m.Stat.StartsWith("local_"));
        }

        [Fact]
        public void TommyGunChambers_AreLocal_UniqueModsApply()
        {
            ItemInstance chopper = Gen.CreateUnique("uniq_night_tide_chopper", 10, new Pcg32(3));
            chopper.Identified = true;
            ItemProperties p = _calc.Compute(chopper);
            Assert.Equal(30 + 20, p.Weapon.Chambers);
            Assert.DoesNotContain(p.Modifiers, m => m.Stat == "chamber_count_flat");
            Assert.Contains(p.Modifiers, m => m.Stat == "damage_taken_pct" && m.Value == 10);
            Assert.True(p.Weapon.MinDamage.Physical >= 3 + 2);
            // Unidentified: implicits only.
            chopper.Identified = false;
            Assert.DoesNotContain(_calc.Compute(chopper).Modifiers, m => m.Stat == "damage_taken_pct");
        }

        [Fact]
        public void EquipAndUnequip_AddAndRemoveModifiersBySource()
        {
            StatCollection stats = Player("zealot", 10);
            var eq = new Equipment(ItemFixtures.Catalog, stats);
            double life0 = stats.Get("max_life"), armour0 = stats.Get("armour"), fire0 = stats.Get("fire_res_pct");
            ItemInstance coat = Make("base_dockers_pea_coat", RarityIds.Magic);
            coat.Affixes.Add(new AffixRoll { AffixId = "affix_max_life", Tier = 5, Values = { 12 } });
            coat.Affixes.Add(new AffixRoll { AffixId = "affix_fire_res", Tier = 5, Values = { 9 } });
            Assert.True(eq.Equip(coat, EquipmentSlot.Body, 10).Success);
            Assert.Equal(life0 + 12, stats.Get("max_life"), 6);
            Assert.True(stats.Get("armour") > armour0);
            Assert.Equal(fire0 + 9, stats.Get("fire_res_pct"), 6);
            Assert.Same(coat, eq.Unequip(EquipmentSlot.Body));
            Assert.Equal(life0, stats.Get("max_life"), 6);
            Assert.Equal(armour0, stats.Get("armour"), 6);
            Assert.Equal(fire0, stats.Get("fire_res_pct"), 6);
            Assert.DoesNotContain(stats.AllModifiers(), m => m.Source == coat.InstanceId);
        }

        [Fact]
        public void Requirements_LevelAttributesIdentification()
        {
            StatCollection scholar = Player("occult_scholar", 11);
            var eq = new Equipment(ItemFixtures.Catalog, scholar);
            ItemInstance maul = Make("base_anchor_fluke_maul"); // 41 STR, level 11
            Assert.Equal(EquipOutcome.AttributesTooLow, eq.Equip(maul, EquipmentSlot.MainHand, 11).Outcome);
            Assert.Equal(EquipOutcome.LevelTooLow, eq.Equip(Make("base_unbound_codex"), EquipmentSlot.MainHand, 5).Outcome);
            Assert.Equal(EquipOutcome.Equipped, eq.Equip(Make("base_unbound_codex"), EquipmentSlot.MainHand, 11).Outcome);
            ItemInstance unid = Make("base_coral_ring", RarityIds.Rare);
            unid.Identified = false;
            Assert.Equal(EquipOutcome.Unidentified, eq.Equip(unid, EquipmentSlot.RingL, 11).Outcome);
            StatCollection zealot = Player("zealot", 11);
            Assert.True(new Equipment(ItemFixtures.Catalog, zealot).Equip(maul, EquipmentSlot.MainHand, 11).Success);
        }

        [Fact]
        public void Handedness_TwoHandersBlockOffHand_ExceptFirearmWithBandolier()
        {
            StatCollection stats = Player("zealot", 15);
            stats.SetBase("dex", 100); stats.SetBase("str", 100); stats.SetBase("int", 100);
            var eq = new Equipment(ItemFixtures.Catalog, stats);
            ItemInstance shield = Make("base_hatch_cover");
            ItemInstance bando = Make("base_shell_bandolier");
            ItemInstance coach = Make("base_coach_gun");
            ItemInstance maul = Make("base_railway_sledge");

            Assert.True(eq.Equip(shield, EquipmentSlot.OffHand, 15).Success);
            EquipResult r = eq.Equip(coach, EquipmentSlot.MainHand, 15);
            Assert.True(r.Success);
            Assert.Equal(new[] { shield }, r.Displaced);
            Assert.Null(eq.Get(EquipmentSlot.OffHand));

            Assert.True(eq.Equip(bando, EquipmentSlot.OffHand, 15).Success);
            Assert.Same(coach, eq.Get(EquipmentSlot.MainHand)); // 2H firearm + bandolier is allowed

            r = eq.Equip(maul, EquipmentSlot.MainHand, 15);
            Assert.Contains(coach, r.Displaced);
            Assert.Contains(bando, r.Displaced); // a maul can't keep the bandolier
            Assert.Null(eq.Get(EquipmentSlot.OffHand));

            r = eq.Equip(shield, EquipmentSlot.OffHand, 15);
            Assert.Equal(new[] { maul }, r.Displaced); // off-hand replaces the two-hander
            Assert.Null(eq.Get(EquipmentSlot.MainHand));

            Assert.Equal(EquipOutcome.WrongSlot, eq.Equip(Make("base_police_nightstick"), EquipmentSlot.OffHand, 15).Outcome);
            Assert.True(eq.Equip(Make("base_service_revolver"), EquipmentSlot.MainHand, 15).Success);
            Assert.True(eq.Equip(Make("base_service_revolver", seed: 2), EquipmentSlot.OffHand, 15).Success); // dual revolvers
            Assert.True(eq.Equip(Make("base_cracked_grimoire"), EquipmentSlot.OffHand, 15).Success);          // tome in off-hand
            Assert.True(eq.Equip(Make("base_brass_knuckles"), EquipmentSlot.OffHand, 15).Success);            // knuckles either hand
        }

        [Fact]
        public void DefaultSlot_RingsFillLeftThenRight()
        {
            var eq = new Equipment(ItemFixtures.Catalog, Player("gunfighter", 5));
            ItemInstance a = Make("base_iron_ring", seed: 1), b = Make("base_iron_ring", seed: 2);
            Assert.Equal(EquipmentSlot.RingL, eq.DefaultSlotFor(a));
            eq.Equip(a, EquipmentSlot.RingL, 5);
            Assert.Equal(EquipmentSlot.RingR, eq.DefaultSlotFor(b));
            Assert.Equal(EquipOutcome.WrongSlot, eq.Equip(b, EquipmentSlot.Amulet, 5).Outcome);
        }

        [Fact]
        public void EveryStartingGearPiece_CanBeWornByItsClassAtLevel1()
        {
            foreach (var cls in TestData.Db.Classes)
            {
                var eq = new Equipment(ItemFixtures.Catalog, Player(cls.Id, 1));
                foreach (var g in cls.StartingGear)
                {
                    ItemInstance it = Make(g.Base, ilvl: 1);
                    EquipResult r = eq.Equip(it, GameIds.ParseEquipmentSlot(g.Slot), 1);
                    Assert.True(r.Success, $"{cls.Id} cannot wear {g.Base} in {g.Slot}: {r.Outcome}");
                }
            }
        }

        [Fact]
        public void ActiveUniqueEffects_And_ModLines()
        {
            var eq = new Equipment(ItemFixtures.Catalog, Player("gunfighter", 10));
            ItemInstance dollar = Gen.CreateUnique("uniq_keepers_prism", 5, new Pcg32(1));
            dollar.Identified = true;
            Assert.True(eq.Equip(dollar, EquipmentSlot.Charm, 10).Success);
            Assert.Equal(new[] { "breakdown_cheat" }, eq.ActiveUniqueEffects().Select(e => e.EffectId));
            List<ItemModLine> lines = _calc.GetModLines(Make("base_shell_bandolier"));
            Assert.Equal("Adds 1 to 3 Physical Damage to Firearm Attacks", lines.Single().Text);
            ItemInstance rare = Make("base_police_nightstick", RarityIds.Rare);
            rare.Affixes.Add(new AffixRoll { AffixId = "affix_local_added_phys", Tier = 3, Values = { 4, 9 } });
            Assert.Contains(_calc.GetModLines(rare), l => l.Text == "Adds 4 to 9 Physical Damage" && l.Origin == ItemModOrigin.Prefix && l.Tier == 3);
        }
    }
}
