using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Events;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Save;

namespace DrownedStar.Core.World
{
    /// <summary>
    /// World progress: current zone and travel (zones.json exits and their unlock conditions), waypoints, safe havens,
    /// submap/marker locations reached, lore read (forbidden-reading sanity cost once per pickup, DN24), Unseen points
    /// cleared, defeated elites/bosses and unlocked features. Publishes the world events the <see cref="QuestSystem"/>
    /// listens to, and applies quest reward unlocks (waypoints, <c>stash</c>). Dispose to unsubscribe.
    /// </summary>
    public sealed class WorldState : ISaveable, IDisposable
    {
        private readonly GameDatabase _db;
        private readonly IEventBus _bus;
        private readonly IQuestSystem _quests;
        private readonly Dictionary<string, ZoneDef> _zoneOfWaypoint = new Dictionary<string, ZoneDef>(StringComparer.Ordinal);
        private readonly Dictionary<string, ZoneDef> _zoneOfHaven = new Dictionary<string, ZoneDef>(StringComparer.Ordinal);
        private readonly Dictionary<string, ZoneDef> _zoneOfLocation = new Dictionary<string, ZoneDef>(StringComparer.Ordinal);
        private readonly Dictionary<string, ZoneDef> _zoneOfUnseenPoint = new Dictionary<string, ZoneDef>(StringComparer.Ordinal);
        private readonly Dictionary<ZoneExit, Func<bool>> _exitRules = new Dictionary<ZoneExit, Func<bool>>();
        private readonly OrderedSet _visited = new OrderedSet();
        private readonly OrderedSet _waypoints = new OrderedSet();
        private readonly OrderedSet _havens = new OrderedSet();
        private readonly OrderedSet _locations = new OrderedSet();
        private readonly OrderedSet _lore = new OrderedSet();
        private readonly OrderedSet _unseen = new OrderedSet();
        private readonly OrderedSet _defeated = new OrderedSet();
        private readonly OrderedSet _features = new OrderedSet();
        private readonly OrderedSet _opened = new OrderedSet();
        private readonly List<IDisposable> _subs = new List<IDisposable>();

        private sealed class OrderedSet
        {
            private readonly HashSet<string> _set = new HashSet<string>(StringComparer.Ordinal);
            public readonly List<string> List = new List<string>();
            public bool Add(string s) { if (!_set.Add(s)) return false; List.Add(s); return true; }
            public bool Contains(string s) => s != null && _set.Contains(s);
            public void Clear() { _set.Clear(); List.Clear(); }
            public void Load(IEnumerable<string> items) { Clear(); if (items != null) foreach (string s in items) Add(s); }
        }

        /// <summary>Creates the world before a new game or a load.</summary>
        /// <param name="db">Loaded data.</param>
        /// <param name="quests">Quest system (exit unlock conditions read quest states and flags).</param>
        /// <param name="bus">Event bus, or null.</param>
        /// <param name="sanityLoss">Pays forbidden-reading costs (amount, reason), e.g. <c>(a, r) =&gt; sanitySystem.Lose(a, r)</c>; or null (costs are only reported in <see cref="OnLoreRead"/>).</param>
        /// <exception cref="InvalidOperationException">An exit unlock condition cannot be parsed.</exception>
        public WorldState(GameDatabase db, IQuestSystem quests, IEventBus bus = null, Action<double, string> sanityLoss = null)
        {
            _db = db ?? throw new ArgumentNullException(nameof(db));
            _quests = quests ?? throw new ArgumentNullException(nameof(quests));
            _bus = bus;
            SanityLoss = sanityLoss;
            foreach (ZoneDef z in db.Zones)
            {
                foreach (var w in z.Waypoints) _zoneOfWaypoint[w.Id] = z;
                foreach (var h in z.Havens) _zoneOfHaven[h.Id] = z;
                foreach (var s in z.Submaps) _zoneOfLocation[s.Id] = z;
                foreach (var m in z.QuestMarkers) _zoneOfLocation[m.Id] = z;
                foreach (var u in z.UnseenPoints) _zoneOfUnseenPoint[u.Id] = z;
                foreach (ZoneExit e in z.Exits) _exitRules[e] = ParseUnlock(z.Id, e);
            }
            if (bus != null)
            {
                _subs.Add(bus.Subscribe<OnQuestRewarded>(e => ApplyUnlocks(e.Grant.Unlocks)));
                _subs.Add(bus.Subscribe<OnEntityKilled>(e =>
                {
                    if (e.IsHallucination || e.EnemyId == null || !_db.Enemies.TryGet(e.EnemyId, out EnemyDef d)) return;
                    if (d.Tier != "regular" && d.Tier != "unseen") _defeated.Add(d.Id);
                }));
            }
        }

