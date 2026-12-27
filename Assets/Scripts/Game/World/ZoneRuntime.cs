using System.Collections.Generic;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Sanity;
using DrownedStar.Core.Session;
using DrownedStar.Core.World;
using DrownedStar.Game.Animation;
using DrownedStar.Game.Util;
using UnityEngine;
using UnityEngine.AI;

namespace DrownedStar.Game.World
{
    /// <summary>What happened to a thing of the level that the player can break.</summary>
    public enum Breakage
    {
        /// <summary>A crate or barrel broke.</summary>
        Crate,
        /// <summary>A rat crack was hit and still stands.</summary>
        CrackHit,
        /// <summary>A rat crack fell in.</summary>
        CrackClosed,
    }

    /// <summary>
    /// Fills a zone scene from zones.json: packs, bosses, chests, lore, people, waypoints, havens and exits. Reports to Core
    /// where the player is. Holds positions and models only; what happens is decided in Core.
    /// </summary>
    public sealed class ZoneRuntime
    {
        private const float CrackReach = 8;
        private const float ReachRadius = 7, HavenRadius = 9;
        private readonly GameSession _session;
        private readonly ViewCatalog _views;
        private readonly Transform _root;
        private readonly UnseenSpawner _unseen;
        private readonly SubmapLight _light;
        private readonly List<Interactable> _brazierUse = new List<Interactable>();
        private int _submap = -1;
        private readonly List<ArenaPoint> _arena = new List<ArenaPoint>();
        private readonly List<(string id, Vector3 at)> _places = new List<(string, Vector3)>();
        private readonly List<(string id, Vector3 at, Light lamp)> _havens = new List<(string, Vector3, Light)>();

        /// <summary>Path of a zone's scene asset.</summary>
        public static string ScenePath(string zoneId) => "Assets/Scenes/Zones/" + zoneId + ".unity";

        /// <summary>Index of the submap the player is in.</summary>
        public int Submap => Mathf.Max(0, _submap);
        /// <summary>The zone.</summary>
        public ZoneDef Zone { get; }
        /// <summary>Kerosene drums of the arena.</summary>
        public List<ArenaPoint> Drums { get; } = new List<ArenaPoint>();
        /// <summary>Salt barrels of the arena.</summary>
        public List<ArenaPoint> SaltBarrels { get; } = new List<ArenaPoint>();
        /// <summary>Braziers of the arena.</summary>
        public List<ArenaPoint> Braziers { get; } = new List<ArenaPoint>();
        /// <summary>Where a boss's kneeling helpers are.</summary>
        public IEnumerable<Vector3> Niches { get { foreach (ArenaPoint p in _arena) if (p.Kind == "add:niche") yield return p.transform.position; } }
        /// <summary>Lamps that a boss can put out.</summary>
        public List<ArenaPoint> ArenaLamps { get; } = new List<ArenaPoint>();
        /// <summary>Parts of the arena of one kind.</summary>
        public IEnumerable<ArenaPoint> Parts(string kind) { foreach (ArenaPoint p in _arena) if (p.Kind == kind) yield return p; }
        /// <summary>Exits and stairs.</summary>
        public List<Interactable> Ways { get; } = new List<Interactable>();
        /// <summary>People and things to use.</summary>
        public List<Interactable> Interactables { get; } = new List<Interactable>();

        /// <summary>Places everything of the session's current zone.</summary>
        public ZoneRuntime(GameSession session, ViewCatalog views, Transform parent)
        {
            _session = session;
            _views = views;
            Zone = session.Db.Zones.Get(session.World.CurrentZone);
            _root = new GameObject("Zone " + Zone.Id).transform;
            _root.SetParent(parent);
            if (Zone.UnseenPoints.Count > 0) _unseen = new UnseenSpawner(session.Director, Zone.Id);
            foreach (ArenaPoint p in Object.FindObjectsByType<ArenaPoint>(FindObjectsSortMode.InstanceID)) 
            {
                _arena.Add(p);
                if (p.Kind == "drum") Drums.Add(p);
                else if (p.Kind == "salt") SaltBarrels.Add(p);
                else if (p.Kind == "brazier") Braziers.Add(p);
                else if (p.Kind == "lamp") ArenaLamps.Add(p);
            }
            // West to east is not the order things are found in; braziers count from the east.
            Braziers.Sort((a, b) => b.transform.position.x.CompareTo(a.transform.position.x));
            _light = Object.FindFirstObjectByType<SubmapLight>();
            session.Director.AgentSpawned += PrepareArena;
            session.Director.Ground = OnFoot;
            Things();
            Packs();
        }

