using System;
using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Quests;
using DrownedStar.Core.World;

namespace DrownedStar.Core.Session
{
    /// <summary>Where to go next for a goal: the goal itself, or the exit or stairs on the way to it.</summary>
    public sealed class GuidePoint
    {
        /// <summary>The objective, or null when the goal is a person who has the next quest.</summary>
        public string ObjectiveId { get; internal set; }
        /// <summary>What to do.</summary>
        public string Text { get; internal set; }
        /// <summary>Zone of the goal.</summary>
        public string GoalZone { get; internal set; }
        /// <summary>The point in the current zone to walk to.</summary>
        public Position3 Position { get; internal set; }
        /// <summary>Name of the exit or stairs at <see cref="Position"/>, or null when the goal itself is there.</summary>
        public string Via { get; internal set; }
        /// <summary>Name of the place of the goal ("Lamplight Hotel front desk"), or null.</summary>
        public string Place { get; internal set; }
        /// <summary>Why the way is still closed, or null.</summary>
        public string Blocked { get; internal set; }
    }

    /// <summary>
    /// Finds the place of every objective in the data (people, quest markers, havens, bosses, exits) and the way there from
    /// where the player stands. The arrow, the tracker and the map all use it.
    /// </summary>
    public sealed class ObjectiveGuide
    {
        private readonly GameSession _s;
        private readonly Dictionary<string, int[,]> _regions = new Dictionary<string, int[,]>(StringComparer.Ordinal);

        /// <summary>Creates the guide of a session.</summary>
        public ObjectiveGuide(GameSession session) { _s = session ?? throw new ArgumentNullException(nameof(session)); }

        private readonly struct Goal
        {
            public readonly ZoneDef Zone;
            public readonly Position3 At;
            public readonly string Place;
            public Goal(ZoneDef zone, Position3 at, string place = null) { Zone = zone; At = at; Place = place; }
        }

        // ------------------------------------------------------------------ what to do

        /// <summary>The next step of the main story from where the player stands, or null when nothing is left.</summary>
        public GuidePoint Main()
        {
            foreach (QuestDef q in _s.Db.Quests)
                if (q.Type == "main" && IsRunning(q)) return To(Next(q));
            // Between two quests: whoever has the next one.
            foreach (QuestDef q in _s.Db.Quests)
            {
                if (q.Type != "main" || q.Giver == null || !_s.Quests.CanStart(q.Id)) continue;
                Goal? g = OfNpc(q.Giver);
                if (g != null) return Way(g.Value, null, "Speak to " + _s.Db.Npcs.Get(q.Giver).Name + ".");
            }
            if (_s.EndingDue) return Way(new Goal(_s.Db.Zones.Get(GameSession.EndingZone), _s.EndingPlace), null, "Get out before the sea does: back up the cistern stair.");
            return null;
        }

        /// <summary>The next step of every side quest that is running.</summary>
        public List<GuidePoint> Side()
        {
            var all = new List<GuidePoint>();
            foreach (QuestDef q in _s.Db.Quests)
            {
                if (q.Type == "main" || !IsRunning(q)) continue;
                GuidePoint p = To(Next(q));
                if (p != null) all.Add(p);
            }
            return all;
        }

        private bool IsRunning(QuestDef q)
        {
            QuestState now = _s.Quests.GetState(q.Id);
            return now == QuestState.Active || now == QuestState.Ready;
        }

        private QuestObjective Next(QuestDef q)
        {
            foreach (QuestObjective o in q.Objectives) if (!o.Optional && _s.Quests.IsObjectiveAvailable(o.Id)) return o;
            return null;
        }

        /// <summary>The way to an objective, whether its quest is running or not. Null when it has no place.</summary>
        public GuidePoint To(string objectiveId)
        {
            foreach (QuestDef q in _s.Db.Quests)
                foreach (QuestObjective o in q.Objectives) if (o.Id == objectiveId) return To(o);
            throw new KeyNotFoundException("Unknown objective '" + objectiveId + "' (quests.json).");
        }

        private GuidePoint To(QuestObjective o)
        {
            Goal? g = o == null ? null : PlaceOf(o);
            return g == null ? null : Way(g.Value, o.Id, o.Text);
        }

        // ------------------------------------------------------------------ where it is

        private Goal? PlaceOf(QuestObjective o)
        {
            Goal? g = Direct(o);
            if (g != null) return g;
            // What someone carries or gives has no place of its own: it is where the step before it was.
            QuestObjective before = null;
            foreach (QuestDef q in _s.Db.Quests)
            {
                int i = q.Objectives.IndexOf(o);
                if (i > 0) before = q.Objectives[i - 1];
            }
            return before == null ? null : PlaceOf(before);
        }

