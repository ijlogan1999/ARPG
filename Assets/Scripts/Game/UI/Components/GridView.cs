using System;
using DrownedStar.Core.Items;
using UnityEngine;
using UnityEngine.UIElements;

namespace DrownedStar.Game.UI
{
    /// <summary>
    /// An inventory grid: left click takes an item onto the cursor and puts it down again, right click uses it, Ctrl+click
    /// sends it to the other side.
    /// </summary>
    public sealed class GridView : VisualElement
    {
        /// <summary>Size of a cell in an inventory.</summary>
        public const float Cell = 52;

        private readonly GameUi _ui;
        private readonly InventoryGrid _grid;
        private readonly float _cell;
        private readonly VisualElement _items, _preview;
        private VisualElement _hovered;
        private string _filter = "";

        /// <summary>Right click on an item.</summary>
        public Action<ItemInstance> Use;
        /// <summary>Ctrl+click on an item.</summary>
        public Action<ItemInstance> Send;
        /// <summary>A price line for the tooltip.</summary>
        public Func<ItemInstance, string> Price;

        /// <summary>Creates a view that follows the grid while it is on screen.</summary>
        public GridView(GameUi ui, InventoryGrid grid, float cell = Cell)
        {
            _ui = ui;
            _grid = grid;
            _cell = cell;
            style.width = grid.Width * cell;
            style.height = grid.Height * cell;
            style.backgroundColor = Ui.Rgb(0x0A1315);
            generateVisualContent += DrawLines;
            _items = Ui.Box(this, "ds-layer");
            _preview = Ui.Box(this);
            _preview.style.position = Position.Absolute;
            _preview.Show(false);
            RegisterCallback<PointerMoveEvent>(e => Move(e.localPosition));
            RegisterCallback<PointerLeaveEvent>(_ => { _preview.Show(false); Hover(null, null); });
            RegisterCallback<PointerDownEvent>(Down);
            RegisterCallback<AttachToPanelEvent>(_ => { _grid.Changed += Refresh; Refresh(); });
            RegisterCallback<DetachFromPanelEvent>(_ => _grid.Changed -= Refresh);
        }

        /// <summary>Dims everything whose name or text does not contain this.</summary>
        public string Filter
        {
            set { _filter = value ?? ""; Refresh(); }
        }

        /// <summary>The element that shows an item (for tests and tooltips), or null.</summary>
        public VisualElement ElementOf(string instanceId) => _items.Q("item-" + instanceId);

        private void Refresh()
        {
            Hover(null, null);
            _items.Clear();
            foreach (GridPlacement p in _grid.Items)
            {
                (int w, int h) = _ui.Session.Catalog.SizeOf(p.Item);
                VisualElement v = Tile(_ui, p.Item);
                v.style.position = Position.Absolute;
                v.style.left = p.X * _cell + 1;
                v.style.top = p.Y * _cell + 1;
                v.style.width = w * _cell - 2;
                v.style.height = h * _cell - 2;
                if (_filter.Length > 0 && !Matches(p.Item)) v.style.opacity = 0.2f;
                _items.Add(v);
            }
        }

        private bool Matches(ItemInstance item)
        {
            if (Contains(_ui.Session.Catalog.DisplayName(item))) return true;
            foreach (TextLine l in _ui.Session.Describer.Describe(item)) if (Contains(l.Text)) return true;
            return false;
        }

        private bool Contains(string text) => text.IndexOf(_filter, StringComparison.OrdinalIgnoreCase) >= 0;

        /// <summary>The picture of an item: icon, rarity border and pips, stack size, a red tint when it cannot be worn.</summary>
        public static VisualElement Tile(GameUi ui, ItemInstance item)
        {
            var v = new VisualElement { name = "item-" + item.InstanceId, pickingMode = PickingMode.Ignore };
            v.AddToClassList("ds-cell-item");
            v.Border(Ui.RarityBorder(item));
            if (item.Kind == ItemKind.Equipment)
            {
                EquipOutcome o = ui.Session.Items.Equipment.CheckRequirements(item, ui.Session.Player.Level);
                if (o == EquipOutcome.LevelTooLow || o == EquipOutcome.AttributesTooLow) v.style.backgroundColor = new Color(0.36f, 0.12f, 0.1f, 0.8f);
            }
            Icon icon = Icon.For(item, ui.Session.Db);
            if (!item.Identified) icon.style.opacity = 0.35f;
            v.Add(icon);
            if (!item.Identified) Ui.Label(v, "?", "ds-stack");
            if (item.StackCount > 1) Ui.Label(v, item.StackCount.ToString(), "ds-stack");
            // Pips say the rarity without colour.
            int pips = item.Kind == ItemKind.Equipment || item.Kind == ItemKind.Tonic ? RarityIds.Rank(item.Rarity) : 0;
            for (int i = 0; i < pips; i++)
            {
                VisualElement pip = Ui.Box(v);
                pip.style.position = Position.Absolute;
                pip.style.left = 4 + i * 8; pip.style.top = 4;
                pip.style.width = pip.style.height = 5;
                pip.style.rotate = new Rotate(45);
                pip.style.backgroundColor = Ui.RarityColor(item);
            }
            return v;
        }

