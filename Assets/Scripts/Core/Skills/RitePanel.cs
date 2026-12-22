using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Items;
using DrownedStar.Core.Stats;
using DrownedStar.Core.Save;

namespace DrownedStar.Core.Skills
{
    /// <summary>
    /// The 6-slot Rite panel with 3 Glyph sockets per slot (D41), bound by default to LMB, RMB, Q, E, R, F (D10).
    /// Holds the Rite and Glyph <see cref="ItemInstance"/>s so they survive saves. Enforces class lock, unlock level,
    /// Glyph tag fit and Glyph uniqueness per Rite. Glyphs belong to the slot: replacing the Rite keeps them, and any
    /// that no longer fit are kept but ignored (<see cref="IsGlyphActive"/>), matching the "ignored by code if loaded
    /// from an old save" rule.
    /// </summary>
    public sealed class RitePanel : ISaveable
    {
        /// <summary>Number of Rite slots.</summary>
        public const int SlotCount = 6;
        /// <summary>Glyph sockets per Rite.</summary>
        public const int SocketCount = 3;

        private readonly GameDatabase _db;
        private readonly ItemInstance[] _rites = new ItemInstance[SlotCount];
        private readonly ItemInstance[,] _glyphs = new ItemInstance[SlotCount, SocketCount];
        private readonly int _levelCap;
        private int _characterLevel = 1;
        private StatCollection _ownerStats;
        private int _uidCounter;
        private RiteDef _basic;

        /// <summary>Creates an empty panel for a class.</summary>
        public RitePanel(GameDatabase db, string classId)
        {
            _db = db ?? throw new ArgumentNullException(nameof(db));
            ClassId = classId ?? throw new ArgumentNullException(nameof(classId));
            db.Classes.Get(classId);
            _levelCap = (int)db.RitesData.Rules.RiteLevelCap;
            if ((int)db.RitesData.Rules.RiteSlots != SlotCount || (int)db.RitesData.Rules.GlyphSocketsPerRite != SocketCount)
                throw new DataLoadException(new[] { "rites.json rules: RitePanel supports " + SlotCount + " slots x " + SocketCount + " sockets" });
        }

        /// <summary>Owning class id.</summary>
        public string ClassId { get; }

        /// <summary>Incremented on every change (Rite, Glyph, level, gear bonus). Runtime caches key on it.</summary>
        public int Version { get; private set; }

        /// <summary>When true, every change returns <see cref="RitePanelResult.Locked"/> (in combat outside a safe haven, SKILLS 2).</summary>
        public bool SwapLocked { get; set; }

        /// <summary>Character level (drives unlocks and Rite level). Set by progression.</summary>
        public int CharacterLevel
        {
            get => _characterLevel;
            set { if (value != _characterLevel) { _characterLevel = Math.Max(1, value); Version++; } }
        }

        /// <summary>
        /// The owner's stats, read for the <c>rite_level_add</c> stat (gear/passive bonus to Rite level, SKILLS 10), or
        /// null for no bonus. <see cref="SkillRuntime"/> binds its user's stats when none is set; runtime caches also key
        /// on the stats' version, so gear changes are picked up without touching the panel.
        /// </summary>
        public StatCollection OwnerStats
        {
            get => _ownerStats;
            set { if (value != _ownerStats) { _ownerStats = value; Version++; } }
        }

        /// <summary>Bonus Rite levels from <c>rite_level_add</c> on <see cref="OwnerStats"/> (0 without stats).</summary>
        public double RiteLevelBonus => _ownerStats != null ? _ownerStats.Get(RiteLevelAddStat) : 0;

        /// <summary>Stat id of the Rite level bonus.</summary>
        public const string RiteLevelAddStat = "rite_level_add";

        /// <summary>Current Rite level for all slots: character level + <c>rite_level_add</c>, cap 20 (D40).</summary>
        public int RiteLevel => RiteRules.RiteLevel(_characterLevel, RiteLevelBonus, _levelCap);

