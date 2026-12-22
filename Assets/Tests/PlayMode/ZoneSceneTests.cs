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
}
