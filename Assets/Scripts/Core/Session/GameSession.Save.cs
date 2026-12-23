using System;
using DrownedStar.Core.Data;
using DrownedStar.Core.Dialogue;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;
using DrownedStar.Core.Progression;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Save;
using DrownedStar.Core.World;

namespace DrownedStar.Core.Session
{
    // Everything of a session that outlives the level: the character's name, quests, world, passive tree and the save file.
    public sealed partial class GameSession
    {
        /// <summary>The character's name.</summary>
        public string CharacterName { get; set; } = "";
        /// <summary>Quests and their flags.</summary>
        public QuestSystem Quests { get; private set; }
        /// <summary>Zones, waypoints, havens, lore and unlocked features.</summary>
        public WorldState World { get; private set; }
        /// <summary>Conversations.</summary>
        public DialogueRunner Dialogue { get; private set; }
        /// <summary>The passive tree.</summary>
        public ConstellationAllocator Constellation { get; private set; }
        /// <summary>Mr. Pell's shop.</summary>
        public VendorShop Shop { get; private set; }
        /// <summary>Uses of reagents on items.</summary>
        public ReagentCrafting Crafting { get; private set; }
        /// <summary>Seconds played with this character.</summary>
        public double PlayTimeSeconds { get; private set; }

        private void CreateLongTermSystems()
        {
            Quests = new QuestSystem(Db, Bus, Progression);
            World = new WorldState(Db, Quests, Bus, (amount, reason) => Player.SanitySystem.Lose(amount, reason));
            Dialogue = new DialogueRunner(Db, new QuestDialogueContext(Quests, World, Player.ClassId, () => Player.SanitySystem.State), Bus, _lootRng);
            Constellation = new ConstellationAllocator(Db, Player.ClassId, Player.Stats,
                () => HasMagic ? PassivePoints.Total(_xpRules, Progression.Level, Quests.PassivePointsEarned) : 0, () => World.CurrentZone == null || World.IsInTown);
            Constellation.Changed += Player.SyncPools;
            Crafting = new ReagentCrafting(Loot.Generator);
            Shop = new VendorShop(Loot.Generator, Items, Crafting, Player.ClassId, () => Player.Level, _lootRng);
        }

        /// <summary>Writes the whole session into a new save.</summary>
        public SaveGame Save()
        {
            var save = new SaveGame { SavedAtUtc = DateTime.UtcNow.ToString("o"), PlayTimeSeconds = PlayTimeSeconds };
            save.Character.Name = CharacterName;
            save.Character.TotalXp = Progression.TotalXp;
            foreach (ISaveable s in new ISaveable[] { Player, Items, Skills.Panel, Constellation, Quests, World }) s.WriteTo(save);
            foreach (PendingRewardSave p in _pendingRewards) save.Character.PendingRewards.Add(p.Clone());
            return save;
        }

        /// <summary>Restores a session that was just created for the same class.</summary>
        /// <exception cref="SaveLoadException">The save belongs to another class or names things this build does not know.</exception>
        public void Load(SaveGame save)
        {
            if (save == null) throw new ArgumentNullException(nameof(save));
            if (save.Character.ClassId != Player.ClassId)
                throw new SaveLoadException("The save is a " + save.Character.ClassId + ", not a " + Player.ClassId + ".");
            try
            {
                CharacterName = save.Character.Name;
                PlayTimeSeconds = save.PlayTimeSeconds;
                PassOpening(save);
                PassMarsh(save);
                Progression.Restore(save.Character.TotalXp);
                Player.SetLevel(Progression.Level);
                Quests.ReadFrom(save);
                World.ReadFrom(save);
                HasMagic = World.CurrentZone == null || Quests.HasFlag(AwakenedFlag) || save.Character.RiteSlots.Exists(s => s.Rite != null);
                foreach (string id in World.Defeated) _killedOnce.Add(id); // first-kill loot comes once per character
                RestoreRewards(save);
                Skills.Panel.ReadFrom(save);
                Skills.Panel.CharacterLevel = Progression.Level;
                Items.ReadFrom(save);
                for (int i = 0; i < Items.Equipment.TonicSlotCount; i++) EquipTonic(i, Items.Equipment.GetTonic(i));
                Constellation.ReadFrom(save);
                foreach (string enemy in World.Defeated) _killedOnce.Add(enemy);
                Player.ReadFrom(save); // last: the pools need every bonus in place
            }
            catch (Exception e) when (e is InvalidOperationException || e is ArgumentException || e is System.Collections.Generic.KeyNotFoundException)
            {
                throw new SaveLoadException("The save does not fit this version of the game: " + e.Message, e);
            }
        }
    }
}
