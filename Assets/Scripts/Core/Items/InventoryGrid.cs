using System;
using System.Collections.Generic;

namespace DrownedStar.Core.Items
{
    /// <summary>Outcome of dropping a held item onto a grid cell.</summary>
    public enum GridDropOutcome
    {
        /// <summary>Placed in empty cells; nothing is held afterwards.</summary>
        Placed,
        /// <summary>Exactly one item was under the footprint: it was picked up and is now held (Diablo/PoE swap).</summary>
        Swapped,
        /// <summary>Merged fully into a stack of the same reagent; nothing is held.</summary>
        Merged,
        /// <summary>Merged partly into a full-ish stack; the remainder is still held.</summary>
        PartiallyMerged,
        /// <summary>Two or more items overlap the footprint, or it leaves the grid; nothing changed.</summary>
        Blocked,
    }

    /// <summary>Result of <see cref="InventoryGrid.Drop"/>.</summary>
    public struct GridDropResult
    {
        /// <summary>What happened.</summary>
        public GridDropOutcome Outcome;
        /// <summary>The item now on the cursor (swapped-out item, merge remainder, or the dropped item when blocked), or null.</summary>
        public ItemInstance Held;
    }

    /// <summary>
    /// A shaped-item grid: the 12 × 5 inventory, a 12 × 12 stash tab or the vendor's stock grid. Items occupy w × h
    /// cells (item_bases.json grid; reagents/Rites/Glyphs 1 × 1, tonics 1 × 2). Supports placement, removal, moves,
    /// auto-place (row-major, merging reagent stacks first), swap-on-single-overlap drops and stack merge/split.
    /// </summary>
    public sealed class InventoryGrid : IInventoryGrid
    {
        private readonly ItemCatalog _catalog;
        private readonly List<GridPlacement> _items = new List<GridPlacement>();
        private readonly GridPlacement[,] _cells;

        /// <inheritdoc/>
        public int Width { get; }

        /// <inheritdoc/>
        public int Height { get; }

        /// <inheritdoc/>
        public IReadOnlyList<GridPlacement> Items => _items;

        /// <summary>Raised after any change (place, remove, move, stack change).</summary>
        public event Action Changed;

        /// <summary>Creates an empty grid.</summary>
        public InventoryGrid(ItemCatalog catalog, int width, int height)
        {
            if (width < 1 || height < 1) throw new ArgumentException("grid must be at least 1 × 1");
            _catalog = catalog ?? throw new ArgumentNullException(nameof(catalog));
            Width = width;
            Height = height;
            _cells = new GridPlacement[width, height];
        }

        /// <summary>The player inventory (constants.inventory.grid, 12 × 5).</summary>
        public static InventoryGrid CreateInventory(ItemCatalog catalog)
        {
            var g = catalog.Db.Constants.Inventory.Grid;
            return new InventoryGrid(catalog, (int)g.W, (int)g.H);
        }

        /// <summary>A stash tab (constants.inventory.stash_tab_grid, 12 × 12).</summary>
        public static InventoryGrid CreateStashTab(ItemCatalog catalog)
        {
            var g = catalog.Db.Constants.Inventory.StashTabGrid;
            return new InventoryGrid(catalog, (int)g.W, (int)g.H);
        }

        /// <summary>Item covering a cell, or null.</summary>
        public ItemInstance GetAt(int x, int y) => InBounds(x, y) ? _cells[x, y]?.Item : null;

        /// <summary>Placement of an item by instance id, or null.</summary>
        public GridPlacement Find(string instanceId)
        {
            foreach (GridPlacement p in _items) if (p.Item.InstanceId == instanceId) return p;
            return null;
        }

        /// <summary>True when the grid holds the instance.</summary>
        public bool Contains(string instanceId) => Find(instanceId) != null;

        /// <summary>Number of free cells.</summary>
        public int FreeCells
        {
            get
            {
                int n = 0;
                for (int x = 0; x < Width; x++) for (int y = 0; y < Height; y++) if (_cells[x, y] == null) n++;
                return n;
            }
        }

        private bool InBounds(int x, int y) => x >= 0 && y >= 0 && x < Width && y < Height;

        /// <inheritdoc/>
        public bool CanPlace(ItemInstance item, int x, int y)
        {
            var (w, h) = _catalog.SizeOf(item);
            if (x < 0 || y < 0 || x + w > Width || y + h > Height) return false;
            for (int i = x; i < x + w; i++)
                for (int j = y; j < y + h; j++)
                {
                    GridPlacement c = _cells[i, j];
                    if (c != null && !ReferenceEquals(c.Item, item)) return false;
                }
            return true;
        }

