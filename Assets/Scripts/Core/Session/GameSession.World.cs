using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;
using DrownedStar.Core.Loot;
using DrownedStar.Core.World;

namespace DrownedStar.Core.Session
{
    // What the player does to the things of a zone.
    public sealed partial class GameSession
    {
        /// <summary>Opens a chest or secret once and drops what is in it. Null when it was open already.</summary>
        public LootResult OpenContainer(string containerId, string lootTable, int areaLevel, Position3 position)
        {
            Db.LootTables.Get(lootTable);
            if (!World.MarkOpened(containerId)) return null;
            return Loot.Drop(lootTable, ContainerContext(areaLevel), _lootRng, Bus, position, containerId);
        }

        private LootContext ContainerContext(int areaLevel) => new LootContext
        {
            AreaLevel = areaLevel, MonsterRarity = MonsterRarity.Normal, PlayerClassId = Player.ClassId,
            SanityState = Player.SanitySystem.State, FirstKill = true, OwnedRiteIds = OwnedRites(), NoMagic = !HasMagic,
        };

        /// <summary>Picks up a quest item from the level. False when the inventory has no room.</summary>
        public bool TakeQuestItem(string questItemId) =>
            Items.TryPickUp(Loot.Generator.CreateQuestItem(questItemId, _lootRng), Bus, Player);

        /// <summary>Where a character appears in the current zone: its checkpoint, or the first entrance.</summary>
        public Position3 CheckpointPosition()
        {
            ZoneDef zone = Db.Zones.Get(World.CurrentZone);
            // The ruined museum has no waypoint: who has been upstairs starts again at the head of the service stair.
            if (zone.Id == RuinZone && Quests.IsObjectiveComplete(UpstairsObjective))
                foreach (ZoneStair s in zone.Stairs) if (s.Dir == "down") return ZoneMap.Place(zone, s.Submap, s.PosM);
            Save.CheckpointSave c = World.Checkpoint;
            if (c != null && c.ZoneId == zone.Id)
            {
                if (c.Kind == "waypoint") foreach (var w in zone.Waypoints) if (w.Id == c.Id) return ZoneMap.Place(zone, w.Submap, w.PosM);
                if (c.Kind == "haven") foreach (ZoneHaven h in zone.Havens) if (h.Id == c.Id) return ZoneMap.Place(zone, h.Submap, h.PosM);
                foreach (ZoneEntrance e in zone.Entrances) if (e.From == c.Id) return ZoneMap.Place(zone, e.Submap, e.PosM);
                // Coming back: the exit that leads where the player came from.
                foreach (ZoneExit e in zone.Exits) if (e.To == c.Id) return ZoneMap.Place(zone, e.Submap, e.PosM);
            }
            return ZoneMap.Place(zone, zone.Entrances[0].Submap, zone.Entrances[0].PosM);
        }

        /// <summary>False while a stair's door is locked.</summary>
        public bool IsStairOpen(ZoneStair stair) => stair.NeedsFlag == null || Quests.HasFlag(stair.NeedsFlag);

        /// <summary>Where a stair of the current zone leads: the place of its other end.</summary>
        public Position3 OtherEnd(ZoneStair stair)
        {
            ZoneDef zone = Db.Zones.Get(World.CurrentZone);
            foreach (ZoneStair s in zone.Stairs) if (s != stair && s.Dir != stair.Dir) return ZoneMap.Place(zone, s.Submap, s.PosM);
            throw new System.InvalidOperationException("zones.json " + zone.Id + ": a stair " + stair.Dir + " has no other end");
        }

        /// <summary>Monster level near a place: that of the closest fixed pack, or the zone's lowest.</summary>
        public int AreaLevelAt(Position3 position)
        {
            ZoneDef zone = Db.Zones.Get(World.CurrentZone);
            int level = zone.LevelRange.MinInt;
            double best = double.MaxValue;
            foreach (ZoneFixedPack p in zone.FixedPacks)
            {
                double d = ZoneMap.Distance(ZoneMap.Place(zone, p.Submap, p.PosM), position);
                if (d >= best) continue;
                best = d;
                level = p.MonsterLevel;
            }
            return level;
        }
    }
}
