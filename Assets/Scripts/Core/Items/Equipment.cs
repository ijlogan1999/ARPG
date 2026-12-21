using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Items
{
    /// <summary>Why an equip attempt failed, or that it worked.</summary>
    public enum EquipOutcome
    {
        /// <summary>Equipped (possibly displacing items).</summary>
        Equipped,
        /// <summary>Not an equipment item.</summary>
        NotEquipment,
        /// <summary>Unidentified items cannot be equipped (constants.identification).</summary>
        Unidentified,
        /// <summary>The base does not list this slot in equip_slots.</summary>
        WrongSlot,
        /// <summary>Character level below level_req.</summary>
        LevelTooLow,
        /// <summary>An attribute below attr_req.</summary>
        AttributesTooLow,
    }

    /// <summary>Result of <see cref="Equipment.Equip"/>.</summary>
    public sealed class EquipResult
    {
        /// <summary>Outcome.</summary>
        public EquipOutcome Outcome;
        /// <summary>Items taken off to make room (old item in the slot, an off-hand blocked by a two-hander, a two-hander replaced by an off-hand). Put them in the inventory, or on the ground if they don't fit.</summary>
        public List<ItemInstance> Displaced = new List<ItemInstance>();
        /// <summary>True when equipped.</summary>
        public bool Success => Outcome == EquipOutcome.Equipped;
    }

    /// <summary>
    /// The 11 equipment slots (CANON / constants.equipment_slots) and the 2 tonic slots. Enforces slot lists from
    /// item_bases.json (either-hand revolvers, knuckles and tomes), two-handers blocking the off-hand except a
    /// bandolier with a two-handed firearm, identification and level/attribute requirements; adds the item's
    /// modifiers to the wearer's <see cref="StatCollection"/> on equip (source = instance id) and removes them on unequip.
    /// </summary>
    public sealed class Equipment
    {
        /// <summary>Item class of the quiver-equivalent off-hand that may accompany a two-handed firearm.</summary>
        public const string BandolierClass = "bandolier";

        private readonly ItemCatalog _catalog;
        private readonly ItemStatCalculator _calc;
        private readonly StatCollection _stats;
        private readonly ItemInstance[] _slots = new ItemInstance[11];
        private readonly ItemProperties[] _props = new ItemProperties[11];
        private readonly ItemInstance[] _tonics;

        /// <summary>Raised after a slot changes.</summary>
        public event Action<EquipmentSlot> Changed;

        /// <summary>Creates empty equipment bound to the wearer's stats (null = no stat bookkeeping, e.g. previews).</summary>
        public Equipment(ItemCatalog catalog, StatCollection stats)
        {
            _catalog = catalog ?? throw new ArgumentNullException(nameof(catalog));
            _calc = new ItemStatCalculator(catalog);
            _stats = stats;
            _tonics = new ItemInstance[(int)catalog.Db.TonicsData.Rules.TonicSlots];
        }

        /// <summary>Item in a slot, or null.</summary>
        public ItemInstance Get(EquipmentSlot slot) => _slots[(int)slot];

        /// <summary>Computed properties of the item in a slot (weapon numbers, defences), or null.</summary>
        public ItemProperties GetProperties(EquipmentSlot slot) => _props[(int)slot];

        /// <summary>Weapon properties of the item in a slot, or null.</summary>
        public WeaponProperties GetWeapon(EquipmentSlot slot) => _props[(int)slot]?.Weapon;

        /// <summary>All equipped (slot, item) pairs in slot order.</summary>
        public IEnumerable<KeyValuePair<EquipmentSlot, ItemInstance>> All()
        {
            for (int i = 0; i < _slots.Length; i++)
                if (_slots[i] != null) yield return new KeyValuePair<EquipmentSlot, ItemInstance>((EquipmentSlot)i, _slots[i]);
        }

        /// <summary>Number of tonic slots.</summary>
        public int TonicSlotCount => _tonics.Length;

        /// <summary>Tonic in a tonic slot (0-based), or null.</summary>
        public ItemInstance GetTonic(int index) => _tonics[index];

        /// <summary>Puts a tonic (or null) into a tonic slot and returns the previous one.</summary>
        public ItemInstance SetTonic(int index, ItemInstance tonic)
        {
            if (tonic != null && tonic.Kind != ItemKind.Tonic) throw new ArgumentException("item " + tonic.InstanceId + " is not a tonic");
            ItemInstance old = _tonics[index];
            _tonics[index] = tonic;
            return old;
        }

        /// <summary>True when the base lists the slot (ring_l/ring_r, main_hand/off_hand for either-hand items).</summary>
        public bool SlotAllowed(ItemInstance item, EquipmentSlot slot)
        {
            if (item == null || item.Kind != ItemKind.Equipment) return false;
            return _catalog.GetBase(item).EquipSlots.Contains(slot.ToId());
        }

        /// <summary>Level, identification and attribute check against the wearer's current stats.</summary>
        public EquipOutcome CheckRequirements(ItemInstance item, int characterLevel)
        {
            if (item == null || item.Kind != ItemKind.Equipment) return EquipOutcome.NotEquipment;
            if (!item.Identified && !_catalog.Db.Constants.Identification.CanEquipUnidentified) return EquipOutcome.Unidentified;
            ItemBaseDef b = _catalog.GetBase(item);
            if (characterLevel < b.LevelReq) return EquipOutcome.LevelTooLow;
            if (_stats != null)
            {
                if (_stats.Get("str") < (b.AttrReq.Str ?? 0)) return EquipOutcome.AttributesTooLow;
                if (_stats.Get("dex") < (b.AttrReq.Dex ?? 0)) return EquipOutcome.AttributesTooLow;
                if (_stats.Get("int") < (b.AttrReq.Int ?? 0)) return EquipOutcome.AttributesTooLow;
            }
            return EquipOutcome.Equipped;
        }

        /// <summary>True when a two-handed main-hand weapon and an off-hand item may be held together (firearm + bandolier).</summary>
        public bool TwoHanderAllowsOffHand(ItemInstance twoHander, ItemInstance offHand)
        {
            ItemBaseDef main = _catalog.GetBase(twoHander);
            ItemBaseDef off = _catalog.GetBase(offHand);
            return main.Tags.Contains("firearm") && off.ItemClass == BandolierClass;
        }

        private bool IsTwoHanded(ItemInstance item) => item != null && _catalog.GetBase(item).Hands >= 2;

        /// <summary>
        /// The slot a click-to-equip should use: the first allowed slot that is empty (rings: left then right;
        /// either-hand items: main then off), otherwise the first allowed slot. Null for non-equipment.
        /// </summary>
        public EquipmentSlot? DefaultSlotFor(ItemInstance item)
        {
            if (item == null || item.Kind != ItemKind.Equipment) return null;
            EquipmentSlot? first = null;
            foreach (string s in _catalog.GetBase(item).EquipSlots)
            {
                EquipmentSlot slot = GameIds.ParseEquipmentSlot(s);
                if (first == null) first = slot;
                if (_slots[(int)slot] != null) continue;
                if (slot == EquipmentSlot.OffHand && IsTwoHanded(_slots[(int)EquipmentSlot.MainHand])
                    && !TwoHanderAllowsOffHand(_slots[(int)EquipmentSlot.MainHand], item)) continue;
                return slot;
            }
            return first;
        }

        /// <summary>
        /// Equips an item into a slot. On success the displaced items are returned for the caller to stow. Nothing
        /// changes on failure.
        /// </summary>
        public EquipResult Equip(ItemInstance item, EquipmentSlot slot, int characterLevel)
        {
            var res = new EquipResult();
            if (item == null || item.Kind != ItemKind.Equipment) { res.Outcome = EquipOutcome.NotEquipment; return res; }
            if (!SlotAllowed(item, slot)) { res.Outcome = EquipOutcome.WrongSlot; return res; }
            EquipOutcome req = CheckRequirements(item, characterLevel);
            if (req != EquipOutcome.Equipped) { res.Outcome = req; return res; }

            ItemInstance old = Unequip(slot);
            if (old != null) res.Displaced.Add(old);
            if (slot == EquipmentSlot.MainHand && IsTwoHanded(item))
            {
                ItemInstance off = _slots[(int)EquipmentSlot.OffHand];
                if (off != null && !TwoHanderAllowsOffHand(item, off)) res.Displaced.Add(Unequip(EquipmentSlot.OffHand));
            }
            else if (slot == EquipmentSlot.OffHand)
            {
                ItemInstance main = _slots[(int)EquipmentSlot.MainHand];
                if (IsTwoHanded(main) && !TwoHanderAllowsOffHand(main, item)) res.Displaced.Add(Unequip(EquipmentSlot.MainHand));
            }
            Put(slot, item);
            res.Outcome = EquipOutcome.Equipped;
            return res;
        }

        private void Put(EquipmentSlot slot, ItemInstance item)
        {
            if (string.IsNullOrEmpty(item.InstanceId)) throw new ArgumentException("equipped items need an instance id (modifier source)");
            int i = (int)slot;
            _slots[i] = item;
            _props[i] = _calc.Compute(item);
            _stats?.AddModifiers(_props[i].Modifiers);
            Changed?.Invoke(slot);
        }

        /// <summary>Takes the item out of a slot (removing its modifiers) and returns it, or null when empty.</summary>
        public ItemInstance Unequip(EquipmentSlot slot)
        {
            int i = (int)slot;
            ItemInstance old = _slots[i];
            if (old == null) return null;
            _stats?.RemoveModifiersFromSource(old.InstanceId);
            _slots[i] = null;
            _props[i] = null;
            Changed?.Invoke(slot);
            return old;
        }

        /// <summary>Recomputes and re-applies an equipped item's modifiers after it changed in place (e.g. identified).</summary>
        public void Refresh(EquipmentSlot slot)
        {
            ItemInstance it = _slots[(int)slot];
            if (it == null) return;
            _stats?.RemoveModifiersFromSource(it.InstanceId);
            _slots[(int)slot] = null;
            Put(slot, it);
        }

        /// <summary>Unique effects of every equipped unique (for the Gameplay effect handlers), in slot order.</summary>
        public List<EffectRef> ActiveUniqueEffects()
        {
            var l = new List<EffectRef>();
            foreach (var kv in All())
            {
                UniqueDef u = _catalog.GetUnique(kv.Value);
                if (u != null && kv.Value.Identified) l.AddRange(u.Effects);
            }
            return l;
        }

        /// <summary>Removes every item (modifiers too) and returns them.</summary>
        public List<ItemInstance> UnequipAll()
        {
            var l = new List<ItemInstance>();
            for (int i = 0; i < _slots.Length; i++) { ItemInstance it = Unequip((EquipmentSlot)i); if (it != null) l.Add(it); }
            return l;
        }

        /// <summary>
        /// Loads saved equipment without requirement checks (a save is trusted; requirements may have been met with
        /// since-removed buffs). Slot legality is still enforced: an item in a slot its base does not allow throws.
        /// </summary>
        public void Load(IDictionary<string, ItemInstance> bySlot, IList<ItemInstance> tonics)
        {
            UnequipAll();
            if (bySlot != null)
                foreach (var kv in bySlot)
                {
                    if (kv.Value == null) continue;
                    EquipmentSlot slot = GameIds.ParseEquipmentSlot(kv.Key);
                    if (!SlotAllowed(kv.Value, slot))
                        throw new InvalidOperationException("saved item " + kv.Value.InstanceId + " (" + kv.Value.DefinitionId + ") cannot be in slot " + kv.Key);
                    Put(slot, kv.Value);
                }
            for (int i = 0; i < _tonics.Length; i++) _tonics[i] = tonics != null && i < tonics.Count ? tonics[i] : null;
        }

        /// <summary>Equipped items by slot id (for saves).</summary>
        public Dictionary<string, ItemInstance> SnapshotSlots()
        {
            var d = new Dictionary<string, ItemInstance>();
            foreach (var kv in All()) d[kv.Key.ToId()] = kv.Value;
            return d;
        }

        /// <summary>Tonic slots (null entries = empty) for saves.</summary>
        public List<ItemInstance> SnapshotTonics() => new List<ItemInstance>(_tonics);
    }
}