        /// <summary>Pays forbidden-reading sanity costs (amount, reason <c>forbidden_reading</c>), or null.</summary>
        public Action<double, string> SanityLoss { get; set; }

        /// <summary>Zone the player is in, or null before the game starts.</summary>
        public string CurrentZone { get; private set; }

        /// <summary>Respawn point.</summary>
        public CheckpointSave Checkpoint { get; private set; }

        /// <summary>True when the current zone is the hub (D61: free respec in town).</summary>
        public bool IsInTown => CurrentZone != null && _db.Zones.Get(CurrentZone).Type == "hub";

        /// <summary>Zones entered at least once, in order.</summary>
        public IReadOnlyList<string> ZonesVisited => _visited.List;
        /// <summary>Discovered/unlocked waypoints.</summary>
        public IReadOnlyList<string> Waypoints => _waypoints.List;
        /// <summary>Havens relit.</summary>
        public IReadOnlyList<string> HavensLit => _havens.List;
        /// <summary>Submaps and quest markers reached.</summary>
        public IReadOnlyList<string> LocationsReached => _locations.List;
        /// <summary>Lore pickups read.</summary>
        public IReadOnlyList<string> LoreRead => _lore.List;
        /// <summary>Unseen points cleared.</summary>
        public IReadOnlyList<string> UnseenPointsCleared => _unseen.List;
        /// <summary>Elites, mini-bosses, named enemies and bosses defeated (enemy ids).</summary>
        public IReadOnlyList<string> Defeated => _defeated.List;
        /// <summary>Unlocked features (<c>stash</c>).</summary>
        public IReadOnlyList<string> UnlockedFeatures => _features.List;

        /// <summary>True when the waypoint is discovered.</summary>
        public bool HasWaypoint(string waypointId) => _waypoints.Contains(waypointId);
        /// <summary>True when the haven is lit.</summary>
        public bool IsHavenLit(string havenId) => _havens.Contains(havenId);
        /// <summary>True when the lore pickup was read.</summary>
        public bool HasRead(string loreId) => _lore.Contains(loreId);
        /// <summary>True when the feature is unlocked.</summary>
        public bool IsUnlocked(string featureId) => _features.Contains(featureId);
        /// <summary>True when the Unseen point was cleared.</summary>
        public bool IsUnseenPointCleared(string pointId) => _unseen.Contains(pointId);
        /// <summary>True when the enemy (elite/boss) was defeated.</summary>
        public bool IsDefeated(string enemyId) => _defeated.Contains(enemyId);

        // ------------------------------------------------------------------ travel

        /// <summary>The new-game zone (the zone with an entrance from nowhere).</summary>
        public string StartZone
        {
            get
            {
                foreach (ZoneDef z in _db.Zones)
                    foreach (var e in z.Entrances) if (e.From == null) return z.Id;
                throw new InvalidOperationException("zones.json has no entrance with from = null (new-game start).");
            }
        }

        /// <summary>Puts the player in the start zone (new game).</summary>
        /// <exception cref="InvalidOperationException">The game already started.</exception>
        public void StartNewGame()
        {
            if (CurrentZone != null) throw new InvalidOperationException("The game already started (zone '" + CurrentZone + "').");
            foreach (ZoneDef z in _db.Zones)
                if (z.Type == "hub") foreach (var h in z.Havens) _havens.Add(h.Id); // the hub's lamp is always lit
            Enter(StartZone);
        }