        private Goal? Direct(QuestObjective o)
        {
            switch (ObjectiveBindings.ParseKind(o.Type))
            {
                case ObjectiveKind.Kill: return OfEnemy(o.Target) ?? OfMarker(o.Id);
                case ObjectiveKind.Talk:
                case ObjectiveKind.TurnIn: return OfMarker(o.Id) ?? OfNpc(o.Target); // the marker says where in the story, when a person stands in two places
                case ObjectiveKind.LightHaven:
                    foreach (ZoneDef z in _s.Db.Zones)
                        foreach (ZoneHaven h in z.Havens) if (h.Id == o.Target) return new Goal(z, ZoneMap.Place(z, h.Submap, h.PosM));
                    return null;
                case ObjectiveKind.ReadLore:
                    foreach (ZoneDef z in _s.Db.Zones)
                        foreach (ZoneLore l in z.Lore) if (l.LoreId == o.Target) return new Goal(z, ZoneMap.Place(z, l.Submap, l.PosM));
                    return OfMarker(o.Id);
                case ObjectiveKind.Reach: return OfLocation(o.Target);
                default: return OfMarker(o.Id);
            }
        }

        private Goal? OfNpc(string npc)
        {
            foreach (ZoneDef z in _s.Db.Zones)
                foreach (ZoneHubNpc n in z.HubNpcs) if (n.Npc == npc) return new Goal(z, ZoneMap.Place(z, n.Submap, n.PosM), n.Place);
            return null;
        }

        // The last marker of an objective holds what it asks for; the ones before it are on the way.
        private Goal? OfMarker(string objective)
        {
            Goal? last = null;
            foreach (ZoneDef z in _s.Db.Zones)
                foreach (ZoneQuestMarker m in z.QuestMarkers) if (m.Objectives.Contains(objective)) last = new Goal(z, ZoneMap.Place(z, m.Submap, m.PosM));
            return last;
        }

        private Goal? OfLocation(string id)
        {
            foreach (ZoneDef z in _s.Db.Zones)
            {
                if (z.Id == id) return new Goal(z, ZoneMap.Place(z, z.Entrances[0].Submap, z.Entrances[0].PosM));
                foreach (ZoneQuestMarker m in z.QuestMarkers) if (m.Id == id) return new Goal(z, ZoneMap.Place(z, m.Submap, m.PosM));
                foreach (ZoneSubmap map in z.Submaps)
                    if (map.Id == id) foreach (ZoneStair s in z.Stairs) if (s.Submap == id) return new Goal(z, ZoneMap.Place(z, s.Submap, s.PosM));
            }
            return null;
        }

        // The closest living one here; a boss also from far away.
        private Goal? OfEnemy(string enemy)
        {
            Goal? best = null;
            double distance = double.MaxValue;
            foreach (AiAgent a in _s.Director.Agents)
            {
                if (a.Profile.Enemy.Id != enemy || !a.Monster.IsAlive || a.IsPhantom) continue;
                double d = ZoneMap.Distance(a.Position, _s.Player.Position);
                if (d >= distance) continue;
                distance = d;
                best = new Goal(_s.Db.Zones.Get(_s.World.CurrentZone), a.Position);
            }
            if (best != null) return best;
            foreach (ZoneDef z in _s.Db.Zones)
                foreach (ZoneBoss b in z.Bosses) if (b.Enemy == enemy) return new Goal(z, ZoneMap.Place(z, b.Submap, b.PosM));
            return null;
        }

        // ------------------------------------------------------------------ the way there

        private GuidePoint Way(Goal goal, string objective, string text)
        {
            var p = new GuidePoint { ObjectiveId = objective, Text = text, GoalZone = goal.Zone.Id, Position = goal.At, Place = goal.Place };
            ZoneDef here = _s.Db.Zones.Get(_s.World.CurrentZone);
            if (goal.Zone != here)
            {
                List<string> road = Road(here.Id, goal.Zone.Id, true) ?? Road(here.Id, goal.Zone.Id, false);
                if (road == null) return ByWaystone(here, goal.Zone, p);
                for (int i = 0; i + 1 < road.Count && p.Blocked == null; i++) p.Blocked = _s.World.WhyClosed(road[i], road[i + 1]);
                (p.Position, p.Via) = Gate(here, road[1]);
            }
            Stairs(here, p);
            return p;
        }

