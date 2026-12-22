using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;
using DrownedStar.Core.Skills;
using DrownedStar.Game.Items;
using DrownedStar.Game.Session;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>
    /// Grey-box HUD and inventory (D80: UI Toolkit). Shows Core state; clicking an item equips it through Core, clicking
    /// an equipped item takes it off. The styled UI of UI_SPEC replaces it later.
    /// </summary>
    [RequireComponent(typeof(UIDocument))]
    public sealed class HudView : MonoBehaviour
    {
        private const float Cell = 44, MessageSeconds = 3;
        private static readonly Color Panel = new Color32(0x0E, 0x1A, 0x1D, 235), Raised = new Color32(0x16, 0x26, 0x2A, 255),
            Line = new Color32(0x9A, 0x7B, 0x45, 255), Text = new Color32(0xD8, 0xCD, 0xB4, 255);

        private GameSession _session;
        private Label _vitals, _level, _message;
        private readonly Label[] _rites = new Label[RitePanel.SlotCount];
        private VisualElement _inventory, _grid, _equipment;
        private float _messageLeft;
        private bool _dirty;

        /// <summary>True while the inventory is open.</summary>
        public bool InventoryOpen => _inventory != null && _inventory.style.display == DisplayStyle.Flex;
        /// <summary>True while the mouse is over the open inventory, so clicks must not cast.</summary>
        public bool PointerOverPanel { get; private set; }

        /// <summary>Builds the UI for a session.</summary>
        public void Bind(GameSession session)
        {
            _session = session;
            VisualElement root = GetComponent<UIDocument>().rootVisualElement;
            root.Clear();
            root.pickingMode = PickingMode.Ignore;
            root.style.color = Text;
            root.style.fontSize = 16;

            VisualElement bar = Box(root);
            bar.style.left = 20; bar.style.bottom = 20;
            _level = Add(bar);
            _vitals = Add(bar);

            VisualElement skills = Box(root);
            skills.style.right = 20; skills.style.bottom = 20;
            for (int i = 0; i < _rites.Length; i++) _rites[i] = Add(skills);

            _message = Add(root);
            _message.style.position = Position.Absolute;
            _message.style.top = 40; _message.style.left = 0; _message.style.right = 0;
            _message.style.unityTextAlign = TextAnchor.MiddleCenter;

            BuildInventory(root);
            session.Items.Inventory.Changed += MarkDirty;
            session.Items.Equipment.Changed += OnEquipmentChanged;
            _dirty = true;
        }

        /// <summary>Opens or closes the inventory.</summary>
        public void ToggleInventory()
        {
            bool open = !InventoryOpen;
            _inventory.style.display = open ? DisplayStyle.Flex : DisplayStyle.None;
            if (!open) PointerOverPanel = false;
        }

        /// <summary>Shows a short message.</summary>
        public void Say(string text)
        {
            _message.text = text;
            _messageLeft = MessageSeconds;
        }

        /// <summary>Updates the numbers. Call once per frame, last.</summary>
        public void Refresh()
        {
            var p = _session.Player;
            _level.text = "Level " + _session.Progression.Level + "   XP " + (_session.Progression.LevelProgress * 100).ToString("0") + "%   $"
                + _session.Items.Wallet.Dollars + "   Kills " + _session.Kills;
            _vitals.text = "Life " + Pool(p.Life) + (p.Ward.Max > 0 ? "   Ward " + Pool(p.Ward) : "") + "   Will " + Pool(p.Will) + "   Sanity " + p.SanitySystem.Value.ToString("0") + " (" + p.SanitySystem.State + ")";
            for (int i = 0; i < _rites.Length; i++)
            {
                RiteDef rite = _session.Skills.Panel.RiteAt(i);
                double cooldown = _session.Skills.CooldownRemaining(i);
                _rites[i].style.display = rite == null ? DisplayStyle.None : DisplayStyle.Flex;
                if (rite != null) _rites[i].text = (i + 1) + "  " + rite.Name + (cooldown > 0 ? "  " + cooldown.ToString("0.0") : "");
            }
            if (_messageLeft > 0 && (_messageLeft -= Time.deltaTime) <= 0) _message.text = "";
            if (!_dirty) return;
            _dirty = false;
            RebuildItems();
        }

        private void OnDestroy()
        {
            if (_session == null) return;
            _session.Items.Inventory.Changed -= MarkDirty;
            _session.Items.Equipment.Changed -= OnEquipmentChanged;
        }

        private void MarkDirty() => _dirty = true;
        private void OnEquipmentChanged(EquipmentSlot slot) => _dirty = true;

        private void BuildInventory(VisualElement root)
        {
            _inventory = Box(root);
            _inventory.name = "inventory";
            _inventory.pickingMode = PickingMode.Position;
            _inventory.style.right = 20; _inventory.style.top = 80;
            _inventory.style.display = DisplayStyle.None;
            _inventory.RegisterCallback<PointerEnterEvent>(_ => PointerOverPanel = true);
            _inventory.RegisterCallback<PointerLeaveEvent>(_ => PointerOverPanel = false);
            Add(_inventory).text = "Equipped (click to take off)";
            _equipment = new VisualElement();
            _inventory.Add(_equipment);
            Add(_inventory).text = "Inventory (click to equip)";
            InventoryGrid grid = _session.Items.Inventory;
            _grid = new VisualElement();
            _grid.style.width = grid.Width * Cell;
            _grid.style.height = grid.Height * Cell;
            _grid.style.backgroundColor = Raised;
            _inventory.Add(_grid);
        }

        private void RebuildItems()
        {
            _equipment.Clear();
            foreach (KeyValuePair<EquipmentSlot, ItemInstance> e in _session.Items.Equipment.All())
            {
                if (e.Value == null) continue;
                EquipmentSlot slot = e.Key;
                Button b = ItemButton(e.Value, slot + ": " + _session.Catalog.DisplayName(e.Value), () => TakeOff(slot));
                _equipment.Add(b);
            }
            _grid.Clear();
            foreach (GridPlacement p in _session.Items.Inventory.Items)
            {
                ItemInstance item = p.Item;
                (int w, int h) = _session.Catalog.SizeOf(item);
                string label = _session.Catalog.DisplayName(item) + (item.StackCount > 1 ? " x" + item.StackCount : "");
                Button b = ItemButton(item, label, () => Equip(item));
                b.style.position = Position.Absolute;
                b.style.left = p.X * Cell; b.style.top = p.Y * Cell;
                b.style.width = w * Cell; b.style.height = h * Cell;
                b.style.fontSize = 9;
                b.style.whiteSpace = WhiteSpace.Normal;
                b.style.overflow = Overflow.Hidden;
                _grid.Add(b);
            }
        }

        private void Equip(ItemInstance item)
        {
            InventoryEquipResult r = _session.Items.EquipFromInventory(item.InstanceId, _session.Player.Level);
            Say(r.Success ? "Equipped " + _session.Catalog.DisplayName(item) : "Cannot equip: " + r.Outcome);
        }

        private void TakeOff(EquipmentSlot slot)
        {
            if (!_session.Items.UnequipToInventory(slot)) Say("No room in the inventory");
        }

        private static string Pool(Resource r) => r.Current.ToString("0") + "/" + r.Max.ToString("0");

        private static Button ItemButton(ItemInstance item, string text, Action onClick)
        {
            var b = new Button(onClick) { text = text };
            b.style.color = LootView.RarityColor(item);
            b.style.backgroundColor = Raised;
            b.style.marginLeft = b.style.marginRight = b.style.marginTop = b.style.marginBottom = 0;
            b.style.paddingLeft = b.style.paddingRight = 2;
            Border(b);
            return b;
        }

        private static Label Add(VisualElement parent)
        {
            var l = new Label { pickingMode = PickingMode.Ignore };
            parent.Add(l);
            return l;
        }

        private static VisualElement Box(VisualElement parent)
        {
            var v = new VisualElement { pickingMode = PickingMode.Ignore };
            v.style.position = Position.Absolute;
            v.style.backgroundColor = Panel;
            v.style.paddingLeft = v.style.paddingRight = v.style.paddingTop = v.style.paddingBottom = 10;
            Border(v);
            parent.Add(v);
            return v;
        }

        private static void Border(VisualElement v)
        {
            v.style.borderLeftWidth = v.style.borderRightWidth = v.style.borderTopWidth = v.style.borderBottomWidth = 1;
            v.style.borderLeftColor = v.style.borderRightColor = v.style.borderTopColor = v.style.borderBottomColor = Line;
        }
    }
}