        // A boss learns where the parts of its arena are, also when it comes back after the player died.
        private void PrepareArena(AiAgent a)
        {
            if (!(a.Behaviour is EncounterBehaviour boss)) return;
            foreach (ArenaPoint p in _arena) if (p.Kind == "centre") boss.SetArena(p.transform.position.ToCore());
            if (boss is OrchardFatherBehaviour jonas && Drums.Count > 0) _session.PlaceDrums(jonas, Places(Drums));
            var spots = new Dictionary<string, List<ArenaPoint>>();
            foreach (ArenaPoint p in _arena)
            {
                if (!p.Kind.StartsWith("add:")) continue;
                string who = p.Kind.Substring(4);
                if (!spots.ContainsKey(who)) spots[who] = new List<ArenaPoint>();
                spots[who].Add(p);
            }
            foreach (KeyValuePair<string, List<ArenaPoint>> s in spots) boss.Encounter.Waves.Spots[s.Key] = Places(s.Value);
            if (boss is GreatSkeletonBehaviour bones)
                foreach (ArenaPoint p in _arena) if (p.Kind == "gate_out") bones.WayOut = p.transform.position.ToCore();
            if (boss is TideBishopBehaviour bishop)
            {
                bishop.EngageRadius = 0; // he speaks first (GameSession.TalkBeforeFight)
                if (Braziers.Count == 2) bishop.SetBraziers(Braziers[0].transform.position.ToCore(), Braziers[1].transform.position.ToCore());
            }
            if (!(boss is LanternDeaconBehaviour deacon) || Braziers.Count == 0) return;
            deacon.SetBraziers(Places(Braziers));
            foreach (ArenaPoint p in SaltBarrels) p.gameObject.SetActive(true);
            _session.PlaceSaltBarrels(deacon, Places(SaltBarrels), i => SaltBarrels[i].gameObject.SetActive(false));
        }

        // Straight from the middle of a pack to a member's place, or as far as nothing stands in the way: nobody starts inside a tree.
        private static Position3 OnFoot(Position3 middle, Position3 to) =>
            NavMesh.SamplePosition(middle.ToUnity(), out NavMeshHit from, 3, NavMesh.AllAreas) && NavMesh.Raycast(from.position, to.ToUnity(), out NavMeshHit wall, NavMesh.AllAreas) ? wall.position.ToCore() : to;

        private static Position3[] Places(List<ArenaPoint> points) => points.ConvertAll(p => p.transform.position.ToCore()).ToArray();

        /// <summary>A free spot next to a point that something may stand on.</summary>
        public static Vector3 Beside(Vector3 at)
        {
            foreach (Vector3 side in new[] { Vector3.back, Vector3.left, Vector3.right, Vector3.forward })
                if (NavMesh.SamplePosition(at + side * 2.4f, out NavMeshHit hit, 1, NavMesh.AllAreas)) return hit.position;
            return at;
        }

        private Vector3 At(string submap, Vec2 pos) => ZoneMap.Place(Zone, submap, pos).ToUnity();

        // ------------------------------------------------------------------ people and things

