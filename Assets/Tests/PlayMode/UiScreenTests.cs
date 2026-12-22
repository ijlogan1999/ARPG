using System.Collections;
using System.IO;
using System.Linq;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;
using DrownedStar.Core.Skills;
using DrownedStar.Game;
using DrownedStar.Game.UI;
using DrownedStar.Game.World;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using UnityEngine.UIElements;
using MouseButton = UnityEngine.InputSystem.LowLevel.MouseButton;

namespace DrownedStar.Tests
{
    /// <summary>Opens every screen with real keys and clicks, uses it, and takes a picture (Logs/previews/greybox_ui_*.png).</summary>
    public sealed class UiScreenTests : PlaySceneTest
    {
        protected override GameLaunch Start => new GameLaunch { ClassId = "occult_scholar", Level = 14, Name = "Ada Test" };

        private GameUi Screens => _game.Screens;
        private Core.Session.GameSession S => _game.Session;

        private IEnumerator Press(Key key)
        {
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(key));
            yield return Frames(2);
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState());
            yield return Frames(3);
        }

        private Interactable Thing(InteractKind kind) => Object.FindObjectsByType<Interactable>(FindObjectsSortMode.None).First(i => i.Kind == kind);

        [UnityTest, Timeout(600000)]
        public IEnumerator InventoryAndTooltip()
        {
            var rng = new Core.Rng.Pcg32(7);
            foreach (string id in new[] { "base_service_revolver", "base_tweed_jacket", "base_brass_letter_opener" })
            {
                ItemInstance made = S.Loot.Generator.Create(id, RarityIds.Rare, 12, rng);
                made.Identified = true;
                Assert.IsTrue(S.Items.TryPickUp(made), id);
            }
            yield return Press(Key.I);
            Assert.IsNotNull(Screens.Find<InventoryScreen>());
            ItemInstance jacket = S.Items.Inventory.Items.First(p => p.Item.DefinitionId == "base_tweed_jacket").Item;
            VisualElement tile = Root.Q("item-" + jacket.InstanceId);
            yield return Hover(tile);
            Assert.IsNotNull(Root.Q("tooltip"), "an item shows its tooltip");
            yield return Capture("ui_inventory", "item-" + jacket.InstanceId);
            ItemInstance worn = S.Items.Equipment.Get(EquipmentSlot.Body);
            yield return Click(Root.Q("item-" + jacket.InstanceId), MouseButton.Right);
            Assert.AreSame(jacket, S.Items.Equipment.Get(EquipmentSlot.Body), "a right click wears it");
            if (worn != null) Assert.IsNotNull(S.Items.Inventory.Find(worn.InstanceId), "the old one is carried");

            // Take an item onto the cursor and put the window away: nothing is lost.
            ItemInstance gun = S.Items.Inventory.Items.First(p => p.Item.DefinitionId == "base_service_revolver").Item;
            yield return Click(Root.Q("item-" + gun.InstanceId));
            Assert.AreSame(gun, Screens.Held);
            yield return Press(Key.I);
            Assert.IsNull(Screens.Held);
            Assert.IsNotNull(S.Items.Inventory.Find(gun.InstanceId));
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator CharacterRitesAndTree()
        {
            yield return Press(Key.C);
            Assert.IsNotNull(Screens.Find<CharacterScreen>());
            yield return Capture("ui_character");
            Screens.CloseAll();

            var rng = new Core.Rng.Pcg32(9);
            string glyphId = S.Db.Glyphs.Select(g => g.Id).First(g => S.Skills.Panel.CanSetGlyph(0, 0, g) == RitePanelResult.Ok);
            ItemInstance glyph = S.Loot.Generator.CreateGlyph(glyphId, rng);
            Assert.IsTrue(S.Items.TryPickUp(glyph));
            Screens.Open(new RiteScreen());
            yield return Frames(3);
            yield return Click(Root.Q("carried-" + glyphId));
            yield return Click(Root.Q("socket-0-0"));
            Assert.AreSame(glyph, S.Skills.Panel.GlyphItemAt(0, 0), "the Glyph is in the socket");
            Assert.IsNull(S.Items.Inventory.Find(glyph.InstanceId));
            yield return Capture("ui_rites");
            Screens.CloseAll();

            int before = S.Constellation.PointsSpent;
            Assert.Greater(S.Constellation.PointsAvailable, 2);
            ConstellationScreen tree = Screens.Open(new ConstellationScreen());
            yield return Frames(5);
            Assert.IsTrue(Screens.Paused, "the tree stops the world");
            string next = S.Db.ConstellationData.Nodes.Select(n => n.Id).First(S.Constellation.IsReachable);
            yield return Click(tree.StarElement(next));
            Assert.AreEqual(before, S.Constellation.PointsSpent, "a plan spends nothing yet");
            yield return Capture("ui_constellation");
            yield return Click("Apply");
            Assert.IsTrue(S.Constellation.IsAllocated(next));
            yield return Press(Key.Escape);
            Assert.IsFalse(Screens.Paused);
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator PeopleShopStashPapers()
        {
            _game.Use(Thing(InteractKind.Npc));
            yield return Frames(5);
            Assert.IsNotNull(Screens.Find<DialogueScreen>(), "Pell talks");
            yield return new WaitForSecondsRealtime(1.5f);
            yield return Capture("ui_dialogue");
            for (int i = 0; i < 60 && Screens.Find<DialogueScreen>() != null; i++)
            {
                if (S.Dialogue.IsActive && S.Dialogue.Choices.Count > 0) { S.Dialogue.Choose(S.Dialogue.Choices.Count - 1); yield return Frames(2); }
                else yield return Press(Key.Space);
            }
            yield return Frames(5);
            Assert.IsNotNull(Screens.Find<VendorScreen>(), "then the shop opens");
            yield return Capture("ui_vendor");
            long money = S.Items.Wallet.Dollars;
            int carried = S.Items.Inventory.Items.Count;
            ItemInstance cheap = S.Shop.Stock.First(x => S.Shop.Pricing.BuyPrice(x) <= money);
            yield return Click(Root.Q("buy-" + cheap.DefinitionId));
            Assert.Less(S.Items.Wallet.Dollars, money, "buying costs money");
            Assert.AreEqual(carried + 1, S.Items.Inventory.Items.Count);
            Screens.CloseAll();

            _game.Use(Thing(InteractKind.Stash));
            yield return Frames(3);
            Assert.IsNotNull(Screens.Find<StashScreen>());
            yield return Capture("ui_stash");
            Screens.CloseAll();

            _game.Use(Thing(InteractKind.Lore));
            yield return Frames(3);
            double sanity = S.Player.SanitySystem.Value;
            yield return Click("Read it");
            Assert.Less(S.Player.SanitySystem.Value, sanity, "the forbidden page costs Sanity");
            yield return Capture("ui_lore");
            Screens.CloseAll();
            yield return Press(Key.J);
            yield return Click("Papers");
            yield return Capture("ui_journal");
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator PauseSettingsAndKeys()
        {
            yield return Press(Key.Escape);
            Assert.IsNotNull(Screens.Find<PauseScreen>());
            Assert.AreEqual(0, Time.timeScale);
            yield return Capture("ui_pause");
            yield return Click("Settings");
            yield return Click("Controls");
            string old = Screens.Input.KeyName("dodge");
            yield return Click(Root.Q<Button>("key-dodge"));
            Assert.IsTrue(Screens.Input.IsRebinding);
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(Key.K));
            yield return new WaitForSecondsRealtime(0.3f); // rebinding waits a moment for a stronger candidate
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState());
            yield return new WaitForSecondsRealtime(0.3f);
            Assert.IsFalse(Screens.Input.IsRebinding, "the new key was taken");
            Assert.AreEqual("K", Screens.Input.KeyName("dodge"), "was " + old);
            yield return Capture("ui_settings");
            yield return Press(Key.Escape);
            yield return Press(Key.Escape);
            Assert.AreEqual(0, Screens.OpenCount);
            Assert.AreEqual(1, Time.timeScale);
            yield return Press(Key.K);
            Assert.IsTrue(S.Player.Dodge.IsRolling, "K dodges now");
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator DeathAndRising()
        {
            _game.Use(Thing(InteractKind.Stash)); // death closes what is open
            S.Player.Die(default);
            yield return Frames(20);
            Assert.IsNotNull(Screens.Find<DeathScreen>());
            yield return Capture("ui_death");
            for (int i = 0; i < 600 && !S.Player.CanRespawn; i++) yield return null;
            yield return Frames(3);
            yield return Click("Rise again");
            yield return Frames(3);
            Assert.IsTrue(S.Player.IsAlive);
            Assert.IsNull(Screens.Find<DeathScreen>());
        }

        /// <summary>Menu, new character, play, save and quit, continue: the same character comes back.</summary>
        [UnityTest, Timeout(600000)]
        public IEnumerator NewCharacterSaveAndContinue()
        {
            string folder = GameFiles.FolderOverride;
            if (Directory.Exists(folder)) Directory.Delete(folder, true);
            GameFiles.UseFolder(folder);
            yield return SceneManager.LoadSceneAsync(MenuBootstrap.SceneName);
            yield return Frames(30);
            MenuBootstrap menu = UseMenu();
            yield return Capture("ui_menu");
            yield return Click("New character");
            yield return Click(Root.Q("class-zealot"));
            menu.Menu.Find<CreationScreen>().Root.Q<TextField>().value = "Mary O'Dell";
            yield return Frames(60);
            yield return Capture("ui_creation");
            yield return Click("Begin");
            yield return Frames(10);
            UseGame();
            Assert.AreEqual("zealot", S.Player.ClassId);
            Assert.AreEqual("Mary O'Dell", S.CharacterName);
            Assert.AreEqual(1, S.Player.Level);
            Assert.AreEqual("z00a_museum_ruin", S.World.CurrentZone, "a new game starts in the museum");
            yield return SkipTalk();

            S.Progression.AddXp(S.Progression.XpForThisLevel);
            Assert.AreEqual(2, S.Player.Level);
            double money = S.Items.Inventory.Items.Count;
            yield return Press(Key.Escape);
            yield return Click("Save and quit to menu");
            yield return Frames(30);
            Assert.AreEqual(1, Time.timeScale, "the menu runs");
            UseMenu();
            yield return Capture("ui_menu_continue");
            yield return Click("Continue: Mary O'Dell");
            yield return Frames(10);
            UseGame();
            Assert.AreEqual("Mary O'Dell", S.CharacterName);
            Assert.AreEqual(2, S.Player.Level);
            Assert.AreEqual(money, S.Items.Inventory.Items.Count);
        }

        private MenuBootstrap UseMenu()
        {
            MenuBootstrap menu = Object.FindFirstObjectByType<MenuBootstrap>();
            Assert.IsNotNull(menu);
            Use(menu.Menu);
            return menu;
        }

        private void UseGame()
        {
            _game = Object.FindFirstObjectByType<GameBootstrap>();
            Assert.IsNotNull(_game, "a level runs");
            Use(_game.Screens);
        }

        private IEnumerator Hover(VisualElement v)
        {
            Rect panel = Root.panel.visualTree.worldBound;
            Vector2 at = v.worldBound.center;
            InputSystem.QueueStateEvent(_mouse, new MouseState { position = new Vector2(at.x / panel.width * Screen.width, (1 - at.y / panel.height) * Screen.height) });
            yield return Frames(4);
        }
    }
}
