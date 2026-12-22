using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Items;
using DrownedStar.Core.Loot;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Save;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.Session
{
    // What a finished quest hands out. XP, passive points and unlocks are applied by the quest system and the world.
    public sealed partial class GameSession
    {
        private readonly List<PendingRewardSave> _pendingRewards = new List<PendingRewardSave>();

        /// <summary>Rewards the player still has to choose from, oldest first. They are saved until chosen.</summary>
        public IReadOnlyList<PendingRewardSave> PendingRewards => _pendingRewards;

        private void OnRewarded(QuestRewardGrant grant)
        {
            if (grant.Dollars > 0) Bus.Publish(new OnDollarsDropped((long)Math.Round(grant.Dollars), Player.Position, grant.QuestId));
            if (grant.TonicCharges > 0) Player.Tonics.AddCharges(grant.TonicCharges);
            ApplyPermanentMods(grant.QuestId, grant.PermanentMods);
            foreach (QuestRewardsItem reward in grant.Items) GiveReward(grant.QuestId, reward);
            for (int i = 0; i < grant.ReagentsRandom; i++)
                Give(Loot.Generator.CreateReagent(Loot.RollReagent(Player.Level, false, _lootRng), 1, _lootRng), grant.QuestId);
            Player.SyncPools();
        }

        private void GiveReward(string questId, QuestRewardsItem reward)
        {
            switch (reward.Kind)
            {
                case "generated_item":
                    for (int i = 0; i < reward.Count; i++) Give(RollReward(reward), questId);
                    break;
                case "unique":
                    for (int i = 0; i < reward.Count; i++) Give(Known(Loot.Generator.CreateUnique(reward.Unique, Player.Level, _lootRng)), questId);
                    break;
                case "named_item":
                    for (int i = 0; i < reward.Count; i++)
                    {
                        ItemInstance named = Known(Loot.Generator.CreateFromBase(Db.ItemBases.Get(reward.Base), reward.Rarity, Player.Level, _lootRng));
                        named.GivenName = reward.Name;
                        named.GivenMods = reward.FixedMods.Count > 0 ? new List<StatMod>(reward.FixedMods) : null;
                        Give(named, questId);
                    }
                    break;
                case "generated_item_choice":
                    var choice = new PendingRewardSave { QuestId = questId, Pick = reward.Pick ?? 1 };
                    for (int i = 0; i < reward.Count; i++)
                    {
                        // A choice between three revolvers is none: look for another kind of item first.
                        ItemInstance option = RollReward(reward);
                        for (int again = 0; again < 20 && choice.Options.Exists(o => SameSlot(o, option)); again++) option = RollReward(reward);
                        choice.Options.Add(option);
                    }
                    _pendingRewards.Add(choice);
                    break;
                case "rite_choice":
                    var rites = new PendingRewardSave { QuestId = questId, Pick = reward.Count };
                    HashSet<string> owned = OwnedRites();
                    foreach (string id in Db.Classes.Get(Player.ClassId).RitePool)
                        if (reward.RiteUnlockLevels.Contains(Db.Rites.Get(id).UnlockLevel) && !owned.Contains(id))
                            rites.Options.Add(Loot.Generator.CreateRite(id, _lootRng));
                    if (rites.Options.Count > 0) _pendingRewards.Add(rites);
                    break;
                default: throw new InvalidOperationException("unknown quest reward kind " + reward.Kind);
            }
        }

        private ItemInstance RollReward(QuestRewardsItem reward)
        {
            GameDatabase db = Db;
            ItemBaseDef b = Loot.Generator.PickBase(Player.Level, Player.ClassId, reward.Category, reward.ClassAppropriate == true, _lootRng)
                ?? throw new InvalidOperationException("no item base for a quest reward of " + db.Classes.Get(Player.ClassId).Name);
            return Known(Loot.Generator.CreateFromBase(b, reward.Rarity, Player.Level, _lootRng));
        }

        private bool SameSlot(ItemInstance a, ItemInstance b) => Catalog.GetBase(a).ItemClass == Catalog.GetBase(b).ItemClass;

        // The giver says what it is, so it needs no loupe.
        private static ItemInstance Known(ItemInstance item)
        {
            item.Identified = true;
            return item;
        }

        // Into the bag, or to the player's feet when it is full.
        private void Give(ItemInstance item, string questId)
        {
            if (!Items.TryPickUp(item, Bus, Player)) Bus.Publish(new Events.OnItemDropped(item, Player.Position, questId));
        }

        /// <summary>Takes one option of the oldest open reward. False when it is not among them.</summary>
        public bool ChooseReward(string instanceId)
        {
            if (_pendingRewards.Count == 0) return false;
            PendingRewardSave reward = _pendingRewards[0];
            ItemInstance chosen = reward.Options.Find(o => o.InstanceId == instanceId);
            if (chosen == null) return false;
            reward.Options.Remove(chosen);
            if (--reward.Pick <= 0 || reward.Options.Count == 0) _pendingRewards.RemoveAt(0);
            Give(chosen, reward.QuestId);
            return true;
        }

        private void ApplyPermanentMods(string questId, List<StatMod> mods)
        {
            string source = "quest:" + questId;
            Player.Stats.RemoveModifiersFromSource(source);
            foreach (StatMod m in mods) Player.Stats.AddModifier(StatModifier.FromData(m, source));
        }

        // Permanent mods are not in the save: the finished quests say which ones there are.
        private void RestoreRewards(SaveGame save)
        {
            foreach (QuestDef q in Db.Quests)
                if (q.Rewards.PermanentMods.Count > 0 && Quests.GetState(q.Id) == QuestState.Complete) ApplyPermanentMods(q.Id, q.Rewards.PermanentMods);
            _pendingRewards.Clear();
            foreach (PendingRewardSave p in save.Character.PendingRewards) _pendingRewards.Add(p.Clone());
        }
    }
}