        private void Things()
        {
            WorldState w = _session.World;
            foreach (var p in Zone.Waypoints) Solid("set_waypoint", Add(InteractKind.Waypoint, p.Id, At(p.Submap, p.PosM), 200, 3.4f));
            foreach (ZoneHaven h in Zone.Havens)
            {
                Interactable i = Add(InteractKind.Haven, h.Id, At(h.Submap, h.PosM), 0, 3);
                Solid("set_haven", i);
                _havens.Add((h.Id, i.transform.position, HavenLamp(i.transform)));
            }
            foreach (ZoneChest c in Zone.Chests) Container(c.Id, c.LootTable, At(c.Submap, c.PosM));
            foreach (ZoneSecret s in Zone.Secrets) Container(s.Id, s.LootTable, At(s.Submap, s.PosM));
            Visitors();
            _session.ClearCrates();
            foreach (ZoneOozePool p in Zone.OozePools) Ooze(At(p.Submap, p.PosM), (float)p.RadiusM);
            foreach (ZoneBreakable b in Zone.Breakables)
                for (int i = 0; i < b.Count; i++) Crate(b, i);
            foreach (ZoneLore l in Zone.Lore) if (l.LoreId != null) Paper(Add(InteractKind.Lore, l.LoreId, At(l.Submap, l.PosM), 25));
            foreach (ZoneExit e in Zone.Exits) Add(InteractKind.Exit, e.To, At(e.Submap, e.PosM), 0, 4).Label = e.Label;
            foreach (ZoneEntrance e in Zone.Entrances)
                if (e.From != null && e.OneWay != true) Add(InteractKind.Exit, e.From, At(e.Submap, e.PosM), 0, 4).Label = "Back to " + _session.Db.Zones.Get(e.From).Name;
            for (int i = 0; i < Zone.Stairs.Count; i++)
                Add(InteractKind.Stairs, i.ToString(), At(Zone.Stairs[i].Submap, Zone.Stairs[i].PosM), 0, 3.4f).Label = Zone.Stairs[i].Dir == "up" ? "Climb the stairs" : "Go down the stairs";
            foreach (Interactable i in Interactables) if (i.Kind == InteractKind.Exit || i.Kind == InteractKind.Stairs) { Ways.Add(i); Lantern(i); }
            for (int i = 0; i < Braziers.Count; i++) _brazierUse.Add(Add(InteractKind.Brazier, i.ToString(), Braziers[i].transform.position, 0, 2.8f));
            foreach (ZoneHubNpc n in Zone.HubNpcs) Add(InteractKind.Npc, n.Npc, At(n.Submap, n.PosM), 200);
            if (Zone.Stash != null) Solid("set_chest", Add(InteractKind.Stash, "", At(Zone.Stash.Submap, Zone.Stash.PosM), 180));

            // A quest marker is a place to reach; the last one of an objective also holds what it asks for.
            foreach (ZoneQuestMarker m in Zone.QuestMarkers)
            {
                Vector3 at = At(m.Submap, m.PosM);
                _places.Add((m.Id, at));
                QuestMeeting meeting = _session.MeetingAt(m.Id);
                if (meeting != null) Add(InteractKind.Meeting, meeting.Who, at, 200, 3.4f).Label = m.Id;
                foreach (string o in m.Objectives)
                {
                    if (LastMarkerOf(o) != m) continue;
                    ObjectiveBinding b = _session.Quests.BindingOf(o);
                    string target = b.Targets.Count > 0 ? b.Targets[0] : null;
                    if (o == WatchmanObjective) { Watchman(target, at); continue; }
                    if (b.Kind == ObjectiveKind.Flag && target == GameSession.AwakenedFlag && !_session.HasMagic)
                    {
                        _artifact = Add(InteractKind.Artifact, o, at, 200, 3);
                        Solid("set_artifact", _artifact);
                        continue;
                    }
                    if (_session.Quests.IsObjectiveComplete(o) || meeting != null) continue;
                    if (b.Kind == ObjectiveKind.Talk) Add(InteractKind.Npc, target, at, 200).Label = _views.NpcPrefab(target) == null ? "Listen to the phonograph" : null; // a voice without a body
                    else if (b.Kind == ObjectiveKind.PickUp) Lay(target, at + Vector3.right);
                    else if (b.Kind == ObjectiveKind.ReadLore) Paper(Add(InteractKind.Lore, target, at + Vector3.right, 40));
                }
            }
        }

        private const string VisitorMark = "visitor:";

        // People of the set: a body that stands there. Nobody can talk to them, and they are not in the list of things to use.
        private void Visitors()
        {
            foreach (ArenaPoint p in Object.FindObjectsByType<ArenaPoint>(FindObjectsSortMode.None))
            {
                if (!p.Kind.StartsWith(VisitorMark)) continue;
                var i = new GameObject(p.Kind).AddComponent<Interactable>();
                i.transform.SetParent(_root);
                i.transform.SetPositionAndRotation(p.transform.position, p.transform.rotation);
                i.Configure(InteractKind.Npc, p.Kind.Substring(VisitorMark.Length));
                i.Dress(_views);
                var body = i.gameObject.AddComponent<CapsuleCollider>();
                body.center = Vector3.up * 0.9f;
                body.height = 1.8f;
                body.radius = 0.32f;
                var hole = i.gameObject.AddComponent<NavMeshObstacle>();
                hole.shape = NavMeshObstacleShape.Capsule;
                hole.center = body.center;
                hole.height = body.height;
                hole.radius = body.radius;
                hole.carving = true;
            }
        }

        private const string WatchmanObjective = "obj_m00_watchman";
        private Interactable _artifact;

        /// <summary>The dying man of the opening, or null.</summary>
        public Interactable Dying { get; private set; }