        private void DrawLines(MeshGenerationContext ctx)
        {
            Painter2D p = ctx.painter2D;
            p.strokeColor = Ui.Rgb(0x223236);
            p.lineWidth = 1;
            p.BeginPath();
            for (int x = 0; x <= _grid.Width; x++) { p.MoveTo(new Vector2(x * _cell, 0)); p.LineTo(new Vector2(x * _cell, _grid.Height * _cell)); }
            for (int y = 0; y <= _grid.Height; y++) { p.MoveTo(new Vector2(0, y * _cell)); p.LineTo(new Vector2(_grid.Width * _cell, y * _cell)); }
            p.Stroke();
        }

        private void Move(Vector2 at)
        {
            if (_ui.Held == null)
            {
                _preview.Show(false);
                ItemInstance item = _grid.GetAt((int)(at.x / _cell), (int)(at.y / _cell));
                Hover(item, item == null ? null : ElementOf(item.InstanceId));
                return;
            }
            Hover(null, null);
            (int x, int y, int w, int h) = Spot(at);
            int blockers = Blockers(x, y, w, h);
            Color c = blockers == 0 ? Ui.Good : blockers == 1 ? Ui.Safe : Ui.Bad;
            c.a = 0.3f;
            _preview.style.left = x * _cell; _preview.style.top = y * _cell;
            _preview.style.width = w * _cell; _preview.style.height = h * _cell;
            _preview.style.backgroundColor = c;
            _preview.Show(true);
        }

        private int Blockers(int x, int y, int w, int h)
        {
            ItemInstance first = null;
            for (int i = x; i < x + w; i++)
                for (int j = y; j < y + h; j++)
                {
                    ItemInstance there = _grid.GetAt(i, j);
                    if (there == null || there == first) continue;
                    if (first != null) return 2;
                    first = there;
                }
            return first == null ? 0 : 1;
        }

        // The held item lies centred under the cursor, kept inside the grid.
        private (int x, int y, int w, int h) Spot(Vector2 at)
        {
            (int w, int h) = _ui.Session.Catalog.SizeOf(_ui.Held);
            int x = Mathf.Clamp(Mathf.RoundToInt(at.x / _cell - w / 2f), 0, _grid.Width - w);
            int y = Mathf.Clamp(Mathf.RoundToInt(at.y / _cell - h / 2f), 0, _grid.Height - h);
            return (x, y, w, h);
        }

        private void Hover(ItemInstance item, VisualElement v)
        {
            if (v == _hovered) return;
            if (_hovered != null) _ui.HideTooltip();
            _hovered = v;
            if (v != null) _ui.ShowItem(v, item, Price?.Invoke(item));
        }

        private void Down(PointerDownEvent e)
        {
            Vector2 at = e.localPosition;
            if (_ui.Held != null)
            {
                if (e.button != 0) return;
                (int x, int y, _, _) = Spot(at);
                GridDropResult r = _grid.Drop(_ui.Held, x, y);
                _ui.Hold(r.Held);
                _preview.Show(false);
                return;
            }
            ItemInstance item = _grid.GetAt((int)(at.x / _cell), (int)(at.y / _cell));
            if (item == null) return;
            if (_ui.Reagent != null) { if (e.button == 0) _ui.ApplyReagent(item); return; }
            Hover(null, null);
            if (e.button == 1) { Use?.Invoke(item); return; }
            if (e.button != 0) return;
            if (e.ctrlKey) { Send?.Invoke(item); return; }
            _grid.Remove(item.InstanceId);
            _ui.Hold(item);
        }
    }
}
