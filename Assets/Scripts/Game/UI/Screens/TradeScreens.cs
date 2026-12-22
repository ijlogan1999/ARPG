using System.Collections.Generic;
using DrownedStar.Core.Items;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>The stash that all characters share (UI_SPEC 4.3). It opens beside the inventory.</summary>
    public sealed class StashScreen : UiScreen
    {
        private int _tab;
        private VisualElement _body;

        public override ScreenSide Side => ScreenSide.Left;

        protected override void Build(VisualElement root)
        {
            var panel = new DecoPanel("Stash");
            panel.AddToClassList("ds-left");
            root.Add(panel);
            _body = Ui.Box(panel);
            var names = new List<string>();
            for (int i = 0; i < Session.Items.StashTabs.Count; i++) names.Add(Session.Items.StashTabNames[i]);
            GridView grid = null;
            var search = new TextField { maxLength = 30 };
            search.AddToClassList("ds-field");
            search.textEdition.placeholder = "Search";
            search.RegisterValueChangedCallback(e => { if (grid != null) grid.Filter = e.newValue; });
            Ui.Tabs(_body, names, at =>
            {
                _tab = at;
                grid?.RemoveFromHierarchy();
                grid = new GridView(Owner, Session.Items.StashTabs[at], 48) { Use = Back, Send = Back, Filter = search.value };
                panel.Add(grid);
            });
            _body.Add(search);
            Ui.Label(panel, "Ctrl+click moves an item to the other side", "ds-faint", "ds-small", "ds-gap");
            if (Owner.Find<InventoryScreen>() == null) Owner.Open(new InventoryScreen());
        }

        /// <summary>Puts an item of the inventory into the open tab.</summary>
        public void Take(ItemInstance item) => Move(Session.Items.Inventory, Session.Items.StashTabs[_tab], item);

        private void Back(ItemInstance item) => Move(Session.Items.StashTabs[_tab], Session.Items.Inventory, item);

        private void Move(InventoryGrid from, InventoryGrid to, ItemInstance item)
        {
            if (!to.CanFit(item)) { Owner.Say("No room"); return; }
            from.Remove(item.InstanceId);
            to.TryAutoPlace(item);
        }
    }

    /// <summary>Mr. Pell's shop (UI_SPEC 4.4). It opens beside the inventory.</summary>
    public sealed class VendorScreen : UiScreen
    {
        private bool _buyback;
        private Label _money;
        private Button _identify;
        private ScrollView _list;

        public override ScreenSide Side => ScreenSide.Left;

        protected override void Build(VisualElement root)
        {
            VendorShop shop = Session.Shop;
            var panel = new DecoPanel(Session.Db.Npcs.Get(shop.Vendor.Npc).Name, 700);
            panel.AddToClassList("ds-left");
            root.Add(panel);
            VisualElement head = Ui.Box(panel, "ds-spread");
            VisualElement tabs = Ui.Box(head);
            _money = Ui.Label(head, "", "ds-amber");
            _list = Ui.Scroll(panel, 620);
            Ui.Tabs(tabs, new[] { "Buy", "Buy back" }, at => { _buyback = at == 1; Fill(); });
            VisualElement foot = Ui.Box(panel, "ds-spread", "ds-gap");
            _identify = Ui.Button(foot, "", () =>
            {
                if (Session.IdentifyAll() == DealOutcome.NotEnoughMoney) Owner.Say("Not enough money");
            });
            Ui.Label(foot, "Ctrl+click in the inventory sells", "ds-faint", "ds-small");
            shop.Changed += Fill;
            Session.Items.Inventory.Changed += Money;
            Money();
            if (Owner.Find<InventoryScreen>() == null) Owner.Open(new InventoryScreen());
        }

        public override void OnClosed()
        {
            Session.Shop.Changed -= Fill;
            Session.Items.Inventory.Changed -= Money;
        }

        private void Money()
        {
            _money.text = "You have $" + Session.Items.Wallet.Dollars.ToString("N0");
            long price = Session.Shop.IdentifyAllPrice();
            _identify.text = price > 0 ? "Identify all for $" + price.ToString("N0") : "Nothing to identify";
            _identify.SetEnabled(price > 0);
        }

        private void Fill()
        {
            Owner.HideTooltip();
            _list.Clear();
            VendorShop shop = Session.Shop;
            if (_buyback)
            {
                if (shop.Buyback.Count == 0) Ui.Label(_list, "You have sold nothing yet.", "ds-faint", "ds-gap");
                for (int i = shop.Buyback.Count - 1; i >= 0; i--)
                {
                    int at = i;
                    Row(shop.Buyback[i].item, shop.Buyback[i].price, () => Deal(shop.BuyBack(at)));
                }
            }
            else
                foreach (ItemInstance item in new List<ItemInstance>(shop.Stock))
                    Row(item, shop.Pricing.BuyPrice(item), () => Deal(shop.Buy(item)));
            if (_identify != null) Money();
        }

        private void Deal(DealOutcome o)
        {
            Ui.Sound?.Invoke(o == DealOutcome.Done ? "sfx_ui_coins" : "sfx_ui_error");
            if (o == DealOutcome.NotEnoughMoney) Owner.Say("Not enough money");
            else if (o == DealOutcome.NoRoom) Owner.Say("No room in the inventory");
        }

        private void Row(ItemInstance item, long price, System.Action buy)
        {
            Button b = Ui.Button(_list, "", buy, "ds-list-button");
            b.name = "buy-" + item.DefinitionId;
            VisualElement row = Ui.Box(b, "ds-row");
            VisualElement tile = Ui.Box(row);
            tile.style.width = tile.style.height = 40;
            tile.style.marginRight = 12;
            tile.Add(Icon.For(item, Session.Db));
            Label name = Ui.Label(row, Session.Catalog.DisplayName(item) + (item.StackCount > 1 ? " ×" + item.StackCount : ""), "ds-grow");
            name.style.color = Ui.RarityColor(item);
            Ui.Label(row, "$" + price.ToString("N0"), Session.Items.Wallet.CanAfford(price) ? "ds-amber" : "ds-bad");
            b.RegisterCallback<PointerEnterEvent>(_ => Owner.ShowItem(b, item));
            b.RegisterCallback<PointerLeaveEvent>(_ => Owner.HideTooltip());
        }
    }

    /// <summary>One of several quest rewards. It stays until something is chosen.</summary>
    public sealed class RewardScreen : UiScreen
    {
        public override bool Pauses => true;
        public override bool Dismissable => false;

        protected override void Build(VisualElement root)
        {
            Core.Save.PendingRewardSave reward = Session.PendingRewards[0];
            var panel = new DecoPanel("Choose a reward", 900);
            root.Add(panel);
            Ui.Label(panel, Session.Db.Quests.Get(reward.QuestId).Name, "ds-amber");
            VisualElement row = Ui.Box(panel, "ds-spread", "ds-gap");
            row.style.flexWrap = Wrap.Wrap;
            foreach (ItemInstance option in reward.Options)
            {
                VisualElement card = Ui.Box(row);
                card.style.alignItems = Align.Center;
                card.style.width = 260;
                VisualElement tile = Ui.Box(card);
                tile.style.width = tile.style.height = 104;
                VisualElement picture = GridView.Tile(Owner, option);
                picture.style.width = picture.style.height = 104;
                tile.Add(picture);
                tile.pickingMode = PickingMode.Position;
                tile.RegisterCallback<PointerEnterEvent>(_ => Owner.ShowItem(tile, option));
                tile.RegisterCallback<PointerLeaveEvent>(_ => Owner.HideTooltip());
                Label name = Ui.Label(card, Session.Catalog.DisplayName(option), "ds-gap");
                name.style.color = Ui.RarityColor(option);
                name.style.whiteSpace = WhiteSpace.Normal;
                name.style.unityTextAlign = UnityEngine.TextAnchor.MiddleCenter;
                Ui.Button(card, "Take", () => Take(option)).name = "take-" + option.InstanceId;
            }
        }

        private void Take(ItemInstance option)
        {
            if (!Session.ChooseReward(option.InstanceId)) return;
            if (Session.PendingRewards.Count > 0) Rebuild(); else Close();
        }
    }
}