        /// <summary>Puts the player into any zone without a road (a zone scene started on its own in the editor, tests).</summary>
        public void PlaceIn(string zoneId) => Enter(_db.Zones.Get(zoneId).Id);

        /// <summary>True when a way from <paramref name="fromZone"/> to <paramref name="toZone"/> exists and its unlock condition holds. Ways back have none.</summary>
        public bool IsExitOpen(string fromZone, string toZone)
        {
            foreach (ZoneExit e in _db.Zones.Get(fromZone).Exits)
                if (e.To == toZone && _exitRules[e]()) return true;
            foreach (ZoneEntrance e in _db.Zones.Get(fromZone).Entrances)
                if (e.From != null && e.From == toZone && e.OneWay != true) return true; // the way one came is always open
            return false;
        }

        /// <summary>Why the way from one zone to the next is closed, in words for the player; null when it is open.</summary>
        public string WhyClosed(string fromZone, string toZone)
        {
            if (IsExitOpen(fromZone, toZone)) return null;
            foreach (ZoneExit e in _db.Zones.Get(fromZone).Exits)
            {
                if (e.To != toZone) continue;
                if (e.Unlock.Flag != null) return "Closed until you finish \"" + _db.Quests.Get(_db.QuestFlags.Get(e.Unlock.Flag).Quest).Name + "\".";
                return "Closed until you " + (e.Unlock.State == "complete" ? "finish" : "begin") + " \"" + _db.Quests.Get(e.Unlock.Quest).Name + "\".";
            }
            return "There is no way.";
        }

        /// <summary>What the player has seen of the maps.</summary>
        public ExploredMap Explored { get; } = new ExploredMap();

        /// <summary>Zones reachable through open exits of the current zone.</summary>
        public List<string> OpenExits()
        {
            var list = new List<string>();
            if (CurrentZone == null) return list;
            foreach (ZoneExit e in _db.Zones.Get(CurrentZone).Exits)
                if (_exitRules[e]() && !list.Contains(e.To)) list.Add(e.To);
            return list;
        }

        /// <summary>Walks through an open exit of the current zone into <paramref name="zoneId"/>.</summary>
        public bool TryEnterZone(string zoneId)
        {
            _db.Zones.Get(zoneId);
            if (CurrentZone == null || !IsExitOpen(CurrentZone, zoneId)) return false;
            Enter(zoneId);
            return true;
        }

        /// <summary>Travels to a discovered waypoint (enters its zone and sets the checkpoint there).</summary>
        public bool TryTravelToWaypoint(string waypointId)
        {
            ZoneDef z = WaypointZone(waypointId);
            if (!_waypoints.Contains(waypointId) || CurrentZone == null) return false;
            if (z.Id != CurrentZone) Enter(z.Id);
            Checkpoint = new CheckpointSave { ZoneId = z.Id, Kind = "waypoint", Id = waypointId };
            return true;
        }

        /// <summary>Zone a waypoint is in.</summary>
        /// <exception cref="KeyNotFoundException">Unknown waypoint id.</exception>
        public ZoneDef WaypointZone(string waypointId)
        {
            if (waypointId != null && _zoneOfWaypoint.TryGetValue(waypointId, out ZoneDef z)) return z;
            throw new KeyNotFoundException("Unknown waypoint '" + waypointId + "' (zones.json waypoints).");
        }

        private void Enter(string zoneId)
        {
            string from = CurrentZone;
            CurrentZone = zoneId;
            bool first = _visited.Add(zoneId);
            Checkpoint = new CheckpointSave { ZoneId = zoneId, Kind = "zone_entry", Id = from };
            _bus?.Publish(new OnZoneEntered(zoneId, from, first));
        }

        // ------------------------------------------------------------------ interactions

        /// <summary>Discovers (activates) a waypoint. Returns false if it was already known.</summary>
        public bool DiscoverWaypoint(string waypointId)
        {
            ZoneDef z = WaypointZone(waypointId);
            if (!_waypoints.Add(waypointId)) return false;
            if (z.Id == CurrentZone) Checkpoint = new CheckpointSave { ZoneId = z.Id, Kind = "waypoint", Id = waypointId };
            _bus?.Publish(new OnWaypointDiscovered(waypointId));
            return true;
        }

