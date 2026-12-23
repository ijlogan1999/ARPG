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
    /// <summary>The first zone: a new game starts on the train, every place can be reached, and the pictures show it.</summary>
    public sealed class RailCutTests : PlaySceneTest
    {
        private const string Quest = "quest_m01_dead_mans_letter";
        protected override string SceneName => ZoneRuntime.ScenePath("z01_rail_cut");
        protected override GameLaunch Start => new GameLaunch { ClassId = "occult_scholar", Name = "Test", FixedSeed = true };

        [UnityTest, Timeout(600000)]
        public IEnumerator NewGameStartsOnTheTrain()
        {
            Assert.IsNotNull(_game.Screens.Find<DialogueScreen>(), "the letter is read first");
            yield return Capture("z01_intro");
            yield return SkipTalk();
            Assert.IsNull(_game.Screens.Find<DialogueScreen>());
            Assert.AreEqual("z01_rail_cut", _game.Session.World.CurrentZone);
            Assert.AreEqual(QuestState.Active, _game.Session.Quests.GetState(Quest));
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator MarshHandsOverTheKeyAndTheChestOpensOnce()
        {
            yield return SkipTalk();
            foreach (AiAgent a in _game.Session.Director.Agents.ToList()) a.Despawn("test");
            for (int i = 0; i < 3; i++) _game.Session.Quests.NotifyKilled("enemy_tidebound_dockhand"); // first survive the train
            Interactable marsh = _game.Zone.Interactables.Single(i => i.Id == "npc_hollis_marsh");
            _game.PlayerBody.Warp(marsh.transform.position + Vector3.left * 2);
            yield return Frames(30);
            _game.Use(marsh);
            yield return Frames(20);
            Assert.IsNotNull(_game.Screens.Find<DialogueScreen>());
            yield return Capture("z01_marsh_talks");
            yield return SkipTalk();
            Assert.IsTrue(_game.Session.Quests.HasFlag("flag_has_surgery_key"));

            Interactable chest = _game.Zone.Interactables.First(i => i.Kind == InteractKind.Chest);
            int before = _game.GroundLoot.Count;
            _game.Use(chest);
            yield return Frames(3);
            Assert.Greater(_game.GroundLoot.Count, before);
            Assert.IsTrue(_game.Session.World.IsOpened(chest.Id));

            // Down the road to the marsh and over the boards into town: the character, the bag and the quest come along.
            int bag = _game.Session.Items.Inventory.Items.Count;
            _game.Use(_game.Zone.Interactables.Single(i => i.Kind == InteractKind.Exit));
            yield return Frames(30);
            _game = Object.FindFirstObjectByType<GameBootstrap>();
            Use(_game.Screens);
            Assert.AreEqual("z01b_tide_marsh", _game.Session.World.CurrentZone);
            Assert.AreEqual(bag, _game.Session.Items.Inventory.Items.Count);
            yield return SkipTalk();
            foreach (AiAgent a in _game.Session.Director.Agents.ToList()) a.Despawn("test");
            _game.PlayerBody.Warp(new Vector3(162, 0.03f, 56)); // the ferryman's hut and the shoes
            yield return Frames(30);
            Assert.IsTrue(_game.Session.Quests.IsObjectiveComplete("obj_m01_follow_lanterns"), "the hut was not noticed");
            Interactable gage = _game.Zone.Interactables.Single(i => i.Id == "npc_enoch_gage");
            _game.PlayerBody.Warp(gage.transform.position + Vector3.back * 2);
            yield return Frames(30);
            _game.Use(gage);
            yield return Frames(20);
            yield return SkipTalk();
            Assert.IsTrue(_game.Session.Quests.HasFlag("flag_woke_gage"));
            _game.Use(_game.Zone.Interactables.Single(i => i.Kind == InteractKind.Exit && i.Id == "z00_marrow_harbor"));
            yield return Frames(30);
            _game = Object.FindFirstObjectByType<GameBootstrap>();
            Assert.AreEqual("z00_marrow_harbor", _game.Session.World.CurrentZone);
            Assert.AreEqual(bag, _game.Session.Items.Inventory.Items.Count);
            Interactable rook = _game.Zone.Interactables.Single(i => i.Id == "npc_delphine_rook");
            _game.PlayerBody.Warp(rook.transform.position + Vector3.back * 2);
            yield return Frames(20);
            _game.Use(rook);
            for (int i = 0; i < 80 && _game.Session.Quests.GetState(Quest) != QuestState.Complete; i++)
            {
                if (_game.Session.Dialogue.IsActive && _game.Session.Dialogue.Choices.Count > 0) _game.Session.Dialogue.Choose(0);
                else if (_game.Session.Dialogue.IsActive) _game.Session.Dialogue.Advance();
                yield return Frames(2);
            }
            Assert.AreEqual(QuestState.Complete, _game.Session.Quests.GetState(Quest));
            Assert.Greater(_game.Session.Items.Inventory.Items.Count, bag, "Mrs. Rook hands over a weapon");
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator EveryPlaceCanBeReached()
        {
            yield return SkipTalk();
            Vector3 from = _game.PlayerBody.transform.position;
            var path = new NavMeshPath();
            var unreachable = new List<string>();
            void Check(string what, Vector3 at, float reach)
            {
                bool ok = NavMesh.SamplePosition(at, out NavMeshHit hit, reach, NavMesh.AllAreas) && NavMesh.CalculatePath(from, hit.position, NavMesh.AllAreas, path)
                    && path.status == NavMeshPathStatus.PathComplete;
                if (!ok) unreachable.Add(what + " " + at);
            }
            foreach (Interactable i in _game.Zone.Interactables) Check(i.name, i.transform.position, i.Range);
            foreach (AiAgent a in _game.Session.Director.Agents) Check(a.Profile.Enemy.Id, new Vector3((float)a.Position.X, 0, (float)a.Position.Z), 2);
            Debug.Log("[Zone] interactables=" + _game.Zone.Interactables.Count + " monsters=" + _game.Session.Director.Agents.Count);
            Assert.IsEmpty(unreachable, string.Join("; ", unreachable));
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator Pictures()
        {
            yield return SkipTalk();
            _game.PlayerBody.Warp(new Vector3(56, 0, 58));
            yield return Frames(100);
            yield return Capture("z01_fight");
            foreach (AiAgent a in _game.Session.Director.Agents.ToList()) a.Despawn("picture");
            foreach ((string name, float x, float z) in new[] { ("start", 20f, 54f), ("train", 62f, 58f), ("between", 60f, 48f), ("marsh", 122f, 22f), ("wreck", 148f, 50f),
                ("gibbet", 146f, 67f), ("signalbox", 160f, 42f), ("crossing", 240f, 46f) })
            {
                Assert.IsTrue(NavMesh.SamplePosition(new Vector3(x, 0, z), out NavMeshHit hit, 4, NavMesh.AllAreas), name);
                _game.PlayerBody.Warp(hit.position);
                yield return Frames(90);
                yield return Capture("z01_" + name);
            }
            // Frame time at full HD with nothing held back.
            Time.captureDeltaTime = 0;
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = -1;
            _camera.targetTexture = _screen;
            yield return Frames(60);
            float t = Time.realtimeSinceStartup;
            yield return Frames(300);
            float ms = (Time.realtimeSinceStartup - t) / 300 * 1000;
            _camera.targetTexture = null;
            Debug.Log("[Zone] frame ms=" + ms.ToString("0.0") + " gpu=" + SystemInfo.graphicsDeviceName);
        }
    }
}