        // He stays where he fell, also when there is nothing more to hear from him.
        private void Watchman(string npc, Vector3 at)
        {
            Dying = Add(InteractKind.Npc, npc, at, 200, 3.2f);
            Dying.Lie("death_back");
            Dying.Label = "Kneel by the man on the floor";
            Dying.Idle = _session.Quests.IsObjectiveComplete(WatchmanObjective);
        }

        // The model is a pool of one metre; it is only a skin on the floor.
        private void Ooze(Vector3 at, float radius)
        {
            _session.PlaceOoze(at.ToCore(), radius);
            GameObject prefab = _views.PropPrefab("set_ooze");
            if (prefab == null) return;
            GameObject go = Object.Instantiate(prefab, at + Vector3.up * 0.035f, Quaternion.Euler(0, at.x * 37 + at.z * 11, 0), _root);
            go.transform.localScale = new Vector3(radius * 1.12f, 1, radius * 1.12f);
            foreach (Collider c in go.GetComponentsInChildren<Collider>()) Object.Destroy(c);
        }

        /// <summary>Lays a quest item on the ground.</summary>
        public Interactable Lay(string questItem, Vector3 at)
        {
            Interactable i = Add(InteractKind.QuestItem, questItem, at, 40);
            Paper(i);
            return i;
        }

        private ZoneQuestMarker LastMarkerOf(string objective)
        {
            ZoneQuestMarker last = null;
            foreach (ZoneQuestMarker m in Zone.QuestMarkers) if (m.Objectives.Contains(objective)) last = m;
            return last;
        }

        private void Container(string id, string table, Vector3 at)
        {
            if (_session.World.IsOpened(id)) return;
            Interactable i = Add(InteractKind.Chest, id, at, 160);
            i.Label = table;
            Solid("set_chest", i);
        }

        // Crates of one group stand close together, each turned and sized a little differently, the same way every time.
        private void Crate(ZoneBreakable group, int index)
        {
            var random = new System.Random(unchecked(group.Cell.Col * 397 ^ group.Cell.Row * 31 ^ index));
            Vector3 at = At(group.Submap, group.PosM) + Quaternion.Euler(0, 120 * index + random.Next(50), 0) * Vector3.forward * 0.85f;
            var holder = new GameObject("Crate " + group.Id + " " + index).transform;
            holder.SetParent(_root);
            holder.SetPositionAndRotation(at, Quaternion.Euler(0, random.Next(360), 0));
            Solid(random.Next(3) == 0 ? "set_barrel" : "set_crate", holder);
            _session.PlaceCrate(at.ToCore(), group.LootTable, _session.AreaLevelAt(at.ToCore()), () =>
            {
                if (holder == null) return;
                Object.Destroy(holder.gameObject);
                Broke?.Invoke(Breakage.Crate, at);
            });
        }

        /// <summary>Something of the level was hit or broken.</summary>
        public event System.Action<Breakage, Vector3> Broke;

        /// <summary>Rat cracks that are still open.</summary>
        public List<(Transform at, AiPack pack)> Cracks { get; } = new List<(Transform, AiPack)>();

        // Rats come out of a hole in the nearest wall; the pack starts in front of it.
        private AiPack Spawn(PackPlan plan, Position3 at, List<Position3> roam = null)
        {
            bool rats = plan.Members.Exists(m => m.Enemy.Spawner != null);
            if (!rats) return _session.Director.SpawnPack(plan, at, roam);
            Vector3 middle = at.ToUnity(), into = Vector3.back;
            if (NavMesh.SamplePosition(middle, out NavMeshHit ground, 3, NavMesh.AllAreas) && NavMesh.FindClosestEdge(ground.position, out NavMeshHit edge, NavMesh.AllAreas) && edge.distance < CrackReach)
            {
                into = new Vector3(edge.normal.x, 0, edge.normal.z).normalized;
                if (into == Vector3.zero) into = Vector3.back;
                middle = edge.position;
            }
            AiPack pack = _session.Director.SpawnPack(plan, (middle + into * 0.8f).ToCore(), roam);
            Transform hole = new GameObject("Rat crack").transform;
            hole.SetParent(_root);
            hole.SetPositionAndRotation(middle, Quaternion.LookRotation(into));
            GameObject prefab = _views.PropPrefab("set_rat_crack");
            if (prefab != null) foreach (Collider c in Object.Instantiate(prefab, hole.position, hole.rotation, hole).GetComponentsInChildren<Collider>()) Object.Destroy(c);
            Cracks.Add((hole, pack));
            _session.PlaceRatCrack(pack, middle.ToCore(), closed =>
            {
                Broke?.Invoke(closed ? Breakage.CrackClosed : Breakage.CrackHit, middle);
                if (!closed) return;
                Cracks.RemoveAll(c => c.at == hole);
                Object.Destroy(hole.gameObject);
            });
            return pack;
        }