        /// <summary>Relights a haven (checkpoint). Returns false if it was already lit.</summary>
        /// <exception cref="KeyNotFoundException">Unknown haven id.</exception>
        public bool LightHaven(string havenId)
        {
            if (havenId == null || !_zoneOfHaven.TryGetValue(havenId, out ZoneDef z)) throw new KeyNotFoundException("Unknown haven '" + havenId + "' (zones.json havens).");
            if (z.Id == CurrentZone) Checkpoint = new CheckpointSave { ZoneId = z.Id, Kind = "haven", Id = havenId };
            if (!_havens.Add(havenId)) return false;
            _bus?.Publish(new OnHavenLit(havenId));
            return true;
        }

        /// <summary>The player reached a submap or quest marker (trigger volume). Returns false on repeats.</summary>
        /// <exception cref="KeyNotFoundException">Not a submap or quest-marker id.</exception>
        public bool ReachLocation(string locationId)
        {
            if (locationId == null || !_zoneOfLocation.ContainsKey(locationId))
                throw new KeyNotFoundException("Unknown location '" + locationId + "' (zones.json submaps or quest_markers).");
            if (!_locations.Add(locationId)) return false;
            _bus?.Publish(new OnLocationReached(locationId));
            return true;
        }

        /// <summary>
        /// Reads a lore pickup. The first read of a forbidden text costs its <c>sanity_cost</c> (paid through <see cref="SanityLoss"/>
        /// when set); re-reads are free. Returns the sanity cost charged (before resistance).
        /// </summary>
        public double ReadLore(string loreId)
        {
            LorePickupDef l = _db.LorePickups.Get(loreId);
            bool first = _lore.Add(loreId);
            double cost = first ? l.SanityCost : 0;
            if (cost > 0) SanityLoss?.Invoke(cost, "forbidden_reading");
            _bus?.Publish(new OnLoreRead(loreId, cost, first));
            return cost;
        }

        /// <summary>Marks an Unseen spawn point cleared. Returns false on repeats.</summary>
        /// <exception cref="KeyNotFoundException">Unknown point id.</exception>
        public bool ClearUnseenPoint(string pointId)
        {
            if (pointId == null || !_zoneOfUnseenPoint.ContainsKey(pointId)) throw new KeyNotFoundException("Unknown Unseen point '" + pointId + "' (zones.json unseen_points).");
            if (!_unseen.Add(pointId)) return false;
            _bus?.Publish(new OnUnseenPointCleared(pointId));
            return true;
        }

        /// <summary>Unseen points of a zone that are not cleared yet (the AI decides when they activate).</summary>
        public List<string> OpenUnseenPoints(string zoneId)
        {
            var list = new List<string>();
            foreach (var u in _db.Zones.Get(zoneId).UnseenPoints) if (!_unseen.Contains(u.Id)) list.Add(u.Id);
            return list;
        }

        /// <summary>Marks a chest or secret opened. Returns false on repeats.</summary>
        public bool MarkOpened(string containerId) => _opened.Add(containerId);

        /// <summary>True when a chest or secret was opened.</summary>
        public bool IsOpened(string containerId) => _opened.Contains(containerId);

        /// <summary>Applies reward unlocks: waypoint ids are discovered, anything else is a feature (<c>stash</c>).</summary>
        public void ApplyUnlocks(IEnumerable<string> unlocks)
        {
            if (unlocks == null) return;
            foreach (string u in unlocks)
            {
                if (_zoneOfWaypoint.ContainsKey(u)) DiscoverWaypoint(u);
                else if (_features.Add(u)) _bus?.Publish(new OnFeatureUnlocked(u));
            }
        }

        // ------------------------------------------------------------------ unlock conditions

