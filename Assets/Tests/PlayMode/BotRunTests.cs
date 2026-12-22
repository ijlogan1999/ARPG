using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;
using DrownedStar.Core.Rng;
using DrownedStar.Game;
using DrownedStar.Game.World;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.TestTools;
using MouseButton = UnityEngine.InputSystem.LowLevel.MouseButton;

namespace DrownedStar.Tests
{
    /// <summary>
    /// Plays a zone with keyboard and mouse as a careful beginner would: goes from pack to pack, shoots or punches what is
    /// near, keeps a distance if the class can, rolls when pressed and drinks when hurt. Writes one line for every fight to
    /// Logs/bot.csv. It takes minutes, so it only runs when it is asked for: -testFilter BotRun with DS_BOT set to
    /// zone:level[:seeds].
    /// </summary>
    [TestFixture("occult_scholar"), TestFixture("gunfighter"), TestFixture("zealot")]
    public sealed partial class BotRunTests : PlaySceneTest
    {
        private const float FightRange = 13, Patience = 90;
        private readonly string _class, _zone;
        private readonly int _level;

        public BotRunTests(string classId)
        {
            _class = classId;
            string[] plan = (System.Environment.GetEnvironmentVariable("DS_BOT") ?? "z01_rail_cut:1").Split(':');
            _zone = plan[0];
            _level = int.Parse(plan[1]);
        }

        protected override string SceneName => ZoneRuntime.ScenePath(_zone);
        protected override GameLaunch Start => new GameLaunch { ClassId = _class, Name = "Bot", Level = _level };

        private double _taken, _biggest, _dealt;
        private int _hits, _kills, _drunk, _rolls, _deaths;
        private string _worst = "";
        private readonly Dictionary<string, double> _by = new Dictionary<string, double>();

        // In the ruined museum there is nothing but what the watchman leaves.
        private IEnumerator TakeFirstWeapon(DrownedStar.Core.Session.GameSession session)
        {
            Vector3 at = _game.PlayerBody.transform.position;
            session.Quests.SetFlag(DrownedStar.Core.Session.GameSession.WatchmanFlag);
            session.DropFirstWeapon(new Core.Entities.Position3(at.x, 0, at.z));
            yield return Frames(20);
            Assert.IsTrue(_game.PickUpNearest());
            yield return Frames(10);
            Assert.IsNotNull(session.Skills.MainHand);
        }

        // The Scholar's first weapon is a letter opener.
        private bool Melee => _class == "zealot" || (_class == "occult_scholar" && !_game.Session.HasMagic);