        /// <summary>Places an item at (x, y) when the cells are free. The item must not already be in the grid.</summary>
        public bool TryPlace(ItemInstance item, int x, int y)
        {
            if (item == null) throw new ArgumentNullException(nameof(item));
            if (Contains(item.InstanceId)) throw new InvalidOperationException("item " + item.InstanceId + " is already in this grid");
            if (!CanPlace(item, x, y)) return false;
            Put(new GridPlacement { X = x, Y = y, Item = item });
            Changed?.Invoke();
            return true;
        }

        private void Put(GridPlacement p)
        {
            var (w, h) = _catalog.SizeOf(p.Item);
            for (int i = p.X; i < p.X + w; i++) for (int j = p.Y; j < p.Y + h; j++) _cells[i, j] = p;
            _items.Add(p);
        }

        private void Take(GridPlacement p)
        {
            var (w, h) = _catalog.SizeOf(p.Item);
            for (int i = p.X; i < p.X + w; i++) for (int j = p.Y; j < p.Y + h; j++) if (ReferenceEquals(_cells[i, j], p)) _cells[i, j] = null;
            _items.Remove(p);
        }

        /// <summary>First free spot for an item, scanning rows top to bottom, left to right; null when none.</summary>
        public (int x, int y)? FindFreeSpot(ItemInstance item)
        {
            var (w, h) = _catalog.SizeOf(item);
            for (int y = 0; y + h <= Height; y++)
                for (int x = 0; x + w <= Width; x++)
                    if (CanPlace(item, x, y)) return (x, y);
            return null;
        }

        /// <summary>Room left in existing stacks of the item's reagent.</summary>
        private int StackRoom(ItemInstance item)
        {
            if (item.Kind != ItemKind.Reagent) return 0;
            int max = _catalog.MaxStack(item), room = 0;
            foreach (GridPlacement p in _items) if (_catalog.CanStack(p.Item, item)) room += Math.Max(0, max - p.Item.StackCount);
            return room;
        }

        /// <summary>True when <see cref="TryAutoPlace"/> would succeed.</summary>
        public bool CanFit(ItemInstance item) => StackRoom(item) >= item.StackCount || FindFreeSpot(item).HasValue;

        /// <inheritdoc/>
        /// <remarks>
        /// Reagents first top up existing stacks; any remainder takes a free spot. Atomic: on failure nothing changes.
        /// When the whole stack merges, the incoming instance is consumed (StackCount 0) and not added to the grid.
        /// </remarks>
        public bool TryAutoPlace(ItemInstance item)
        {
            if (item == null) throw new ArgumentNullException(nameof(item));
            if (Contains(item.InstanceId)) throw new InvalidOperationException("item " + item.InstanceId + " is already in this grid");
            int room = StackRoom(item);
            (int x, int y)? spot = null;
            if (room < item.StackCount)
            {
                spot = FindFreeSpot(item);
                if (!spot.HasValue) return false;
            }
            if (room > 0)
            {
                int max = _catalog.MaxStack(item);
                foreach (GridPlacement p in _items)
                {
                    if (item.StackCount == 0) break;
                    if (!_catalog.CanStack(p.Item, item)) continue;
                    int move = Math.Min(max - p.Item.StackCount, item.StackCount);
                    if (move <= 0) continue;
                    p.Item.StackCount += move;
                    item.StackCount -= move;
                }
            }
            if (item.StackCount > 0) Put(new GridPlacement { X = spot.Value.x, Y = spot.Value.y, Item = item });
            Changed?.Invoke();
            return true;
        }

        /// <inheritdoc/>
        public ItemInstance Remove(string instanceId)
        {
            GridPlacement p = Find(instanceId);
            if (p == null) return null;
            Take(p);
            Changed?.Invoke();
            return p.Item;
        }

        /// <summary>Moves an item inside the grid to (x, y) (may overlap its own old cells). False when blocked.</summary>
        public bool TryMove(string instanceId, int x, int y)
        {
            GridPlacement p = Find(instanceId);
            if (p == null || !CanPlace(p.Item, x, y)) return false;
            Take(p);
            Put(new GridPlacement { X = x, Y = y, Item = p.Item });
            Changed?.Invoke();
            return true;
        }

