using DrownedStar.Core.Data;
using DrownedStar.Core.Items;
using DrownedStar.Core.Skills;

namespace DrownedStar.Core.Session
{
    // What a player does with items outside of combat: craft, drink-belt, Rites and Glyphs. Items move between the
    // inventory and their place here, so a screen can never lose or copy one.
    public sealed partial class GameSession
    {
        /// <summary>Texts of items for this character.</summary>
        public ItemDescriber Describer => _describer ?? (_describer = new ItemDescriber(Catalog, Items, () => Player.Level));
        private ItemDescriber _describer;

        /// <summary>Uses one reagent of the inventory on an item that is worn or carried.</summary>
        public CraftResult UseReagent(string reagentId, ItemInstance target)
        {
            if (Items.Inventory.CountOf(reagentId) == 0) return new CraftResult { Outcome = CraftOutcome.NothingToDo };
            CraftResult r = Crafting.Apply(reagentId, target, _lootRng);
            if (r.Consumed) Items.Inventory.TryConsume(reagentId, 1);
            if (r.SanityCost > 0) Player.SanitySystem.Lose(r.SanityCost, "reagent");
            foreach (var worn in Items.Equipment.All())
                if (worn.Value == target) { Items.Equipment.Refresh(worn.Key); break; }
            return r;
        }

        /// <summary>Has the vendor identify everything carried.</summary>
        public DealOutcome IdentifyAll()
        {
            DealOutcome o = Shop.IdentifyAll(out double sanity);
            if (sanity > 0) Player.SanitySystem.Lose(sanity, "identify");
            return o;
        }

        /// <summary>
        /// Puts a carried tonic on the belt: over one of its own kind, else into an empty slot, else into slot 1. The old
        /// tonic goes to the inventory.
        /// </summary>
        public bool BeltTonic(ItemInstance tonic, int slot = -1)
        {
            if (tonic == null || tonic.Kind != ItemKind.Tonic || !Items.Inventory.Contains(tonic.InstanceId)) return false;
            string kind = Db.Tonics.Get(tonic.DefinitionId).Kind;
            for (int pass = 0; slot < 0 && pass < 2; pass++)
                for (int i = 0; i < Items.Equipment.TonicSlotCount && slot < 0; i++)
                {
                    ItemInstance now = Items.Equipment.GetTonic(i);
                    if (pass == 0 ? now != null && Db.Tonics.Get(now.DefinitionId).Kind == kind : now == null) slot = i;
                }
            if (slot < 0) slot = 0;
            Items.Inventory.Remove(tonic.InstanceId);
            ItemInstance old = EquipTonic(slot, tonic);
            if (old != null) Items.TryPickUp(old); // same size as the one just removed, so it always fits
            return true;
        }

        /// <summary>Puts a carried Rite into a slot; the Rite that was there goes to the inventory.</summary>
        public RitePanelResult SlotRite(int slot, ItemInstance rite)
        {
            if (rite == null || rite.Kind != ItemKind.Rite) return RitePanelResult.UnknownItem;
            RitePanelResult r = Skills.Panel.SetRite(slot, rite, out ItemInstance old);
            if (r != RitePanelResult.Ok) return r;
            Items.Inventory.Remove(rite.InstanceId);
            if (old != null) Items.TryPickUp(old);
            return r;
        }

        /// <summary>Puts a carried Glyph into a socket; the Glyph that was there goes to the inventory.</summary>
        public RitePanelResult SocketGlyph(int slot, int socket, ItemInstance glyph)
        {
            if (glyph == null || glyph.Kind != ItemKind.Glyph) return RitePanelResult.UnknownItem;
            RitePanelResult r = Skills.Panel.SetGlyph(slot, socket, glyph, out ItemInstance old);
            if (r != RitePanelResult.Ok) return r;
            Items.Inventory.Remove(glyph.InstanceId);
            if (old != null) Items.TryPickUp(old);
            return r;
        }

        /// <summary>Takes a Glyph out of a socket into the inventory; false when there is none or no room.</summary>
        public bool TakeGlyph(int slot, int socket)
        {
            ItemInstance g = Skills.Panel.GlyphItemAt(slot, socket);
            if (g == null || Skills.Panel.SwapLocked || !Items.Inventory.CanFit(g)) return false;
            return Items.TryPickUp(Skills.Panel.RemoveGlyph(slot, socket));
        }
    }
}