        [UnityTest, Timeout(3600000)]
        public IEnumerator BotRun([NUnit.Framework.Range(1, 3)] int round)
        {
            if (System.Environment.GetEnvironmentVariable("DS_BOT") == null) Assert.Ignore("set DS_BOT to zone:level");
            yield return SkipTalk();
            var session = _game.Session;
            _deaths = 0; // NUnit keeps one object for all rounds
            session.PlayerHit += (request, result) =>
            {
                double d = result.Damage.Total;
                if (d <= 0) return;
                _hits++;
                _taken += d;
                string who = request.Attack?.Id ?? "?";
                _by[who] = (_by.TryGetValue(who, out double was) ? was : 0) + d;
                if (d > _biggest) { _biggest = d; _worst = who; }
            };
            session.MonsterHit += h => { _dealt += h.Result.Damage.Total; if (h.Result.Killed) _kills++; };
            if (session.HasMagic) Outfit(session);
            else yield return TakeFirstWeapon(session);
            int floors = 1 + (session.HasMagic ? 0 : 1);
            float begun = Time.time;
            for (int floor = 0; floor < floors; floor++)
            {
            if (floor > 0) { _game.Use(_game.Zone.Interactables.First(i => i.Kind == InteractKind.Stairs)); yield return Frames(30); }
            var path = new NavMeshPath();
            var goals = new List<(string name, Vector3 at, float far)>();
            Vector3 from = _game.PlayerBody.transform.position;
            foreach (AiPack pack in session.Director.Agents.Where(a => a.Pack != null && !(a.Behaviour is EncounterBehaviour)).Select(a => a.Pack).Distinct())
            {
                AiAgent first = pack.Members[0];
                var at = new Vector3((float)first.Home.X, 0, (float)first.Home.Z);
                if (!NavMesh.SamplePosition(at, out NavMeshHit hit, 4, NavMesh.AllAreas) || !NavMesh.CalculatePath(from, hit.position, NavMesh.AllAreas, path) || path.status != NavMeshPathStatus.PathComplete) continue;
                goals.Add((string.Join("+", pack.Members.GroupBy(m => m.Profile.Enemy.Id.Replace("enemy_", "")).Select(g => g.Count() + " " + g.Key)), hit.position, Length(path)));
            }
            goals.Sort((a, b) => a.far.CompareTo(b.far));
            // The great skeleton comes last, before the stone.
            AiAgent great = session.Director.Agents.FirstOrDefault(a => a.Behaviour is GreatSkeletonBehaviour && a.Monster.IsAlive);
            if (great != null && great.Home.Z > 200 == floor > 0) goals.Add(("great skeleton", new Vector3((float)great.Home.X, 0, (float)great.Home.Z), 0));
            foreach ((string name, Vector3 at, float _) in goals)
            {
                _taken = _biggest = _dealt = 0; _hits = _kills = _drunk = _rolls = 0; _worst = ""; _by.Clear();
                double life = session.Player.Life.Max, low = 1;
                int level = session.Player.Level;
                Spend(session);
                float start = Time.time, fought = 0;
                bool died = false;
                while (Time.time - start < (name == "great skeleton" ? 4 * Patience : Patience))
                {
                    if (!session.Player.IsAlive)
                    {
                        died = true;
                        _deaths++;
                        Send(Vector3.zero, false);
                        for (int i = 0; i < 1200 && !session.Player.IsAlive; i++) { if (i > 60) _game.Respawn(); yield return null; }
                        _marks.Clear();
                        yield return Frames(30);
                        break;
                    }
                    Transform body = _game.PlayerBody.transform;
                    low = System.Math.Min(low, session.Player.Life.Current / session.Player.Life.Max);
                    var near = _game.Enemies.Where(e => e.Key.Monster.IsAlive && e.Key.State != AiState.Hidden && !e.Key.IsDisguised && Flat(e.Value.transform.position - body.position).magnitude < FightRange)
                        .Where(e => e.Key.Engaged || Flat(e.Value.transform.position - at).magnitude < 12) // others are met later
                        .OrderBy(e => Flat(e.Value.transform.position - body.position).magnitude + Tough(e.Key)).ToList();
                    if (near.Count == 0 && Flat(at - body.position).magnitude < 2) break;
                    if (near.Count > 0) fought += Time.deltaTime;
                    foreach (TelegraphRequest t in session.Director.Telegraphs)
                        if (t.Area.Shape != TelegraphShape.SafeRing) _marks.Add((t.Area, Time.time + 0.3f, Time.time + (float)(t.Delay + t.Duration)));
                    // Bolts in flight: a step to the side is enough.
                    foreach (AttackRequest r in session.Director.Attacks) if (r.ImpactDelay > 0.25) _marks.Add((r.Area, Time.time + 0.2f, Time.time + (float)r.ImpactDelay));
                    _marks.RemoveAll(m => m.until < Time.time);
                    if (Flat(body.position - _was).magnitude > 1) { _was = body.position; _still = Time.time; }
                    else if (near.Count == 0 && Time.time - _still > 4)
                    {
                        // Walking and getting nowhere: note the place, then go round it.
                        File.AppendAllText("Logs/bot_stuck.csv", string.Join(",", _zone, _class, body.position.x.ToString("0.0"), body.position.y.ToString("0.0"), body.position.z.ToString("0.0"), "to", at.x.ToString("0"), at.z.ToString("0")) + "\n");
                        for (int i = 0; i < 40; i++) { Send(Quaternion.Euler(0, _stuck * 100, 0) * Vector3.forward, false); yield return null; }
                        _stuck++;
                        _still = Time.time;
                    }
                    Play(session, body, near.Select(e => e.Value.transform.position).ToList(), at, path);
                    yield return null;
                }
                string by = string.Join(" ", _by.OrderByDescending(b => b.Value).Take(3).Select(b => b.Key.Replace("atk_", "") + "=" + (b.Value / life * 100).ToString("0")));
                string line = string.Join(",", _zone, _class, round, level, name, died ? "DIED" : Time.time - start >= (name == "great skeleton" ? 4 * Patience : Patience) ? "SLOW" : "ok", fought.ToString("0.0"), _kills, _hits,
                    (_taken / life * 100).ToString("0"), (low * 100).ToString("0"), (_biggest / life * 100).ToString("0"), _worst, _drunk, _rolls, by, (_dealt / System.Math.Max(1, fought)).ToString("0") + " dps");
                File.AppendAllText("Logs/bot.csv", line + "\n");
            }
            }
            File.AppendAllText("Logs/bot.csv", string.Join(",", _zone, _class, round, session.Player.Level, "TOTAL", _deaths + " deaths", ((Time.time - begun) / 60).ToString("0.0") + " min") + "\n");
        }