        private Interactable Add(InteractKind kind, string id, Vector3 at, float yaw, float range = 2.6f)
        {
            var i = new GameObject(kind + " " + id).AddComponent<Interactable>();
            i.transform.SetParent(_root);
            i.transform.SetPositionAndRotation(at, Quaternion.Euler(0, yaw, 0));
            i.Configure(kind, id, range);
            i.Dress(_views);
            Seat(i);
            Interactables.Add(i);
            return i;
        }

        // It stays when the one who sat on it has got up.
        private void Seat(Interactable of)
        {
            if (of.Kind != InteractKind.Npc && of.Kind != InteractKind.Meeting || !(ClipLibrary.SeatOf(of.Id) is (string prop, float height))) return;
            var place = new GameObject("Seat " + of.Id);
            place.transform.SetParent(_root);
            place.transform.SetPositionAndRotation(of.transform.position, of.transform.rotation);
            Solid(prop, place.transform);
            place.transform.localScale = new Vector3(1, height, 1);
        }

        // A model that stands in the way of bodies.
        private void Solid(string model, Component of)
        {
            GameObject prefab = _views.PropPrefab(model);
            if (prefab == null) return;
            GameObject go = Object.Instantiate(prefab, of.transform.position, of.transform.rotation, of.transform);
            foreach (Collider c in go.GetComponentsInChildren<Collider>())
            {
                if (!(c is BoxCollider box)) continue;
                var hole = c.gameObject.AddComponent<NavMeshObstacle>();
                hole.center = box.center;
                hole.size = box.size;
                hole.carving = true;
            }
        }

        private static void Paper(Interactable of)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            Object.Destroy(go.GetComponent<Collider>());
            go.transform.SetParent(of.transform, false);
            go.transform.localPosition = new Vector3(0, 0.04f, 0);
            go.transform.localScale = new Vector3(0.4f, 0.03f, 0.55f);
            go.GetComponent<Renderer>().material.SetColor("_BaseColor", new Color(0.85f, 0.8f, 0.65f));
        }

        // A lantern on the ground beside every way out, so it is seen before its name can be read.
        private void Lantern(Interactable way)
        {
            GameObject prefab = _views.PropPrefab("set_lantern");
            Vector3 at = way.transform.position;
            foreach (Vector3 side in new[] { Vector3.left, Vector3.right, Vector3.forward, Vector3.back })
                if (NavMesh.SamplePosition(at + side * 1.5f, out NavMeshHit hit, 0.4f, NavMesh.AllAreas)) { at = hit.position; break; }
            if (prefab != null)
            {
                GameObject go = Object.Instantiate(prefab, at, Quaternion.identity, way.transform);
                go.transform.localScale *= 1.5f;
                foreach (Collider c in go.GetComponentsInChildren<Collider>()) Object.Destroy(c);
            }
            Light l = HavenLamp(way.transform);
            l.name = "Way light";
            l.transform.position = at + Vector3.up * 1.4f;
            l.intensity = 3500 / (4 * Mathf.PI);
            l.range = 9;
        }

        // ART_DIRECTION: 2200 K, 12 m, never flickers.
        private Light HavenLamp(Transform parent)
        {
            var l = new GameObject("Haven light").AddComponent<Light>();
            l.transform.SetParent(parent, false);
            l.transform.localPosition = new Vector3(0, 2.8f, 0);
            l.type = LightType.Point;
            l.gameObject.AddComponent<UnityEngine.Rendering.HighDefinition.HDAdditionalLightData>();
            l.useColorTemperature = true;
            l.colorTemperature = 2200;
            l.intensity = 900 / (4 * Mathf.PI);
            l.range = 12;
            return l;
        }

        // ------------------------------------------------------------------ monsters