        // ------------------------------------------------------------------ queries

        /// <summary>What a slot uses, or null: its Rite, or the <see cref="BasicAttack"/> while the first slot is empty.</summary>
        public RiteDef RiteAt(int slot) => !ValidSlot(slot) ? null : _rites[slot] != null ? _db.Rites.Get(_rites[slot].DefinitionId) : slot == 0 ? _basic : null;

        /// <summary>The plain attack of the weapon in hand (<see cref="BasicAttackFor"/>), used while the first slot holds no Rite; or null.</summary>
        public RiteDef BasicAttack
        {
            get => _basic;
            set { if (value != _basic) { _basic = value; Version++; } }
        }

        /// <summary>The plain attack that goes with a weapon; null is bare hands.</summary>
        public static RiteDef BasicAttackFor(GameDatabase db, WeaponProfile weapon)
        {
            string kind = weapon == null ? "fist" : weapon.IsFirearm ? "firearm" : weapon.IsMelee && !weapon.HasTag("unarmed") && weapon.ItemClass != "brass_knuckles" ? "blade" : "fist";
            foreach (RiteDef r in db.Rites) if (r.BasicAttack == kind) return r;
            throw new KeyNotFoundException("rites.json has no basic_attack '" + kind + "'.");
        }

        /// <summary>Rite item in a slot, or null.</summary>
        public ItemInstance RiteItemAt(int slot) => ValidSlot(slot) ? _rites[slot] : null;

        /// <summary>Glyph definition in a socket, or null.</summary>
        public GlyphDef GlyphAt(int slot, int socket) =>
            ValidSocket(slot, socket) && _glyphs[slot, socket] != null ? _db.Glyphs.Get(_glyphs[slot, socket].DefinitionId) : null;

        /// <summary>Glyph item in a socket, or null.</summary>
        public ItemInstance GlyphItemAt(int slot, int socket) => ValidSocket(slot, socket) ? _glyphs[slot, socket] : null;

        /// <summary>
        /// True when the socket holds a Glyph that affects the Rite: it fits the Rite's tags and no earlier socket holds
        /// the same Glyph id.
        /// </summary>
        public bool IsGlyphActive(int slot, int socket)
        {
            GlyphDef g = GlyphAt(slot, socket);
            RiteDef r = RiteAt(slot);
            if (g == null || r == null || !RiteRules.GlyphFits(g, r)) return false;
            for (int s = 0; s < socket; s++)
            {
                ItemInstance other = _glyphs[slot, s];
                if (other != null && other.DefinitionId == g.Id && IsGlyphActive(slot, s)) return false;
            }
            return true;
        }

        /// <summary>Glyphs that affect the Rite in <paramref name="slot"/>, in socket order.</summary>
        public List<GlyphDef> ActiveGlyphs(int slot)
        {
            var list = new List<GlyphDef>(SocketCount);
            for (int s = 0; s < SocketCount; s++)
                if (IsGlyphActive(slot, s)) list.Add(GlyphAt(slot, s));
            return list;
        }

        /// <summary>Slot holding a Rite id, or -1.</summary>
        public int SlotOf(string riteId)
        {
            for (int i = 0; i < SlotCount; i++)
                if (_rites[i] != null && _rites[i].DefinitionId == riteId) return i;
            return -1;
        }

        /// <summary>First empty slot, or -1.</summary>
        public int FirstEmptySlot()
        {
            for (int i = 0; i < SlotCount; i++) if (_rites[i] == null) return i;
            return -1;
        }

        // ------------------------------------------------------------------ changes

