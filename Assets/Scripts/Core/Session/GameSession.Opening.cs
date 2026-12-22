using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Items;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Save;
using DrownedStar.Core.Skills;

namespace DrownedStar.Core.Session
{
    // The first minutes of a new character: empty hands, then a plain weapon, then the artifact that gives everything else.
    public sealed partial class GameSession
    {
        /// <summary>Quest of the opening.</summary>
        public const string OpeningQuest = "quest_m00_after_hours";
        /// <summary>Zone of the opening, and the same building after the artifact.</summary>
        public const string RuinZone = "z00a_museum_ruin", MuseumZone = "z00m_museum";
        /// <summary>Flags of the opening: the watchman gave up his weapon, the player holds one, the artifact was touched.</summary>
        public const string WatchmanFlag = "flag_watchman_spoke", ArmedFlag = "flag_armed", AwakenedFlag = "flag_awakened";

        /// <summary>Objective that is done when the upper floor of the ruin is reached.</summary>
        public const string UpstairsObjective = "obj_m00_upstairs";

        /// <summary>
        /// False from <see cref="BeginUnarmed"/> until the artifact: no Rites, class action, Sanity loss, passive points,
        /// and no Rites or Glyphs in the loot.
        /// </summary>
        public bool HasMagic { get; private set; } = true;

        /// <summary>Raised when the artifact has given the player the first Rite.</summary>
        public event Action Awakened;

        /// <summary>Takes the weapons and the first Rite of a new character away; the opening gives them back.</summary>
        public void BeginUnarmed()
        {
            if (World.CurrentZone != null) throw new InvalidOperationException("The game already started.");
            HasMagic = false;
            for (int i = 0; i < RitePanel.SlotCount; i++) Skills.Panel.RemoveRite(i);
            foreach (EquipmentSlot slot in new[] { EquipmentSlot.MainHand, EquipmentSlot.OffHand })
            {
                ItemInstance item = Items.Equipment.Get(slot);
                if (item == null || !Items.UnequipToInventory(slot)) continue;
                Items.Inventory.Remove(item.InstanceId);
            }
        }

        /// <summary>True once the watchman spoke and until the player holds a weapon: it lies on the floor.</summary>
        public bool IsFirstWeaponWaiting => !HasMagic && Quests.HasFlag(WatchmanFlag) && !Quests.HasFlag(ArmedFlag);

        /// <summary>Drops the plain weapon of the class at a place.</summary>
        public ItemInstance DropFirstWeapon(Position3 at)
        {
            ItemInstance weapon = StartingItem("main_hand");
            Bus.Publish(new OnItemDropped(weapon, at, OpeningQuest));
            return weapon;
        }

        private ItemInstance StartingItem(string slot)
        {
            foreach (ClassStartingGear g in Db.Classes.Get(Player.ClassId).StartingGear)
                if (g.Slot == slot) return Loot.Generator.Create(g.Base, RarityIds.Common, 1, _lootRng);
            return null;
        }

        /// <summary>Puts the opening behind a new character (a later zone started on its own: editor, tests).</summary>
        public void SkipOpening()
        {
            Quests.TryStart(OpeningQuest);
            foreach (QuestObjective o in Db.Quests.Get(OpeningQuest).Objectives) Quests.CompleteObjective(o.Id);
            Quests.TryTurnIn(OpeningQuest);
            foreach (string flag in new[] { WatchmanFlag, ArmedFlag, AwakenedFlag, LetterFlag }) Quests.SetFlag(flag);
            Quests.TryStart("quest_m01_dead_mans_letter");
        }

        private void ListenForOpening()
        {
            _subscriptions.Add(Bus.Subscribe<OnWorldFlagSet>(e => { if (e.FlagId == AwakenedFlag) Awaken(); }));
            _subscriptions.Add(Bus.Subscribe<OnItemPickedUp>(e =>
            {
                // The first weapon goes straight into the hand.
                if (HasMagic || Skills.MainHand != null || e.Item.Kind != ItemKind.Equipment) return;
                Items.EquipFromInventory(e.Item.InstanceId, Player.Level);
                if (Skills.MainHand != null) Quests.SetFlag(ArmedFlag);
            }));
        }

        private void Awaken()
        {
            if (HasMagic) return;
            HasMagic = true;
            ClassDef cls = Db.Classes.Get(Player.ClassId);
            ItemInstance off = StartingItem("off_hand");
            if (off != null) TakeOrDrop(off, Items.Equipment.Get(EquipmentSlot.OffHand) == null);
            if (Skills.Panel.SlotOf(cls.StartingRite) < 0)
            {
                bool locked = Skills.Panel.SwapLocked;
                Skills.Panel.SwapLocked = false;
                Skills.Panel.AutoPlace(Loot.Generator.CreateRite(cls.StartingRite, _lootRng));
                Skills.Panel.SwapLocked = locked;
            }
            Player.SyncPools();
            Player.Life.Fill();
            Player.Will.Fill();
            Awakened?.Invoke();
        }

        private void TakeOrDrop(ItemInstance item, bool wear)
        {
            if (!Items.TryPickUp(item)) Bus.Publish(new OnItemDropped(item, Player.Position, OpeningQuest));
            else if (wear) Items.EquipFromInventory(item.InstanceId, Player.Level);
        }

        // Characters from before the museum existed have the opening behind them and may travel there.
        private void PassOpening(SaveGame save)
        {
            WorldSave w = save.World;
            if (w.CurrentZone == null || w.ZonesVisited.Contains(RuinZone) || w.Flags.Contains(AwakenedFlag)) return;
            var done = new QuestSave { State = QuestState.Complete };
            foreach (QuestObjective o in Db.Quests.Get(OpeningQuest).Objectives) done.CompletedObjectives.Add(o.Id);
            w.Quests[OpeningQuest] = done;
            foreach (string flag in Db.Quests.Get(OpeningQuest).FlagsSet) if (!w.Flags.Contains(flag)) w.Flags.Add(flag);
            if (!w.Flags.Contains(LetterFlag)) w.Flags.Add(LetterFlag);
            foreach (ZoneWaypoint p in Db.Zones.Get(MuseumZone).Waypoints) if (!w.WaypointsUnlocked.Contains(p.Id)) w.WaypointsUnlocked.Add(p.Id);
        }

        /// <summary>Flag of the curator handing over the letter: the train to Marrow Harbor can be taken.</summary>
        public const string LetterFlag = "flag_has_letter";
    }
}