        private void Packs()
        {
            AiDirector d = _session.Director;
            List<Position3> keep = new List<Position3>(), small = new List<Position3>();
            foreach (ZoneFixedPack p in Zone.FixedPacks)
            {
                Position3 at = ZoneMap.Place(Zone, p.Submap, p.PosM);
                (p.Small == true ? small : keep).Add(at);
                List<Position3> roam = p.RoamM > 0 ? new ZoneMap(_session.Db, Zone, Zone.Submaps.FindIndex(s => s.Id == p.Submap)).RoamSpots(at, p.RoamM.Value) : null;
                if (p.ExhibitYawDeg != null) d.SpawnPack(d.Packs.PlanFixed(Zone, p, d.Rng), at, null, p.ExhibitYawDeg);
                else Spawn(d.Packs.PlanFixed(Zone, p, d.Rng), at, roam);
            }
            foreach (ZoneElitePack p in Zone.ElitePacks)
            {
                Position3 at = ZoneMap.Place(Zone, p.Submap, p.PosM);
                keep.Add(at);
                Spawn(d.Packs.PlanElite(Zone, p, d.Rng), at);
            }
            foreach (var w in Zone.Waypoints) keep.Add(ZoneMap.Place(Zone, w.Submap, w.PosM));
            foreach (ZoneHaven h in Zone.Havens) keep.Add(ZoneMap.Place(Zone, h.Submap, h.PosM));
            foreach (ZoneEntrance e in Zone.Entrances) keep.Add(ZoneMap.Place(Zone, e.Submap, e.PosM));
            foreach (ZoneBoss b in Zone.Bosses) if (!_session.IsBossGone(b)) keep.Add(_session.SpawnBoss(b).Position);
            foreach (ArenaPoint p in _arena) if (p.Kind != "escape") keep.Add(p.transform.position.ToCore()); // nobody else in a boss's arena
            if (Zone.RandomPacks.Count == 0 || Zone.RandomPacks.Pool.Count == 0) return;
            // Shared out over the submaps by their size.
            int cells = 0, left = Zone.RandomPacks.Count;
            foreach (ZoneSubmap s in Zone.Submaps) cells += s.WidthCells * s.HeightCells;
            for (int i = 0; i < Zone.Submaps.Count; i++)
            {
                var map = new ZoneMap(_session.Db, Zone, i);
                int count = i == Zone.Submaps.Count - 1 ? left : Mathf.RoundToInt((float)Zone.RandomPacks.Count * map.Width * map.Height / cells);
                left -= count;
                foreach (Position3 at in map.RandomPackSpots(count, keep, d.Rng, small))
                {
                    string template = Zone.RandomPacks.Pool[d.Rng.NextInt(0, Zone.RandomPacks.Pool.Count)];
                    Spawn(d.Packs.Plan(template, Zone.Id, _session.AreaLevelAt(at), Zone.MagicPackChancePct, Zone.RarePackChancePct, d.Rng), at);
                }
            }
        }

        // ------------------------------------------------------------------ every frame

        /// <summary>Tells Core what surrounds the player.</summary>
        public void Tick(Vector3 player)
        {
            var env = new SanityEnvironment { InCombatZone = Zone.Type != "hub", AuraDrainPerSecond = _session.BossSanityDrain() };
            foreach ((string id, Vector3 at, Light lamp) in _havens)
            {
                bool lit = _session.World.IsHavenLit(id);
                lamp.enabled = lit;
                if (lit && (player - at).sqrMagnitude < HavenRadius * HavenRadius) env.InSafeHaven = true;
            }
            foreach (AiMarker m in AiMarker.All)
                if (m.Kind == AiMarkerKind.Light && (player - m.transform.position).sqrMagnitude < m.Radius * m.Radius * 0.5f) { env.InLamplight = true; break; }
            _session.Player.SanitySystem.Environment = env;

            if (_artifact != null) _artifact.Idle = _session.HasMagic || !_session.Quests.IsObjectiveAvailable(_artifact.Id);
            var fight = _session.Boss?.Behaviour as IBrazierFight;
            for (int i = 0; i < _brazierUse.Count; i++) _brazierUse[i].Idle = fight == null || fight.Braziers[i].Lit;

            int map = Mathf.Clamp((int)(player.z / ZoneMap.SubmapSpacing), 0, Zone.Submaps.Count - 1);
            if (map != _submap)
            {
                _session.World.ReachLocation(Zone.Submaps[_submap = map].Id);
                if (_light != null) _light.Submap = map;
            }
            for (int i = _places.Count - 1; i >= 0; i--)
            {
                if ((player - _places[i].at).sqrMagnitude > ReachRadius * ReachRadius) continue;
                _session.World.ReachLocation(_places[i].id);
                _places.RemoveAt(i);
            }
            if (_unseen == null) return;
            if (env.InSafeHaven) _unseen.ForceDespawnAll();
            else _unseen.Tick(_session.AreaLevelAt(player.ToCore()));
        }
    }
}