        /// <summary>Checks whether a Rite id could go into a slot without changing anything.</summary>
        public RitePanelResult CanSetRite(int slot, string riteId)
        {
            if (SwapLocked) return RitePanelResult.Locked;
            if (!ValidSlot(slot)) return RitePanelResult.InvalidSlot;
            if (!_db.Rites.TryGet(riteId, out RiteDef rite)) return RitePanelResult.UnknownItem;
            RitePanelResult r = RiteRules.CanSocket(rite, ClassId, _characterLevel);
            if (r != RitePanelResult.Ok) return r;
            int existing = SlotOf(riteId);
            if (existing >= 0 && existing != slot) return RitePanelResult.AlreadySlotted;
            return RitePanelResult.Ok;
        }

        /// <summary>Puts a Rite item in a slot (replacing any Rite there; Glyphs stay). The replaced item is returned in <paramref name="replaced"/>.</summary>
        public RitePanelResult SetRite(int slot, ItemInstance riteItem, out ItemInstance replaced)
        {
            replaced = null;
            if (riteItem == null || riteItem.Kind != ItemKind.Rite) return RitePanelResult.UnknownItem;
            RitePanelResult r = CanSetRite(slot, riteItem.DefinitionId);
            if (r != RitePanelResult.Ok) return r;
            replaced = _rites[slot];
            _rites[slot] = riteItem;
            Version++;
            return RitePanelResult.Ok;
        }

        /// <summary>Convenience: creates a Rite item for <paramref name="riteId"/> and puts it in a slot.</summary>
        public RitePanelResult SetRite(int slot, string riteId) =>
            SetRite(slot, NewItem(ItemKind.Rite, riteId), out _);

        /// <summary>Removes the Rite from a slot (Glyphs stay in the slot). Returns the item, or null.</summary>
        public ItemInstance RemoveRite(int slot)
        {
            if (SwapLocked || !ValidSlot(slot) || _rites[slot] == null) return null;
            ItemInstance it = _rites[slot];
            _rites[slot] = null;
            Version++;
            return it;
        }

        /// <summary>Checks whether a Glyph id could go into a socket without changing anything.</summary>
        public RitePanelResult CanSetGlyph(int slot, int socket, string glyphId)
        {
            if (SwapLocked) return RitePanelResult.Locked;
            if (!ValidSocket(slot, socket)) return RitePanelResult.InvalidSlot;
            if (!_db.Glyphs.TryGet(glyphId, out GlyphDef glyph)) return RitePanelResult.UnknownItem;
            RiteDef rite = _rites[slot] == null ? null : RiteAt(slot);
            if (rite == null) return RitePanelResult.NoRite;
            if (!RiteRules.GlyphFits(glyph, rite)) return RitePanelResult.GlyphIncompatible;
            for (int s = 0; s < SocketCount; s++)
                if (s != socket && _glyphs[slot, s] != null && _glyphs[slot, s].DefinitionId == glyphId) return RitePanelResult.GlyphDuplicate;
            return RitePanelResult.Ok;
        }

        /// <summary>Sockets a Glyph item (replacing any Glyph there, returned in <paramref name="replaced"/>).</summary>
        public RitePanelResult SetGlyph(int slot, int socket, ItemInstance glyphItem, out ItemInstance replaced)
        {
            replaced = null;
            if (glyphItem == null || glyphItem.Kind != ItemKind.Glyph) return RitePanelResult.UnknownItem;
            RitePanelResult r = CanSetGlyph(slot, socket, glyphItem.DefinitionId);
            if (r != RitePanelResult.Ok) return r;
            replaced = _glyphs[slot, socket];
            _glyphs[slot, socket] = glyphItem;
            Version++;
            return RitePanelResult.Ok;
        }

        /// <summary>Convenience: creates a Glyph item for <paramref name="glyphId"/> and sockets it.</summary>
        public RitePanelResult SetGlyph(int slot, int socket, string glyphId) =>
            SetGlyph(slot, socket, NewItem(ItemKind.Glyph, glyphId), out _);

        /// <summary>Removes a Glyph from a socket. Returns the item, or null.</summary>
        public ItemInstance RemoveGlyph(int slot, int socket)
        {
            if (SwapLocked || !ValidSocket(slot, socket) || _glyphs[slot, socket] == null) return null;
            ItemInstance it = _glyphs[slot, socket];
            _glyphs[slot, socket] = null;
            Version++;
            return it;
        }

