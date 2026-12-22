using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;
using DrownedStar.Core.Skills;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>Worn items around a figure, the belt and the grid (UI_SPEC 4.2).</summary>
    public sealed class InventoryScreen : UiScreen
    {
        // Slot, x, y, width, height on the doll.
        private static readonly (EquipmentSlot slot, float x, float y, float w, float h, string name)[] Doll =
        {
            (EquipmentSlot.MainHand, 0, 40, 104, 200, "Main hand"), (EquipmentSlot.OffHand, 520, 40, 104, 200, "Off hand"),
            (EquipmentSlot.Head, 260, 0, 104, 96, "Head"), (EquipmentSlot.Body, 260, 104, 104, 148, "Body"), (EquipmentSlot.Belt, 260, 260, 104, 50, "Belt"),
            (EquipmentSlot.Hands, 130, 214, 104, 96, "Hands"), (EquipmentSlot.Feet, 390, 214, 104, 96, "Feet"),
            (EquipmentSlot.Amulet, 182, 60, 52, 52, "Amulet"), (EquipmentSlot.Charm, 390, 60, 52, 52, "Charm"),
            (EquipmentSlot.RingL, 182, 138, 52, 52, "Ring"), (EquipmentSlot.RingR, 390, 138, 52, 52, "Ring"),
        };
        private VisualElement _doll, _belt;
        private GridView _grid;
        private Label _money;

        public override ScreenSide Side => ScreenSide.Right;

        /// <summary>The grid (for tests).</summary>
        public GridView Grid => _grid;
        /// <summary>The element of an equipment slot (for tests).</summary>
        public VisualElement SlotElement(EquipmentSlot slot) => _doll.Q("slot-" + slot);

        protected override void Build(VisualElement root)
        {
            var panel = new DecoPanel("Inventory");
            panel.AddToClassList("ds-right");
            root.Add(panel);
            _doll = Ui.Box(panel);
            _doll.style.width = 624;
            _doll.style.height = 316;
            _belt = Ui.Box(panel, "ds-row");
            _belt.style.justifyContent = Justify.Center;
            _belt.style.marginBottom = 10;
            _grid = new GridView(Owner, Session.Items.Inventory) { Use = Use, Send = Send, Price = Price };
            panel.Add(_grid);
            VisualElement foot = Ui.Box(panel, "ds-spread", "ds-gap");
            _money = Ui.Label(foot, "", "ds-amber");
            Ui.Label(foot, "Click: take   Right click: use   Shift: compare   Alt: details", "ds-faint", "ds-small");
            Session.Items.Equipment.Changed += OnEquipment;
            RefreshWorn();
        }

        public override void OnClosed() => Session.Items.Equipment.Changed -= OnEquipment;
        public override void Tick() => _money.text = "$" + Session.Items.Wallet.Dollars.ToString("N0");
        private void OnEquipment(EquipmentSlot slot) => RefreshWorn();

        private string Price(ItemInstance item) =>
            Owner.Find<VendorScreen>() == null || !Session.Shop.Pricing.CanSell(item) ? null : "Sells for $" + Session.Shop.Pricing.SellPrice(item).ToString("N0") + " (Ctrl+click)";

        private void RefreshWorn()
        {
            Owner.HideTooltip();
            _doll.Clear();
            foreach (var d in Doll)
            {
                EquipmentSlot slot = d.slot;
                VisualElement v = SlotBox(_doll, "slot-" + slot, d.x, d.y, d.w, d.h, Session.Items.Equipment.Get(slot), d.name);
                v.RegisterCallback<PointerDownEvent>(e => ClickSlot(slot, e));
            }
            _belt.Clear();
            for (int i = 0; i < Session.Items.Equipment.TonicSlotCount; i++)
            {
                int at = i;
                VisualElement v = SlotBox(_belt, "tonic-" + i, 0, 0, 52, 70, Session.Items.Equipment.GetTonic(i), "Tonic");
                v.style.position = Position.Relative;
                v.style.marginLeft = v.style.marginRight = 6;
                v.RegisterCallback<PointerDownEvent>(e => ClickTonic(at));
            }
        }

        private VisualElement SlotBox(VisualElement parent, string name, float x, float y, float w, float h, ItemInstance item, string label)
        {
            var v = new VisualElement { name = name };
            v.AddToClassList("ds-slot");
            v.style.position = Position.Absolute;
            v.style.left = x; v.style.top = y; v.style.width = w; v.style.height = h;
            parent.Add(v);
            if (item == null) { Ui.Label(v, label, "ds-slot-name"); return v; }
            VisualElement tile = GridView.Tile(Owner, item);
            tile.style.left = 0; tile.style.top = 0; tile.style.right = 0; tile.style.bottom = 0;
            v.Add(tile);
            v.RegisterCallback<PointerEnterEvent>(_ => { if (Owner.Held == null) Owner.ShowItem(v, item); });
            v.RegisterCallback<PointerLeaveEvent>(_ => Owner.HideTooltip());
            return v;
        }

        // Changing gear rebuilds the doll, so work with values, not with the clicked element.
        private void ClickSlot(EquipmentSlot slot, PointerDownEvent e)
        {
            Equipment worn = Session.Items.Equipment;
            ItemInstance now = worn.Get(slot);
            if (Owner.Held != null) { PutOn(Owner.Held, slot); return; }
            if (now == null) return;
            if (Owner.Reagent != null) { Owner.ApplyReagent(now); return; }
            if (e.button == 1) { if (!Session.Items.UnequipToInventory(slot)) Owner.Say("No room in the inventory"); return; }
            if (e.button == 0) Owner.Hold(worn.Unequip(slot));
        }

        private void PutOn(ItemInstance held, EquipmentSlot slot)
        {
            EquipResult r = Session.Items.Equipment.Equip(held, slot, Session.Player.Level);
            if (!r.Success) { Owner.Say("Cannot wear it: " + GameUi.Spaced(r.Outcome.ToString())); return; }
            Owner.Hold(null);
            foreach (ItemInstance old in r.Displaced)
                if (Owner.Held == null) Owner.Hold(old);
                else if (!Session.Items.TryPickUp(old)) Owner.Host.DropItem(old);
        }

        private void ClickTonic(int slot)
        {
            if (Owner.Held == null || Owner.Held.Kind != ItemKind.Tonic) return;
            ItemInstance old = Session.EquipTonic(slot, Owner.Held);
            Owner.Hold(old);
            RefreshWorn();
        }

        private void Use(ItemInstance item)
        {
            switch (item.Kind)
            {
                case ItemKind.Equipment:
                    InventoryEquipResult r = Session.Items.EquipFromInventory(item.InstanceId, Session.Player.Level);
                    if (!r.Success) Owner.Say("Cannot wear it: " + GameUi.Spaced(r.Outcome.ToString()));
                    foreach (ItemInstance o in r.Overflow) Owner.Host.DropItem(o);
                    break;
                case ItemKind.Tonic:
                    Session.BeltTonic(item);
                    RefreshWorn();
                    break;
                case ItemKind.Reagent: Owner.AimReagent(item); break;
                case ItemKind.Rite:
                    int slot = Session.Skills.Panel.FirstEmptySlot();
                    if (slot < 0) { Owner.Open(new RiteScreen()); break; }
                    RitePanelResult s = Session.SlotRite(slot, item);
                    Owner.Say(s == RitePanelResult.Ok ? "Rite ready: " + Session.Catalog.DisplayName(item) : "Cannot use it: " + GameUi.Spaced(s.ToString()));
                    break;
                case ItemKind.Glyph: Owner.Open(new RiteScreen()); break;
            }
        }

        // Ctrl+click: to the stash, to the vendor, else wear it.
        private void Send(ItemInstance item)
        {
            StashScreen stash = Owner.Find<StashScreen>();
            if (stash != null) { stash.Take(item); return; }
            if (Owner.Find<VendorScreen>() != null)
            {
                if (Session.Shop.Sell(item.InstanceId) != DealOutcome.Done) Owner.Say("Mr. Pell does not want it");
                else Ui.Sound?.Invoke("sfx_ui_coins");
                return;
            }
            Use(item);
        }
    }
}