        /// <summary>
        /// Reads a zones.json exit <c>unlock</c>: null = always open; <c>{flag}</c> = that world flag is set;
        /// <c>{quest, state}</c> = the quest has reached that state (a later state also counts, so a finished side zone
        /// stays open for farming).
        /// </summary>
        private Func<bool> ParseUnlock(string zoneId, ZoneExit e)
        {
            ZoneExitUnlock u = e.Unlock;
            if (u == null) return () => true;
            if (u.Flag != null && u.Quest == null && u.State == null)
            {
                string flag = u.Flag;
                _db.QuestFlags.Get(flag);
                return () => _quests.HasFlag(flag);
            }
            if (u.Flag == null && u.Quest != null && u.State != null)
            {
                string quest = _db.Quests.Get(u.Quest).Id;
                QuestState want = QuestStates.Parse(u.State);
                return () => _quests.GetState(quest) >= want;
            }
            throw new InvalidOperationException("zones.json " + zoneId + " exit to " + e.To + ": unlock needs exactly {flag} or {quest, state}.");
        }

        // ------------------------------------------------------------------ save

        /// <inheritdoc/>
        public void WriteTo(SaveGame save)
        {
            if (save == null) throw new ArgumentNullException(nameof(save));
            WorldSave w = save.World;
            w.CurrentZone = CurrentZone;
            w.Checkpoint = Checkpoint == null ? null : new CheckpointSave { ZoneId = Checkpoint.ZoneId, Kind = Checkpoint.Kind, Id = Checkpoint.Id };
            w.ZonesVisited = new List<string>(_visited.List);
            w.WaypointsUnlocked = new List<string>(_waypoints.List);
            w.HavensLit = new List<string>(_havens.List);
            w.LocationsReached = new List<string>(_locations.List);
            w.LoreRead = new List<string>(_lore.List);
            w.UnseenPointsCleared = new List<string>(_unseen.List);
            w.DefeatedEncounters = new List<string>(_defeated.List);
            w.UnlockedFeatures = new List<string>(_features.List);
            w.OpenedContainers = new List<string>(_opened.List);
            w.Explored = Explored.Write();
        }

        /// <inheritdoc/>
        /// <exception cref="InvalidOperationException">The save names an unknown zone, waypoint, haven, location, lore or Unseen point.</exception>
        public void ReadFrom(SaveGame save)
        {
            if (save == null) throw new ArgumentNullException(nameof(save));
            WorldSave w = save.World;
            if (w.CurrentZone != null && !_db.Zones.Contains(w.CurrentZone)) throw new InvalidOperationException("Save has unknown zone '" + w.CurrentZone + "'.");
            Check(w.ZonesVisited, id => _db.Zones.Contains(id), "zone");
            Check(w.WaypointsUnlocked, id => _zoneOfWaypoint.ContainsKey(id), "waypoint");
            Check(w.HavensLit, id => _zoneOfHaven.ContainsKey(id), "haven");
            Check(w.LocationsReached, id => _zoneOfLocation.ContainsKey(id), "location");
            Check(w.LoreRead, id => _db.LorePickups.Contains(id), "lore pickup");
            Check(w.UnseenPointsCleared, id => _zoneOfUnseenPoint.ContainsKey(id), "Unseen point");
            CurrentZone = w.CurrentZone;
            Checkpoint = w.Checkpoint == null ? null : new CheckpointSave { ZoneId = w.Checkpoint.ZoneId, Kind = w.Checkpoint.Kind, Id = w.Checkpoint.Id };
            _visited.Load(w.ZonesVisited);
            _waypoints.Load(w.WaypointsUnlocked);
            _havens.Load(w.HavensLit);
            _locations.Load(w.LocationsReached);
            _lore.Load(w.LoreRead);
            _unseen.Load(w.UnseenPointsCleared);
            _defeated.Load(w.DefeatedEncounters);
            _features.Load(w.UnlockedFeatures);
            _opened.Load(w.OpenedContainers);
            Explored.Read(w.Explored);
        }

        private static void Check(List<string> ids, Func<string, bool> exists, string what)
        {
            if (ids == null) return;
            foreach (string id in ids)
                if (!exists(id)) throw new InvalidOperationException("Save has unknown " + what + " '" + id + "'.");
        }

        /// <summary>Unsubscribes from the bus.</summary>
        public void Dispose()
        {
            foreach (IDisposable s in _subs) s.Dispose();
            _subs.Clear();
        }
    }
}