        /// <summary>Swaps two slots with their Glyphs (re-binding a Rite to another key).</summary>
        public RitePanelResult SwapSlots(int a, int b)
        {
            if (SwapLocked) return RitePanelResult.Locked;
            if (!ValidSlot(a) || !ValidSlot(b)) return RitePanelResult.InvalidSlot;
            if (a == b) return RitePanelResult.Ok;
            (_rites[a], _rites[b]) = (_rites[b], _rites[a]);
            for (int s = 0; s < SocketCount; s++) (_glyphs[a, s], _glyphs[b, s]) = (_glyphs[b, s], _glyphs[a, s]);
            Version++;
            return RitePanelResult.Ok;
        }

        /// <summary>
        /// Default placement for a newly learned Rite (SKILLS 2): its <c>default_slot</c> when that slot is empty, else
        /// the first empty slot. Returns the slot, or -1 (panel full or the Rite cannot be socketed: it stays in the inventory).
        /// </summary>
        public int AutoPlace(ItemInstance riteItem)
        {
            if (riteItem == null || !_db.Rites.TryGet(riteItem.DefinitionId, out RiteDef rite)) return -1;
            int slot = rite.DefaultSlot.HasValue ? rite.DefaultSlot.Value - 1 : -1;
            if (!ValidSlot(slot) || _rites[slot] != null) slot = FirstEmptySlot();
            if (slot < 0) return -1;
            return SetRite(slot, riteItem, out _) == RitePanelResult.Ok ? slot : -1;
        }

        // ------------------------------------------------------------------ save

        /// <inheritdoc/>
        public void WriteTo(SaveGame save)
        {
            save.Character.RiteSlots.Clear();
            for (int i = 0; i < SlotCount; i++)
            {
                var s = new RiteSlotSave { Slot = i, Rite = _rites[i] };
                for (int g = 0; g < SocketCount; g++) s.Glyphs.Add(_glyphs[i, g]);
                save.Character.RiteSlots.Add(s);
            }
        }

        /// <inheritdoc/>
        public void ReadFrom(SaveGame save)
        {
            Array.Clear(_rites, 0, _rites.Length);
            Array.Clear(_glyphs, 0, _glyphs.Length);
            _characterLevel = Math.Max(1, save.Character.Level);
            foreach (RiteSlotSave s in save.Character.RiteSlots)
            {
                if (!ValidSlot(s.Slot))
                    throw new SaveLoadException("rite_slots: slot " + s.Slot + " out of range 0.." + (SlotCount - 1));
                if (s.Rite != null && !_db.Rites.Contains(s.Rite.DefinitionId))
                    throw new SaveLoadException("rite_slots[" + s.Slot + "]: unknown rite '" + s.Rite.DefinitionId + "'");
                _rites[s.Slot] = s.Rite;
                for (int g = 0; g < SocketCount && g < s.Glyphs.Count; g++)
                {
                    ItemInstance gi = s.Glyphs[g];
                    if (gi != null && !_db.Glyphs.Contains(gi.DefinitionId))
                        throw new SaveLoadException("rite_slots[" + s.Slot + "]: unknown glyph '" + gi.DefinitionId + "'");
                    _glyphs[s.Slot, g] = gi;
                }
            }
            Version++;
        }

        // ------------------------------------------------------------------ helpers

        private static bool ValidSlot(int slot) => slot >= 0 && slot < SlotCount;
        private static bool ValidSocket(int slot, int socket) => ValidSlot(slot) && socket >= 0 && socket < SocketCount;

        private ItemInstance NewItem(ItemKind kind, string id) =>
            new ItemInstance { InstanceId = "it_panel_" + (++_uidCounter), Kind = kind, DefinitionId = id };
    }
}