        /// <summary>
        /// Drops a held item with its top-left at (x, y), Diablo/PoE style: empty footprint → placed; one item under
        /// the footprint → a matching reagent stack merges into it, anything else swaps (the old item becomes held);
        /// two or more items, or out of bounds → blocked.
        /// </summary>
        public GridDropResult Drop(ItemInstance held, int x, int y)
        {
            if (held == null) throw new ArgumentNullException(nameof(held));
            if (Contains(held.InstanceId)) throw new InvalidOperationException("held item " + held.InstanceId + " is already in this grid");
            var (w, h) = _catalog.SizeOf(held);
            if (x < 0 || y < 0 || x + w > Width || y + h > Height) return new GridDropResult { Outcome = GridDropOutcome.Blocked, Held = held };
            GridPlacement under = null;
            for (int i = x; i < x + w; i++)
                for (int j = y; j < y + h; j++)
                {
                    GridPlacement c = _cells[i, j];
                    if (c == null || ReferenceEquals(c, under)) continue;
                    if (under != null) return new GridDropResult { Outcome = GridDropOutcome.Blocked, Held = held };
                    under = c;
                }
            if (under == null)
            {
                Put(new GridPlacement { X = x, Y = y, Item = held });
                Changed?.Invoke();
                return new GridDropResult { Outcome = GridDropOutcome.Placed };
            }
            if (_catalog.CanStack(under.Item, held))
            {
                int move = Math.Min(_catalog.MaxStack(held) - under.Item.StackCount, held.StackCount);
                if (move > 0)
                {
                    under.Item.StackCount += move;
                    held.StackCount -= move;
                    Changed?.Invoke();
                    return held.StackCount == 0
                        ? new GridDropResult { Outcome = GridDropOutcome.Merged }
                        : new GridDropResult { Outcome = GridDropOutcome.PartiallyMerged, Held = held };
                }
            }
            Take(under);
            Put(new GridPlacement { X = x, Y = y, Item = held });
            Changed?.Invoke();
            return new GridDropResult { Outcome = GridDropOutcome.Swapped, Held = under.Item };
        }

        /// <summary>
        /// Splits <paramref name="count"/> off a stack into a new held instance with id <paramref name="newInstanceId"/>.
        /// Returns null when the item is missing, not stackable or the count is not smaller than the stack.
        /// </summary>
        public ItemInstance SplitStack(string instanceId, int count, string newInstanceId)
        {
            GridPlacement p = Find(instanceId);
            if (p == null || p.Item.Kind != ItemKind.Reagent || count <= 0 || count >= p.Item.StackCount) return null;
            ItemInstance part = p.Item.Clone(newInstanceId);
            part.StackCount = count;
            p.Item.StackCount -= count;
            Changed?.Invoke();
            return part;
        }

        /// <summary>Total count of a definition id across stacks (reagents) or items.</summary>
        public int CountOf(string definitionId)
        {
            int n = 0;
            foreach (GridPlacement p in _items) if (p.Item.DefinitionId == definitionId) n += p.Item.StackCount;
            return n;
        }

        /// <summary>Removes <paramref name="count"/> units of a stackable definition (emptied stacks leave the grid). Atomic.</summary>
        public bool TryConsume(string definitionId, int count)
        {
            if (count <= 0) return true;
            if (CountOf(definitionId) < count) return false;
            for (int i = _items.Count - 1; i >= 0 && count > 0; i--)
            {
                GridPlacement p = _items[i];
                if (p.Item.DefinitionId != definitionId) continue;
                int take = Math.Min(count, p.Item.StackCount);
                p.Item.StackCount -= take;
                count -= take;
                if (p.Item.StackCount == 0) Take(p);
            }
            Changed?.Invoke();
            return true;
        }

        /// <summary>Removes everything.</summary>
        public void Clear()
        {
            _items.Clear();
            Array.Clear(_cells, 0, _cells.Length);
            Changed?.Invoke();
        }

        /// <summary>Copies of the placements (for saves).</summary>
        public List<GridPlacement> Snapshot()
        {
            var l = new List<GridPlacement>(_items.Count);
            foreach (GridPlacement p in _items) l.Add(new GridPlacement { X = p.X, Y = p.Y, Item = p.Item });
            return l;
        }

        /// <summary>
        /// Replaces the contents with saved placements. Throws <see cref="InvalidOperationException"/> naming the item
        /// when a placement overlaps another or leaves the grid.
        /// </summary>
        public void Load(IEnumerable<GridPlacement> placements)
        {
            Clear();
            if (placements == null) return;
            foreach (GridPlacement p in placements)
            {
                if (p?.Item == null) continue;
                if (Contains(p.Item.InstanceId) || !CanPlace(p.Item, p.X, p.Y))
                    throw new InvalidOperationException("saved item " + p.Item.InstanceId + " (" + p.Item.DefinitionId + ") does not fit at " + p.X + "," + p.Y);
                Put(new GridPlacement { X = p.X, Y = p.Y, Item = p.Item });
            }
            Changed?.Invoke();
        }
    }
}