        // Points go into whatever is next to what the class has: life first, then in the order of the data.
        private static void Spend(Core.Session.GameSession session)
        {
            var tree = session.Constellation;
            while (tree.PointsAvailable > 0)
            {
                var open = session.Db.ConstellationData.Nodes.Where(n => tree.CanAllocate(n.Id) && n.Type != "keystone").ToList();
                var next = open.FirstOrDefault(n => n.Mods.Any(m => m.Stat.Contains("life"))) ?? open.FirstOrDefault();
                if (next == null || !tree.TryAllocate(next.Id)) return;
            }
        }

        // What a player of this level would have found by now: magic things for every slot, and a weapon of the class's own kind.
        private void Outfit(Core.Session.GameSession session)
        {
            if (_level < 3) return;
            var rng = new Pcg32(7);
            var generator = new ItemGenerator(session.Db);
            Equipment worn = session.Items.Equipment;
            string weapon = generator.Catalog.GetBase(worn.Get(EquipmentSlot.MainHand)).ItemClass;
            var filled = new HashSet<EquipmentSlot>();
            for (int i = 0; i < 1500; i++)
            {
                ItemInstance item = generator.Generate(new ItemRollRequest { ItemLevel = _level, ClassId = _class, ClassAppropriate = true, MinRarity = RarityIds.Magic }, rng);
                if (item.Rarity != RarityIds.Magic) continue;
                item.Identified = true;
                foreach (string id in generator.Catalog.GetBase(item).EquipSlots)
                {
                    EquipmentSlot slot = GameIds.ParseEquipmentSlot(id);
                    if (filled.Contains(slot) || (slot == EquipmentSlot.OffHand && worn.Get(slot) == null)) continue;
                    if (slot == EquipmentSlot.MainHand && generator.Catalog.GetBase(item).ItemClass != weapon) continue;
                    if (generator.Catalog.GetBase(item).LevelReq < _level - 4) continue;
                    if (worn.Equip(item, slot, _level).Outcome == EquipOutcome.Equipped) { filled.Add(slot); break; }
                }
            }
            session.Player.SyncPools();
            session.Player.Life.Fill();
            Debug.Log("[Bot] " + _class + " " + _level + " wears " + string.Join(", ", worn.All().Select(w => w.Key + ":" + w.Value.Rarity)) + " life " + session.Player.Life.Max);
        }

        // A person who has to walk up to them leaves the armoured one for last.
        private float Tough(AiAgent agent) => _class == "zealot" && agent.Profile.Enemy.LifeMult > 1.5 ? 7 : 0;

        private float _drinkAt, _rollAt, _skillAt, _leapAt;
        private int _skill, _stuck;
        private float _still;
        private Vector3 _was;
        private readonly List<(AttackShape area, float seen, float until)> _marks = new List<(AttackShape, float, float)>();

        // The way out of a danger mark, once a person would have seen it; zero when there is none.
        private Vector3 WayOut(Vector3 me)
        {
            foreach ((AttackShape a, float seen, float until) in _marks)
            {
                if (Time.time < seen || a.Shape == TelegraphShape.Ring || (a.Radius > 9 && a.Shape != TelegraphShape.Cone)) continue; // too wide to run from
                var from = new Vector3((float)a.Origin.X, 0, (float)a.Origin.Z);
                Vector3 to = Flat(me) - from, along = Flat(new Vector3((float)a.Direction.X, 0, (float)a.Direction.Z)).normalized;
                Vector3 side = Vector3.Cross(Vector3.up, along);
                float ahead = Vector3.Dot(to, along), across = Vector3.Dot(to, side);
                if (a.Shape == TelegraphShape.Line)
                {
                    if (ahead > -0.5f && ahead < a.Length + 0.5 && Mathf.Abs(across) < a.Width / 2 + 0.5) return side * (across < 0 ? -1 : 1);
                }
                else if (to.magnitude < a.Radius + 0.5)
                {
                    if (a.Shape == TelegraphShape.Cone && Vector3.Angle(along, to) > a.AngleDeg / 2 + 8) continue;
                    return a.Shape == TelegraphShape.Cone ? (to.magnitude > a.Radius * 0.6 ? to.normalized : side * (across < 0 ? -1 : 1)) : to.magnitude > 0.2f ? to.normalized : Vector3.right;
                }
            }
            return Vector3.zero;
        }