        // No road leads there: the waystones do.
        private GuidePoint ByWaystone(ZoneDef here, ZoneDef there, GuidePoint p)
        {
            if (here.Waypoints.Count == 0 || there.Waypoints.Count == 0) return null;
            double best = double.MaxValue;
            foreach (ZoneWaypoint w in here.Waypoints)
            {
                Position3 at = ZoneMap.Place(here, w.Submap, w.PosM);
                double d = ZoneMap.Distance(at, _s.Player.Position);
                if (d >= best) continue;
                best = d;
                p.Position = at;
            }
            p.Via = "Waystone to " + there.Name;
            Stairs(here, p);
            return p;
        }

        // Zones on the shortest way, both ends included.
        private List<string> Road(string from, string to, bool onlyOpen)
        {
            var cameFrom = new Dictionary<string, string>(StringComparer.Ordinal) { [from] = null };
            var open = new Queue<string>();
            open.Enqueue(from);
            while (open.Count > 0)
            {
                string at = open.Dequeue();
                if (at == to)
                {
                    var road = new List<string>();
                    for (string z = to; z != null; z = cameFrom[z]) road.Insert(0, z);
                    return road;
                }
                ZoneDef zone = _s.Db.Zones.Get(at);
                var next = new List<string>();
                foreach (ZoneExit e in zone.Exits) next.Add(e.To);
                foreach (ZoneEntrance e in zone.Entrances) if (e.From != null && e.OneWay != true) next.Add(e.From);
                foreach (string z in next)
                {
                    if (cameFrom.ContainsKey(z) || (onlyOpen && !_s.World.IsExitOpen(at, z))) continue;
                    cameFrom[z] = at;
                    open.Enqueue(z);
                }
            }
            return null;
        }

        private (Position3 at, string name) Gate(ZoneDef here, string to)
        {
            foreach (ZoneExit e in here.Exits) if (e.To == to) return (ZoneMap.Place(here, e.Submap, e.PosM), e.Label);
            foreach (ZoneEntrance e in here.Entrances) if (e.From == to) return (ZoneMap.Place(here, e.Submap, e.PosM), "Back to " + _s.Db.Zones.Get(to).Name);
            throw new InvalidOperationException("zones.json " + here.Id + ": no way to " + to);
        }

        // When the point cannot be walked to from here, the stairs on this side come first.
        private void Stairs(ZoneDef here, GuidePoint p)
        {
            if (here.Stairs.Count == 0) return;
            int mine = RegionAt(here, _s.Player.Position), there = RegionAt(here, p.Position);
            if (mine == there || mine == 0 || there == 0) return;
            foreach (ZoneStair s in here.Stairs)
            {
                Position3 at = ZoneMap.Place(here, s.Submap, s.PosM);
                if (RegionAt(here, at) != mine || RegionAt(here, _s.OtherEnd(s)) != there) continue;
                p.Position = at;
                p.Via = s.Dir == "up" ? "Up the stairs" : "Down the stairs";
                if (!_s.IsStairOpen(s)) p.Blocked = s.LockedText ?? "The door is locked.";
                return;
            }
        }

        // Number of the connected piece of ground at (or right beside) a point; 0 for none. Pieces of different submaps differ.
        private int RegionAt(ZoneDef zone, Position3 at)
        {
            int index = Math.Max(0, Math.Min(zone.Submaps.Count - 1, (int)(at.Z / ZoneMap.SubmapSpacing)));
            var map = new ZoneMap(_s.Db, zone, index);
            if (!_regions.TryGetValue(map.Id, out int[,] region)) _regions[map.Id] = region = Pieces(map, index * 1000);
            (int column, int row) = map.CellAt(at);
            for (int ring = 0; ring <= 1; ring++)
                for (int r = row - ring; r <= row + ring; r++)
                    for (int c = column - ring; c <= column + ring; c++)
                        if (c >= 0 && r >= 0 && c < map.Width && r < map.Height && region[c, r] != 0) return region[c, r];
            return 0;
        }

        private static int[,] Pieces(ZoneMap map, int number)
        {
            var region = new int[map.Width, map.Height];
            var open = new Stack<(int c, int r)>();
            for (int r0 = 0; r0 < map.Height; r0++)
                for (int c0 = 0; c0 < map.Width; c0++)
                {
                    if (region[c0, r0] != 0 || !map.IsWalkable(c0, r0)) continue;
                    region[c0, r0] = ++number;
                    open.Push((c0, r0));
                    while (open.Count > 0)
                    {
                        (int c, int r) = open.Pop();
                        foreach ((int x, int y) in new[] { (c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1) })
                        {
                            if (!map.IsWalkable(x, y) || region[x, y] != 0) continue;
                            region[x, y] = number;
                            open.Push((x, y));
                        }
                    }
                }
            return region;
        }
    }
}
