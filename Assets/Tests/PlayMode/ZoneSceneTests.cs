using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Quests;
using DrownedStar.Game;
using DrownedStar.Game.UI;
using DrownedStar.Game.World;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.TestTools;

namespace DrownedStar.Tests
{
    /// <summary>What every zone scene must do: everything in it can be reached, and pictures show it.</summary>
    public abstract class ZoneSceneTests : PlaySceneTest
    {
        protected abstract string Zone { get; }
        /// <summary>Places to photograph.</summary>
        protected abstract (string name, float x, float z)[] Spots { get; }
        protected override string SceneName => ZoneRuntime.ScenePath(Zone);
        protected override GameLaunch Start => new GameLaunch { ClassId = "gunfighter", Name = "Test", Level = 8, FixedSeed = true };

        [UnityTest, Timeout(600000)]
        public IEnumerator EveryPlaceCanBeReached()
        {
            yield return SkipTalk();
            var path = new NavMeshPath();
            var lost = new List<string>();
            // Everything must connect to the entrance, by foot and by stairs.
            var starts = new List<Vector3> { _game.PlayerBody.transform.position };
            starts.AddRange(_game.Zone.Interactables.Where(i => i.Kind == InteractKind.Stairs).Select(i => i.transform.position));
            void Check(string what, Vector3 at, float reach)
            {
                if (NavMesh.SamplePosition(at, out NavMeshHit hit, reach, NavMesh.AllAreas))
                    foreach (Vector3 from in starts)
                        if (NavMesh.SamplePosition(from, out NavMeshHit f, 2, NavMesh.AllAreas) && NavMesh.CalculatePath(f.position, hit.position, NavMesh.AllAreas, path) && path.status == NavMeshPathStatus.PathComplete) return;
                lost.Add(what + " " + at);
            }
            foreach (Interactable i in _game.Zone.Interactables) Check(i.name, i.transform.position, i.Range);
            foreach (AiAgent a in _game.Session.Director.Agents) Check(a.Profile.Enemy.Id, new Vector3((float)a.Position.X, 0, (float)a.Position.Z), 2);
            // Wherever the arrow can point in this zone.
            var guide = new DrownedStar.Core.Session.ObjectiveGuide(_game.Session);
            foreach (var q in _game.Session.Db.Quests)
                foreach (var o in q.Objectives)
                {
                    // Nothing leads back into the ruined museum, and out of it leads only the artifact.
                    bool ruin = q.Id == DrownedStar.Core.Session.GameSession.OpeningQuest && o.Id != "obj_m00_curator";
                    if (ruin != (Zone == DrownedStar.Core.Session.GameSession.RuinZone)) continue;
                    var p = guide.To(o.Id);
                    if (p != null) Check("goal of " + o.Id, new Vector3((float)p.Position.X, 0, (float)p.Position.Z), 2.5f);
                    else if (o.Id != "obj_m01_survive_train") lost.Add("no goal for " + o.Id);
                }
            Debug.Log("[Zone] " + Zone + " interactables=" + _game.Zone.Interactables.Count + " monsters=" + _game.Session.Director.Agents.Count);
            Assert.IsEmpty(lost, string.Join("; ", lost));
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator Pictures()
        {
            yield return SkipTalk();
            foreach (AiAgent a in _game.Session.Director.Agents.ToList()) a.Despawn("picture");
            foreach ((string name, float x, float z) in Spots)
            {
                Assert.IsTrue(NavMesh.SamplePosition(new Vector3(x, 0, z), out NavMeshHit hit, 4, NavMesh.AllAreas), name);
                _game.PlayerBody.Warp(hit.position);
                yield return Frames(90);
                yield return Capture(Zone.Substring(0, Zone.IndexOf('_')) + "_" + name);
            }
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator CratesBreakAndTravelIsQuicker()
        {
            yield return SkipTalk();
            foreach (AiAgent a in _game.Session.Director.Agents.ToList()) a.Despawn("test");
            var player = _game.Session.Player;
            yield return Frames(400); // the last hit is more than five seconds ago
            var travel = _game.Session.Db.Constants.Movement.Travel;
            Assert.AreEqual(_game.Zone.Zone.Type == "hub" ? travel.TownSpeedPct : travel.OutOfCombatSpeedPct, player.TravelSpeedPct);
            int crates = _game.Session.Crates.Count;
            if (_game.Zone.Zone.Breakables.Count == 0) yield break; // nobody leaves crates in a tidy museum
            Assert.AreEqual(_game.Zone.Zone.Breakables.Sum(b => (int)b.Count), crates);
            Transform first = Object.FindObjectsByType<Transform>(FindObjectsSortMode.None).First(t => t.name == "Crate " + _game.Zone.Zone.Breakables[0].Id + " 0");
            var at = _game.Session.Crates[0].Position;
            Assert.Less(Vector3.Distance(first.position, new Vector3(at.X, first.position.y, at.Z)), 0.1f);
            Assert.IsNotNull(first.GetComponentInChildren<Renderer>(), "a crate has no model");
            NavMesh.SamplePosition(first.position, out NavMeshHit beside, 4, NavMesh.AllAreas);
            _game.PlayerBody.Warp(beside.position);
            yield return Frames(60);
            yield return Capture(Zone.Substring(0, Zone.IndexOf('_')) + "_crates");
            _game.Session.HitBreakables(at, at, 0);
            yield return Frames(3);
            Assert.Less(_game.Session.Crates.Count, crates);
            Assert.IsTrue(first == null, "the broken crate still stands");
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator FrameTimeInTheBusiestFight()
        {
            yield return SkipTalk();
            var agents = _game.Session.Director.Agents.Where(a => a.Monster.IsAlive && a != _game.Session.Boss).ToList();
            if (agents.Count == 0) yield break; // a place without fights
            AiAgent middle = agents.OrderByDescending(a => agents.Count(b => AiMath.Dist(a.Position, b.Position) < 22)).First();
            var near = agents.Where(b => AiMath.Dist(middle.Position, b.Position) < 22).ToList();
            Assert.IsTrue(NavMesh.SamplePosition(new Vector3((float)middle.Position.X, 0, (float)middle.Position.Z), out NavMeshHit hit, 4, NavMesh.AllAreas));
            _game.PlayerBody.Warp(hit.position);
            Time.captureDeltaTime = 0;
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = -1;
            _camera.targetTexture = _screen;
            // Two seconds for them to come, then measure while the player keeps shooting; nobody dies of it.
            float start = Time.realtimeSinceStartup, from = 0, worst = 0;
            int frames = 0;
            while (Time.realtimeSinceStartup - start < 6)
            {
                _game.Session.Player.Life.Fill();
                foreach (AiAgent a in near) if (a.Monster.IsAlive) a.Monster.Life.Fill();
                Send(Vector3.zero, true, _game.PlayerBody.transform.position + Vector3.right * 4);
                if (from == 0 && Time.realtimeSinceStartup - start > 2) from = Time.realtimeSinceStartup;
                if (from > 0) { frames++; worst = Mathf.Max(worst, Time.unscaledDeltaTime); }
                yield return null;
            }
            float ms = (Time.realtimeSinceStartup - from) / frames * 1000;
            _camera.targetTexture = null;
            Debug.Log("[Zone] " + Zone + " fight near=" + near.Count + " engaged=" + near.Count(a => a.Engaged) + " frame ms=" + ms.ToString("0.0") + " worst=" + (worst * 1000).ToString("0.0") + " gpu=" + SystemInfo.graphicsDeviceName);
            Assert.Less(ms, 16.7f, "under 60 frames per second");
        }

        // Starts a quest, after finishing what it requires.
        protected void Begin(string quest)
        {
            QuestSystem q = _game.Session.Quests;
            var def = _game.Session.Db.Quests.Get(quest);
            foreach (string before in def.RequiresComplete.Concat(def.RequiresActive))
            {
                if (q.GetState(before) == QuestState.Complete) continue;
                Begin(before);
                foreach (var o in _game.Session.Db.Quests.Get(before).Objectives) q.CompleteObjective(o.Id);
                q.TryTurnIn(before);
            }
            q.TryStart(quest);
            Assert.AreEqual(QuestState.Active, q.GetState(quest));
            while (_game.Session.PendingRewards.Count > 0) _game.Session.ChooseReward(_game.Session.PendingRewards[0].Options[0].InstanceId);
        }

        // Loads the zone again with the character as it is now.
        protected IEnumerator Reload()
        {
            GameBootstrap.Load(new GameLaunch { ClassId = _game.Session.Player.ClassId, Save = _game.Session.Save(), FixedSeed = true }, _game.Session.Db);
            yield return Frames(10);
            _game = Object.FindFirstObjectByType<GameBootstrap>();
            Use(_game.Screens);
            _panel.clearColor = false;
            yield return Frames(3);
        }

        protected Interactable Thing(InteractKind kind, string id = null) => _game.Zone.Interactables.First(i => i != null && i.Kind == kind && (id == null || i.Id == id));
    }

    /// <summary>Gallows Cut with its small packs and crates.</summary>
    public sealed class GallowsCutFillTests : ZoneSceneTests
    {
        protected override string Zone => "z01_rail_cut";
        protected override (string, float, float)[] Spots => new[] { ("ridge", 110f, 66f), ("east", 214f, 42f) };
    }

    /// <summary>The Tide Marsh: boards that stay dry, a tide that is seen, and people who walk into the sea.</summary>
    public sealed class TideMarshTests : ZoneSceneTests
    {
        protected override string Zone => "z01b_tide_marsh";
        protected override (string, float, float)[] Spots => new[]
        {
            ("arrival", 8f, 66f), ("boards", 50f, 48f), ("second_flat", 94f, 60f), ("hut", 160f, 52f), ("flats", 206f, 40f), ("bearer", 226f, 48f), ("last_bridge", 258f, 66f), ("town", 296f, 66f),
        };

        [UnityTest, Timeout(600000)]
        public IEnumerator TheTideRisesOverTheMudAndNotTheBoards()
        {
            yield return SkipTalk();
            foreach (AiAgent a in _game.Session.Director.Agents.ToList()) a.Despawn("test");
            var s = _game.Session;
            NavMesh.SamplePosition(new Vector3(18, 0, 50), out NavMeshHit mud, 2, NavMesh.AllAreas);
            NavMesh.SamplePosition(new Vector3(18, 0, 66), out NavMeshHit boards, 2, NavMesh.AllAreas);
            Assert.Less(mud.position.y, boards.position.y - 0.12f, "the mud does not lie lower");
            Transform sheet = _game.Zone.Parts("tide").Single().transform;
            _game.PlayerBody.Warp(mud.position);
            yield return Frames(30);
            Assert.Less(sheet.position.y, mud.position.y, "water on the mud at low tide");
            yield return Capture("z01b_low_tide");
            for (int i = 0; i < 1200 && s.TideShare < 1; i++) { s.TickSystems(0.05); if (i % 20 == 0) yield return null; }
            yield return Frames(30);
            Assert.IsTrue(s.InTide);
            Assert.Greater(sheet.position.y, mud.position.y + 0.1f);
            Assert.Less(sheet.position.y, boards.position.y);
            yield return Capture("z01b_high_tide");
            // Up onto the boards on foot.
            float left = 6;
            while (_game.PlayerBody.transform.position.z < 66 && (left -= Time.deltaTime) > 0) { Send(Vector3.forward, false); yield return null; }
            Send(Vector3.zero, false);
            yield return Frames(5);
            Assert.GreaterOrEqual(_game.PlayerBody.transform.position.z, 65, "cannot climb onto the boards");
            Assert.IsFalse(s.InTide);
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator SleepwalkersAreSeenWakenAndSink()
        {
            yield return SkipTalk();
            foreach (AiAgent a in _game.Session.Director.Agents.ToList()) a.Despawn("test");
            var s = _game.Session;
            GameObject Seen(string npc) => GameObject.Find("Sleepwalker " + npc);
            yield return Frames(5);
            Assert.IsNotNull(Seen("npc_orrin_tuck"));
            Assert.IsNotNull(Seen("npc_edith_sayle"));
            var tuck = s.Sleepwalkers.First(w => w.Data.Npc == "npc_orrin_tuck");
            NavMesh.SamplePosition(new Vector3(38, 0, 50), out NavMeshHit beside, 3, NavMesh.AllAreas);
            _game.PlayerBody.Warp(beside.position);
            yield return Frames(90);
            Assert.AreEqual(DrownedStar.Core.Session.SleepwalkerState.Walking, tuck.State);
            yield return Capture("z01b_sleepwalker");
            _game.PlayerBody.Warp(Seen("npc_orrin_tuck").transform.position);
            yield return Frames(20);
            Assert.AreEqual(DrownedStar.Core.Session.SleepwalkerState.Woken, tuck.State);
            yield return Capture("z01b_woken");
            // Nobody comes for the next one.
            var vane = s.Sleepwalkers.First(w => w.Data.Npc == "npc_lettie_vane");
            NavMesh.SamplePosition(new Vector3(90, 0, 42), out beside, 3, NavMesh.AllAreas);
            _game.PlayerBody.Warp(beside.position);
            yield return Frames(30);
            Assert.AreEqual(DrownedStar.Core.Session.SleepwalkerState.Walking, vane.State);
            // On to the shore, near enough to see it and too far away to wake her.
            NavMesh.SamplePosition(new Vector3(96, 0, 24), out beside, 3, NavMesh.AllAreas);
            _game.PlayerBody.Warp(beside.position);
            for (int i = 0; i < 3600 && vane.State != DrownedStar.Core.Session.SleepwalkerState.Lost; i++) { s.Player.Life.Fill(); yield return null; }
            Assert.AreEqual(DrownedStar.Core.Session.SleepwalkerState.Lost, vane.State);
            yield return Frames(60);
            yield return Capture("z01b_lost");
            yield return Frames(200);
            Assert.IsNull(Seen("npc_lettie_vane"), "still seen after sinking");
        }
    }

    /// <summary>The Saltworks Wharf.</summary>
    public sealed class SaltworksTests : ZoneSceneTests
    {
        protected override string Zone => "z02_saltworks";
        protected override (string, float, float)[] Spots => new[]
        {
            ("arrival", 32f, 94f), ("lane", 34f, 66f), ("fishhouse", 100f, 74f), ("cannery", 142f, 76f), ("office", 200f, 72f), ("loft", 90f, 56f), ("nell", 30f, 48f),
            ("yard", 200f, 90f), ("coldhouse", 254f, 50f), ("pier", 230f, 24f),
        };

        [UnityTest, Timeout(600000)]
        public IEnumerator NellHandsOverTheRingWhenSheIsNamed()
        {
            Begin("quest_s02_what_the_water_kept");
            yield return Reload();
            foreach (AiAgent a in _game.Session.Director.Agents.ToList()) a.Despawn("test");
            Interactable nell = Thing(InteractKind.Meeting);
            _game.PlayerBody.Warp(nell.transform.position + Vector3.right * 2);
            yield return Frames(40);
            _game.Use(nell);
            yield return Frames(20);
            yield return Capture("z02_nell_talks");
            yield return SkipTalk(); // the first answer names her
            yield return Frames(5);
            Assert.AreEqual(1, _game.Session.Items.Inventory.CountOf("qitem_nells_ring"));
            Assert.IsFalse(_game.Zone.Interactables.Any(i => i != null && i.Kind == InteractKind.Meeting));
        }
    }

    /// <summary>Grey Rock Light.</summary>
    public sealed class LighthouseTests : ZoneSceneTests
    {
        protected override string Zone => "z02b_lighthouse";
        protected override (string, float, float)[] Spots => new[]
        {
            ("landing", 36f, 8f), ("causeway", 66f, 16f), ("cottage", 102f, 26f), ("yard", 124f, 32f), ("tower", 118f, 42f), ("gallery", 118f, 62f),
        };

        [UnityTest, Timeout(600000)]
        public IEnumerator TheCaptainWaitsAtTheTopOfTheStairs()
        {
            yield return SkipTalk(); // the game stands still while someone talks
            Assert.IsNull(_game.Session.Boss);
            foreach (AiAgent a in _game.Session.Director.Agents.ToList()) if (!(a.Behaviour is EncounterBehaviour)) a.Despawn("test");
            Interactable up = _game.Zone.Interactables.Single(i => i.Kind == InteractKind.Stairs && i.Label.StartsWith("Climb"));
            _game.PlayerBody.Warp(up.transform.position);
            yield return Frames(5);
            _game.Use(up);
            yield return Frames(60);
            Assert.Greater(_game.PlayerBody.transform.position.z, 54, "not in the gallery");
            Assert.IsNotNull(_game.Session.Boss, "the fight did not start");
            yield return Frames(200);
            yield return Capture("z02b_captain");
            Assert.IsTrue(((WreckCaptainBehaviour)_game.Session.Boss.Behaviour).BeamActive);
        }
    }

    /// <summary>Thessaly Farm and the Hollow Fields.</summary>
    public sealed class ChurchTests : ZoneSceneTests
    {
        protected override string Zone => "z04_st_brine";
        protected override (string, float, float)[] Spots => new[]
        {
            ("arrival", 34f, 76f), ("yard", 98f, 78f), ("graves", 170f, 72f), ("nave", 98f, 50f), ("crack", 122f, 44f), ("altar", 138f, 38f), ("chapel", 68f, 50f), ("vestry", 166f, 46f),
            ("cloister", 130f, 16f), ("tide_door", 216f, 12f), ("crypt", 54f, 454f), ("nest", 130f, 454f), ("hall", 110f, 424f), ("old_chapel", 208f, 434f), ("stair", 246f, 432f),
        };

        [UnityTest, Timeout(600000)]
        public IEnumerator TheTideDoorNeedsTheKey()
        {
            yield return SkipTalk();
            Interactable down = _game.Zone.Interactables.First(i => i.Kind == InteractKind.Stairs && i.Label.StartsWith("Go down"));
            _game.Use(down);
            yield return Frames(5);
            Assert.Less(_game.PlayerBody.transform.position.z, 200, "the door was open");
            _game.Session.Quests.SetFlag("flag_has_sexton_key");
            _game.Use(down);
            yield return Frames(5);
            Assert.Greater(_game.PlayerBody.transform.position.z, 300, "the door stayed shut");
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator TheDeaconPutsOutTheLightsAndTheyCanBeLitAgain()
        {
            yield return SkipTalk();
            foreach (AiAgent a in _game.Session.Director.Agents.ToList()) if (!(a.Behaviour is EncounterBehaviour)) a.Despawn("test");
            Assert.AreEqual(3, _game.Zone.Braziers.Count);
            Assert.AreEqual(6, _game.Zone.SaltBarrels.Count);
            _game.PlayerBody.Warp(new Vector3(203, 0, 436));
            yield return Frames(60);
            AiAgent boss = _game.Session.Boss;
            Assert.IsNotNull(boss, "the fight did not start");
            var deacon = (LanternDeaconBehaviour)boss.Behaviour;
            yield return Capture("z04_deacon");
            Assert.AreEqual(4, _game.Session.Director.Agents.Count(a => a.Options.Tag == "niche"));
            foreach (AiAgent a in _game.Session.Director.Agents.Where(a => a.Options.Tag == "niche"))
                Assert.IsTrue(_game.Zone.Niches.Any(n => (n - new Vector3((float)a.Position.X, 0, (float)a.Position.Z)).magnitude < 2), "a Hearer kneels outside the niches");

            boss.Monster.ApplyDamage(new DrownedStar.Core.Combat.DamageResult { LifeLost = boss.Monster.Life.Max * 0.36 });
            for (int i = 0; i < 1500 && !deacon.LightsOut; i++)
            {
                _game.Session.Player.Life.Fill();
                yield return null;
            }
            Assert.IsTrue(deacon.LightsOut, "the lights stayed on");
            yield return Frames(30);
            yield return Capture("z04_lights_out");
            // The one next to the player; one far away does not react.
            List<Interactable> all = _game.Zone.Interactables.Where(i => i.Kind == InteractKind.Brazier).OrderBy(i => Vector3.Distance(i.transform.position, _game.PlayerBody.transform.position)).ToList();
            Interactable use = all[0];
            int near = int.Parse(use.Id);
            Assert.IsFalse(deacon.Braziers[near].Lit);
            Assert.IsFalse(use.Idle);
            _game.Use(use);
            for (int i = 0; i < 300 && !deacon.Braziers[near].Lit && deacon.LightsOut; i++)
            {
                _game.Session.Player.Life.Fill();
                yield return null;
            }
            Assert.IsTrue(deacon.Braziers[near].Lit, "the brazier did not light");
            yield return Capture("z04_brazier");

            ArenaPoint barrel = _game.Zone.SaltBarrels[0];
            var at = new DrownedStar.Core.Entities.Position3(barrel.transform.position.x, 0, barrel.transform.position.z);
            _game.Session.HitBreakables(at, at, 0);
            yield return Frames(3);
            Assert.IsFalse(barrel.gameObject.activeSelf, "the barrel still stands");
            Assert.IsTrue(_game.Session.Hazards.Any(h => h.Id == "salt_line"), "no salt line");
            yield return Capture("z04_salt");
        }
    }

    /// <summary>The Star-Cistern.</summary>
    public sealed class CisternTests : ZoneSceneTests
    {
        protected override string Zone => "z05_cistern";
        protected override (string, float, float)[] Spots => new[]
        {
            ("stair", 30f, 80f), ("tunnel", 66f, 74f), ("hearers", 92f, 72f), ("gallery", 116f, 64f), ("cave", 34f, 54f), ("strongbox", 30f, 28f), ("phonograph", 68f, 22f),
            ("caverns", 120f, 44f), ("south", 150f, 14f), ("door", 196f, 24f), ("arena", 198f, 40f),
        };

        private TideBishopBehaviour Bishop => _game.Session.TideBishop;

        private IEnumerator Alive(int frames)
        {
            for (int i = 0; i < frames; i++) { _game.Session.Player.Life.Fill(); _game.Session.Player.SanitySystem.Restore(100); yield return null; }
        }

        private IEnumerator Enter()
        {
            foreach (AiAgent a in _game.Session.Director.Agents.ToList()) if (!(a.Behaviour is EncounterBehaviour)) a.Despawn("test");
            _game.PlayerBody.Warp(new Vector3(198, 0, 35));
            yield return Alive(5);
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator TheBishopSpeaksThenFightsInRisingWaterAndTheStairEndsTheAct()
        {
            yield return SkipTalk();
            Begin("quest_m05_the_tide_bishop");
            yield return Reload();
            yield return Enter();
            Assert.IsNotNull(_game.Screens.Find<DialogueScreen>(), "he does not speak");
            Assert.IsNull(_game.Session.Boss);
            yield return Capture("z05_prefight");
            yield return SkipTalk();
            yield return Alive(30);
            AiAgent boss = _game.Session.Boss;
            Assert.IsNotNull(boss, "the fight did not start");
            Assert.IsTrue(_game.Zone.Parts("door").Single().gameObject.activeSelf, "the door is open");
            _game.PlayerBody.Warp(new Vector3(198, 0, 42));
            yield return Alive(60);
            yield return Capture("z05_fight");

            // Knee-deep.
            boss.Monster.ApplyDamage(new DrownedStar.Core.Combat.DamageResult { LifeLost = boss.Monster.Life.Max * 0.26 });
            for (int i = 0; i < 3000 && _game.Session.WaterDepth < 0.59; i++) yield return Alive(1);
            Assert.AreEqual(0.6, _game.Session.WaterDepth, 0.02);
            yield return Capture("z05_knee_deep");
            Assert.IsTrue(_game.Session.InArenaWater);
            // Onto the dais: dry, and higher.
            _game.PlayerBody.Warp(new Vector3(198, 0.4f, 47.5f));
            yield return Alive(20);
            Assert.IsFalse(_game.Session.InArenaWater);
            Assert.Greater(_game.PlayerBody.transform.position.y, 0.2f, "the dais does not carry the player");
            yield return Capture("z05_dais");
            foreach (AiAgent a in _game.Session.Director.Agents.ToList())
                if (a.Options.Tag == null && a != boss) Assert.Less(Vector3.Distance(new Vector3((float)a.Position.X, 0, (float)a.Position.Z), new Vector3(202, 0, 52)), 30, a.Profile.Enemy.Id + " outside the arena");

            // A brazier can be lit (they burn from the start only when he lights them).
            Interactable use = _game.Zone.Interactables.First(i => i.Kind == InteractKind.Brazier && i.Id == "0");
            _game.PlayerBody.Warp(use.transform.position + Vector3.left * 1.8f);
            yield return Alive(5);
            Assert.IsFalse(use.Idle, "it burns already");
            for (int i = 0; i < 4000 && !Bishop.Braziers[0].Lit; i++) { if (i % 800 == 0) _game.Use(use); yield return Alive(1); }
            Assert.IsTrue(Bishop.Braziers[0].Lit, "the brazier did not light");
            Assert.Less(Vector3.Distance(use.transform.position, new Vector3(Bishop.Braziers[0].Position.X, 0, Bishop.Braziers[0].Position.Z)), 0.1f);
            yield return Capture("z05_brazier");

            // The kill, by a Rite's own way of killing.
            for (int i = 0; i < 6000 && _game.Session.Boss != null; i++)
            {
                if (!boss.Monster.Invulnerable && boss.Monster.Life.Current > 5) boss.Monster.Life.Set(5);
                if (!boss.Monster.Invulnerable) _game.Session.Combat.Ailments.Apply(_game.Session.Player, boss.Monster, DrownedStar.Core.Entities.AilmentType.Burn, 500, 4);
                yield return Alive(1);
            }
            Assert.IsFalse(boss.Monster.IsAlive, "he does not die");
            yield return Alive(10);
            Assert.IsTrue(_game.Session.EndingDue);
            Assert.IsFalse(_game.Zone.Parts("door").Single().gameObject.activeSelf, "the door stays shut");
            Assert.IsTrue(_game.Zone.Parts("escape").All(p => p.gameObject.activeSelf), "no lamps");
            _game.PlayerBody.Warp(new Vector3(198, 0, 24));
            yield return Frames(300);
            yield return Capture("z05_escape");
            Assert.IsTrue(_game.Session.Player.IsAlive);
            for (int i = 0; i < 20 && _game.Screens.OpenCount > 0; i++) { _game.Screens.CloseAll(); while (_game.Session.PendingRewards.Count > 0) _game.Session.ChooseReward(_game.Session.PendingRewards[0].Options[0].InstanceId); yield return null; }
            _game.PlayerBody.Warp(new Vector3(30, 0, 80));
            yield return Frames(10);
            Assert.IsNotNull(_game.Screens.Find<DialogueScreen>(), "no last scene");
            yield return Capture("z05_ending");
            yield return SkipTalk();
            yield return Frames(20);
            _game = Object.FindFirstObjectByType<GameBootstrap>();
            Assert.AreEqual("z00_marrow_harbor", _game.Session.World.CurrentZone);
            Assert.IsTrue(_game.Session.Quests.HasFlag("flag_act1_complete"));
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator ThePhonographSpeaks()
        {
            yield return SkipTalk();
            Begin("quest_m05_the_tide_bishop");
            yield return Reload();
            foreach (AiAgent a in _game.Session.Director.Agents.ToList()) if (!(a.Behaviour is EncounterBehaviour)) a.Despawn("test");
            Interactable voice = Thing(InteractKind.Npc, "npc_edmund_whitcombe");
            _game.PlayerBody.Warp(voice.transform.position + Vector3.left * 2);
            yield return Frames(20);
            Assert.AreEqual("Listen to the phonograph", voice.Prompt(_game.Session.Db));
            _game.Use(voice);
            yield return SkipTalk();
            Assert.IsTrue(_game.Session.Quests.IsObjectiveComplete("obj_m05_cylinder"));
        }
    }

    public sealed class HollowFieldsTests : ZoneSceneTests
    {
        protected override string Zone => "z03_hollow_fields";
        protected override (string, float, float)[] Spots => new[]
        {
            ("arrival", 42f, 102f), ("lane", 28f, 90f), ("barn", 82f, 70f), ("camp", 94f, 72f), ("tent", 138f, 14f), ("pasture", 84f, 36f), ("farmhouse", 200f, 72f),
            ("nursery", 210f, 72f), ("gate", 236f, 86f), ("orchard", 252f, 66f), ("well", 254f, 40f),
        };

        [UnityTest, Timeout(600000)]
        public IEnumerator JonasFightsAtTheWellAndADrumBurnsHim()
        {
            yield return SkipTalk();
            foreach (AiAgent a in _game.Session.Director.Agents.ToList()) if (!(a.Behaviour is EncounterBehaviour)) a.Despawn("test");
            Assert.AreEqual(4, _game.Zone.Drums.Count);
            _game.PlayerBody.Warp(new Vector3(262, 0, 36));
            yield return Frames(60);
            AiAgent boss = _game.Session.Boss;
            Assert.IsNotNull(boss, "the fight did not start");
            yield return Capture("z03_jonas");
            // The second half of the fight: he climbs the well and the ground goes grey.
            boss.Monster.ApplyDamage(new DrownedStar.Core.Combat.DamageResult { LifeLost = boss.Monster.Life.Max * 0.5 });
            for (int i = 0; i < 1500 && _game.Session.Hazards.All(h => h.Id != "grey_patch"); i++)
            {
                _game.Session.Player.Life.Fill();
                yield return null;
            }
            Assert.IsTrue(_game.Session.Hazards.Any(h => h.Id == "grey_patch"), "no grey patch");
            yield return Capture("z03_grey_patch");
            ArenaPoint drum = _game.Zone.Drums[0];
            var at = new DrownedStar.Core.Entities.Position3(drum.transform.position.x, 0, drum.transform.position.z);
            _game.Session.HitBreakables(at, at, 0);
            yield return Frames(3);
            Assert.IsFalse(drum.gameObject.activeSelf, "the drum still stands");
            yield return Capture("z03_drum");
        }
    }
}