        private void Play(Core.Session.GameSession session, Transform body, List<Vector3> near, Vector3 goal, NavMeshPath path)
        {
            var keys = new List<Key>();
            Vector3 move = Vector3.zero, aim = body.position + body.forward * 4;
            bool fire = false, hurl = false;
            float reach = Melee ? 1.7f : 9;
            if (near.Count > 0)
            {
                Vector3 to = Flat(near[0] - body.position);
                aim = near[0];
                // Nobody shoots at a wall for long: walk until the way is free.
                bool open = !NavMesh.Raycast(body.position, near[0], out NavMeshHit _, NavMesh.AllAreas);
                fire = to.magnitude < reach + 1 && open;
                if (to.magnitude > reach || !open) move = Way(body.position, near[0], path);
                else if (!Melee && to.magnitude < 4)
                {
                    // Backwards, or sideways where a wall is behind.
                    move = -to.normalized;
                    for (int turn = 0; turn < 150 && NavMesh.Raycast(body.position, body.position + Quaternion.Euler(0, turn, 0) * move * 2.5f, out NavMeshHit _, NavMesh.AllAreas); turn += 30)
                        if (!NavMesh.Raycast(body.position, body.position + Quaternion.Euler(0, turn + 30, 0) * move * 2.5f, out NavMeshHit _, NavMesh.AllAreas)) { move = Quaternion.Euler(0, turn + 30, 0) * move; break; }
                }
                else if (!Melee && open) move = Vector3.Cross(Vector3.up, to).normalized * (Mathf.Repeat(Time.time, 3) < 1.5f ? 1 : -1); // never stands still
                // The Zealot leaps to what is out of reach and throws the relic on the way.
                hurl = _class == "zealot" && open && to.magnitude > 3.5f && to.magnitude < 9;
                if (hurl && to.magnitude < 8 && Time.time > _leapAt) { keys.Add(Key.E); if (Time.time > _leapAt + 0.3f) _leapAt = Time.time + 1.5f; }
                Vector3 way = WayOut(body.position);
                if (way != Vector3.zero)
                {
                    move = way;
                    if (Time.time > _rollAt) { keys.Add(Key.Space); _rollAt = Time.time + 2.5f; _rolls++; }
                }
                int close = near.Count(p => Flat(p - body.position).magnitude < 1.8f);
                if (close >= (_class == "zealot" ? 6 : 4) && Time.time > _rollAt) { keys.Add(Key.Space); _rollAt = Time.time + 2.5f; _rolls++; }
                // One of the other Rites now and then.
                if (fire && Time.time > _skillAt)
                {
                    keys.Add(new[] { Key.Q, Key.E, Key.R, Key.F }[_skill++ % 4]);
                    if (Time.time > _skillAt + 0.4f) _skillAt = Time.time + 1.2f;
                }
            }
            else move = Way(body.position, goal, path);
            if (_go.HasValue) move = Flat(_go.Value - body.position).magnitude < 0.6f ? Vector3.zero : Way(body.position, _go.Value, path);
            if (_hold) { move = Vector3.zero; keys.Clear(); fire = hurl = false; }
            else if (_rollNow && Time.time > _rollAt - 1.5f) { keys.Add(Key.Space); _rollAt = Time.time + 2.5f; _rolls++; }
            if (session.Player.Life.Current < session.Player.Life.Max * 0.5 && Time.time > _drinkAt) { keys.Add(Key.Digit1); _drinkAt = Time.time + 3; _drunk++; }
            if (session.Player.Will.Current < session.Player.Will.Max * 0.2 && Time.time > _drinkAt) { keys.Add(Key.Digit2); _drinkAt = Time.time + 3; }

            Vector3 local = Quaternion.Euler(0, -45, 0) * move.normalized;
            if (local.z > 0.38f) keys.Add(Key.W);
            if (local.z < -0.38f) keys.Add(Key.S);
            if (local.x > 0.38f) keys.Add(Key.D);
            if (local.x < -0.38f) keys.Add(Key.A);
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(keys.ToArray()));
            var mouse = new MouseState { position = _camera.WorldToScreenPoint(aim) };
            InputSystem.QueueStateEvent(_mouse, fire ? mouse.WithButton(MouseButton.Left) : hurl ? mouse.WithButton(MouseButton.Right) : mouse);
        }

        private static Vector3 Way(Vector3 from, Vector3 to, NavMeshPath path)
        {
            if (!NavMesh.CalculatePath(from, to, NavMesh.AllAreas, path)) return Flat(to - from);
            foreach (Vector3 corner in path.corners.Skip(1)) if (Flat(corner - from).magnitude > 0.5f) return Flat(corner - from);
            return Flat(to - from);
        }

        private static float Length(NavMeshPath path)
        {
            float sum = 0;
            for (int i = 1; i < path.corners.Length; i++) sum += Vector3.Distance(path.corners[i - 1], path.corners[i]);
            return sum;
        }
    }
}
