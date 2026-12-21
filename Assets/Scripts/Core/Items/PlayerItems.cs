using System;
using System.Collections.Generic;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Save;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Items
{
    /// <summary>Result of equipping from the inventory.</summary>
    public sealed class InventoryEquipResult
    {
        /// <summary>Equip outcome (nothing moved unless <see cref="EquipOutcome.Equipped"/>).</summary>
        public EquipOutcome Outcome = EquipOutcome.NotEquipment;
        /// <summary>Displaced items that did not fit back into the inventory: the caller drops them at the player's feet (ITEMS §11).</summary>
        public List<ItemInstance> Overflow = new List<ItemInstance>();
        /// <summary>True when equipped.</summary>
        public bool Success => Outcome == EquipOutcome.Equipped;
    }

    /// <summary>
    /// The player's item state: 12 × 5 inventory, equipment (+ tonic slots), stash tabs (12 × 12) and wallet. Owns
    /// the save mapping (<see cref="ISaveable"/>: character inventory/equipment/tonics/gold and the shared stash).
    /// </summary>
    public sealed class PlayerItems : ISaveable
    {
        /// <summary>Stash tabs created when a save has none (ITEMS §11 recommends 4 in the slice).</summary>
        public const int DefaultStashTabs = 4;

        private readonly ItemCatalog _catalog;
        private readonly List<InventoryGrid> _stash = new List<InventoryGrid>();
        private readonly List<string> _stashNames = new List<string>();

        /// <summary>The 12 × 5 inventory.</summary>
        public InventoryGrid Inventory { get; }

        /// <summary>Equipment and tonic slots.</summary>
        public Equipment Equipment { get; }

        /// <summary>Dollars.</summary>
        public Wallet Wallet { get; } = new Wallet();

        /// <summary>Stash tabs.</summary>
        public IReadOnlyList<InventoryGrid> StashTabs => _stash;

        /// <summary>Stash tab names (parallel to <see cref="StashTabs"/>).</summary>
        public IReadOnlyList<string> StashTabNames => _stashNames;

        /// <summary>Creates empty item state bound to the wearer's stats.</summary>
        public PlayerItems(ItemCatalog catalog, StatCollection stats, int stashTabs = DefaultStashTabs)
        {
            _catalog = catalog ?? throw new ArgumentNullException(nameof(catalog));
            Inventory = InventoryGrid.CreateInventory(catalog);
            Equipment = new Equipment(catalog, stats);
            for (int i = 0; i < stashTabs; i++) AddStashTab("Tab " + (i + 1));
        }

        /// <summary>Adds an empty stash tab.</summary>
        public InventoryGrid AddStashTab(string name)
        {
            var g = InventoryGrid.CreateStashTab(_catalog);
            _stash.Add(g);
            _stashNames.Add(name ?? "");
            return g;
        }

        /// <summary>Picks an item up into the inventory; publishes <see cref="OnItemPickedUp"/> when a bus is given. False when it doesn't fit.</summary>
        public bool TryPickUp(ItemInstance item, IEventBus bus = null, IEntity picker = null)
        {
            if (!Inventory.TryAutoPlace(item)) return false;
            bus?.Publish(new OnItemPickedUp(item, picker));
            return true;
        }

        /// <summary>
        /// Equips an inventory item (into <paramref name="slot"/>, or the default slot), returning displaced items to the
        /// inventory; any that don't fit come back as <see cref="InventoryEquipResult.Overflow"/>.
        /// </summary>
        public InventoryEquipResult EquipFromInventory(string instanceId, int characterLevel, EquipmentSlot? slot = null)
        {
            var res = new InventoryEquipResult();
            GridPlacement p = Inventory.Find(instanceId);
            if (p == null) return res;
            EquipmentSlot? target = slot ?? Equipment.DefaultSlotFor(p.Item);
            if (target == null) return res;
            Inventory.Remove(instanceId);
            EquipResult er = Equipment.Equip(p.Item, target.Value, characterLevel);
            res.Outcome = er.Outcome;
            if (!er.Success)
            {
                Inventory.TryPlace(p.Item, p.X, p.Y);
                return res;
            }
            foreach (ItemInstance d in er.Displaced)
            {
                if (Inventory.CanPlace(d, p.X, p.Y) && Inventory.TryPlace(d, p.X, p.Y)) continue;
                if (!Inventory.TryAutoPlace(d)) res.Overflow.Add(d);
            }
            return res;
        }

        /// <summary>Unequips a slot into the inventory. False (nothing changes) when it doesn't fit.</summary>
        public bool UnequipToInventory(EquipmentSlot slot)
        {
            ItemInstance it = Equipment.Get(slot);
            if (it == null || !Inventory.CanFit(it)) return false;
            Equipment.Unequip(slot);
            Inventory.TryAutoPlace(it);
            return true;
        }

        /// <inheritdoc/>
        public void WriteTo(SaveGame save)
        {
            save.Character.Inventory = Inventory.Snapshot();
            save.Character.Equipment = Equipment.SnapshotSlots();
            save.Character.Tonics = Equipment.SnapshotTonics();
            save.Character.Gold = Wallet.Dollars;
            save.Stash.Tabs = new List<StashTabSave>();
            for (int i = 0; i < _stash.Count; i++)
                save.Stash.Tabs.Add(new StashTabSave { Name = _stashNames[i], Items = _stash[i].Snapshot() });
        }

        /// <inheritdoc/>
        public void ReadFrom(SaveGame save)
        {
            Inventory.Load(save.Character.Inventory);
            Equipment.Load(save.Character.Equipment, save.Character.Tonics);
            Wallet.Set(save.Character.Gold);
            _stash.Clear();
            _stashNames.Clear();
            if (save.Stash?.Tabs != null)
                foreach (StashTabSave t in save.Stash.Tabs)
                {
                    InventoryGrid g = AddStashTab(t.Name);
                    g.Load(t.Items);
                }
            while (_stash.Count < DefaultStashTabs) AddStashTab("Tab " + (_stash.Count + 1));
        }
    }
}
