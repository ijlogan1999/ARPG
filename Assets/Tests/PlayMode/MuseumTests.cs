using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Session;
using DrownedStar.Game;
using DrownedStar.Game.UI;
using DrownedStar.Game.World;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.TestTools;
using UnityEngine.UIElements;

namespace DrownedStar.Tests
{
    /// <summary>The opening from the front door to the curator, as every class.</summary>
    [TestFixture("occult_scholar"), TestFixture("gunfighter"), TestFixture("zealot")]
    public sealed class MuseumOpeningTests : PlaySceneTest
    {
        private readonly string _class;
        public MuseumOpeningTests(string classId) => _class = classId;
        protected override string SceneName => ZoneRuntime.ScenePath(GameSession.RuinZone);
        protected override GameLaunch Start => new GameLaunch { ClassId = _class, Name = "Test", FixedSeed = true };

        private GameSession S => _game.Session;
        private bool Shown(string name) => Root.Q(name) != null && Root.Q(name).resolvedStyle.display != DisplayStyle.None;

        private IEnumerator Reload()
        {
            _game.SaveNow();
            var launch = new GameLaunch { ClassId = _class, Name = "Test", FixedSeed = true, Save = S.Save() };
            _game.Play(launch);
            yield return Frames(20);
            Refresh();
        }

        private void Refresh()
        {
            _game = Object.FindFirstObjectByType<GameBootstrap>();
            Use(_game.Screens);
            _panel.clearColor = false;
        }

        [UnityTest, Timeout(900000)]
        public IEnumerator FromTheDoorToTheCurator()
        {
            Assert.IsNotNull(_game.Screens.Find<DialogueScreen>(), "the story begins with the narrator");
            yield return Capture("museum_intro_" + _class);
            yield return SkipTalk();
            Assert.AreEqual(GameSession.RuinZone, S.World.CurrentZone);
            Assert.IsFalse(S.HasMagic);
            Assert.IsNull(S.Skills.MainHand);
            foreach (AiAgent a in S.Director.Agents.ToList()) a.Despawn("test");

            yield return Frames(5);
            StringAssert.Contains("to walk", _game.Screens.Hud.Hint);

            // The watchman, and what he drops.
            Interactable man = _game.Zone.Dying;
            Assert.IsNotNull(man);
            _game.PlayerBody.Warp(man.transform.position + Vector3.left * 2);
            yield return Frames(60);
            yield return Capture("museum_watchman_" + _class);
            _game.Use(man);
            yield return Frames(20);
            Assert.IsNotNull(_game.Screens.Find<DialogueScreen>(), "he says something");
            yield return SkipTalk();
            yield return Frames(20);
            Assert.AreEqual(1, _game.GroundLoot.Count, "one weapon lies on the floor");
            Assert.IsTrue(man.Idle);
            // Someone who quits here finds the weapon again.
            yield return Reload();
            yield return SkipTalk();
            Assert.IsFalse(S.HasMagic);
            Assert.AreEqual(1, _game.GroundLoot.Count, "the weapon still waits after loading");
            foreach (AiAgent a in S.Director.Agents.ToList()) a.Despawn("test");
            _game.PlayerBody.Warp(_game.GroundLoot[0].transform.position);
            yield return Frames(20);
            Assert.IsTrue(_game.PickUpNearest());
            yield return Frames(10);
            Assert.IsNotNull(S.Skills.MainHand, "the weapon is in the hand");
            StringAssert.Contains("attacks towards the mouse", _game.Screens.Hud.Hint);
            Assert.AreEqual(RarityIds.Common, S.Items.Equipment.Get(EquipmentSlot.MainHand).Rarity);
            Assert.AreEqual(QuestState.Active, S.Quests.GetState(GameSession.OpeningQuest));

            // The weapon works; the keys for what is still to come do nothing.
            Send(Vector3.zero, true, _game.PlayerBody.transform.position + new Vector3(5, 1, 5));
            int shots = 0;
            void Count(DrownedStar.Core.Skills.SkillActivation _) => shots++;
            _game.Actions.Committed += Count;
            yield return Frames(90);
            _game.Actions.Committed -= Count;
            Assert.Greater(shots, 0, "the basic attack");
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(Key.K));
            yield return Frames(3);
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(Key.P));
            yield return Frames(3);
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState());
            yield return Frames(3);
            Assert.IsNull(_game.Screens.Find<RiteScreen>());
            Assert.IsNull(_game.Screens.Find<ConstellationScreen>());
            yield return Capture("museum_armed_" + _class);

            // Up to the broken stair: from there the way leads to the back one.
            _game.PlayerBody.Warp(new Vector3(66, 0, 41));
            yield return Frames(60);
            Assert.IsTrue(S.Quests.IsObjectiveComplete("obj_m00_stair"));
            yield return Capture("museum_stair_" + _class);

            // Upstairs, to the stone.
            _game.Use(_game.Zone.Interactables.First(i => i.Kind == InteractKind.Stairs));
            yield return Frames(30);
            Assert.Greater(_game.PlayerBody.transform.position.z, 380);
            Interactable stone = _game.Zone.Interactables.Single(i => i.Kind == InteractKind.Artifact);
            NavMesh.SamplePosition(stone.transform.position + new Vector3(-1.5f, 0, -1.5f), out NavMeshHit near, 3, NavMesh.AllAreas);
            _game.PlayerBody.Warp(near.position);
            yield return Frames(90);
            Assert.IsFalse(stone.Idle);
            yield return Capture("museum_stone_" + _class);
            Vector3 stood = _game.PlayerBody.transform.position;
            _game.Screens.Settings.Accessibility.ReduceFlashing = _class == "zealot"; // the gentle version of the light
            _game.Use(stone);
            Assert.IsTrue(S.HasMagic);
            Assert.IsTrue(_game.IsAwakening);
            yield return Frames(75);
            yield return Capture("museum_flip1_" + _class);
            yield return Frames(35);
            yield return Capture("museum_flip2_" + _class);
            for (int i = 0; i < 900 && (_game == null || S.World.CurrentZone != GameSession.MuseumZone || _game.Zone?.Zone.Id != GameSession.MuseumZone); i++)
            {
                yield return null;
                _game = Object.FindFirstObjectByType<GameBootstrap>();
            }
            Refresh();
            Assert.AreEqual(GameSession.MuseumZone, _game.Zone.Zone.Id);
            Assert.Less(Vector3.Distance(stood, _game.PlayerBody.transform.position), 0.6f, "the player stands where they stood");
            yield return Frames(20);
            yield return Capture("museum_flip3_" + _class);
            for (int i = 0; i < 300 && _game.IsAwakening; i++) yield return null;
            Assert.IsFalse(_game.IsAwakening);
            Assert.IsNotNull(_game.Screens.Find<DialogueScreen>(), "the character says something");
            yield return SkipTalk();
            yield return Frames(3);
            StringAssert.Contains("first Rite", _game.Screens.Hud.Hint);
            yield return Capture("museum_after_" + _class);
            Assert.IsNotNull(S.Skills.Panel.RiteItemAt(S.Skills.Panel.SlotOf(S.Db.Classes.Get(_class).StartingRite)));
            Assert.IsEmpty(S.Director.Agents);
            Assert.IsEmpty(S.Hazards);

            // A game loaded here goes on in the whole museum.
            yield return Reload();
            Assert.AreEqual(GameSession.MuseumZone, _game.Zone.Zone.Id);
            Assert.IsTrue(S.HasMagic);

            // Down to the curator: she closes this matter and opens the next.
            Interactable curator = _game.Zone.Interactables.Single(i => i.Id == "npc_constance_wainwright");
            NavMesh.SamplePosition(curator.transform.position + new Vector3(-1.5f, 0, -1), out near, 3, NavMesh.AllAreas);
            _game.PlayerBody.Warp(near.position);
            yield return Frames(60);
            _game.Use(curator);
            yield return Frames(200);
            yield return Capture("museum_curator_" + _class);
            yield return SkipTalk();
            Assert.AreEqual(QuestState.Complete, S.Quests.GetState(GameSession.OpeningQuest));
            Assert.AreEqual(QuestState.Active, S.Quests.GetState("quest_m01_dead_mans_letter"));
            Assert.IsTrue(S.Quests.HasFlag(GameSession.LetterFlag));

            Assert.IsNull(_game.Screens.Hud.Hint, "the opening is over");

            // The shop, then the train.
            Interactable shop = _game.Zone.Interactables.Single(i => i.Id == "npc_silas_penhallow");
            _game.Use(shop);
            yield return Frames(5);
            yield return SkipTalk();
            yield return Frames(5);
            Assert.IsNotNull(_game.Screens.Find<VendorScreen>(), "Penhallow sells");
            _game.Screens.CloseAll();
            Interactable train = _game.Zone.Interactables.Single(i => i.Kind == InteractKind.Exit);
            Assert.IsNull(_game.WhyClosed(train));
            _game.Use(train);
            yield return Frames(40);
            Refresh();
            Assert.AreEqual("z01_rail_cut", S.World.CurrentZone);
            Assert.IsNotNull(_game.Screens.Find<DialogueScreen>(), "the letter is read on the train");
        }
    }

    /// <summary>The ruined museum.</summary>
    public sealed class MuseumRuinTests : ZoneSceneTests
    {
        protected override string Zone => GameSession.RuinZone;
        protected override GameLaunch Start => new GameLaunch { ClassId = "gunfighter", Name = "Test", FixedSeed = true };
        protected override (string, float, float)[] Spots => new[]
        {
            ("door", 66f, 12f), ("hall", 68f, 28f), ("stair", 68f, 38f), ("antiquities", 22f, 34f), ("burial", 24f, 66f), ("corridor", 72f, 70f), ("whale", 108f, 50f), ("service", 112f, 26f),
            ("landing", 104f, 432f), ("gallery", 72f, 450f), ("reading", 66f, 428f), ("keeper", 22f, 450f), ("research", 22f, 412f),
        };
    }

    /// <summary>The whole museum, home base of the act.</summary>
    public sealed class MuseumHomeTests : ZoneSceneTests
    {
        protected override string Zone => GameSession.MuseumZone;

        [UnityTest, Timeout(300000)]
        public IEnumerator SomeoneWhoLoadsHereStandsOnTheFloor()
        {
            yield return SkipTalk();
            yield return Frames(30);
            Vector3 at = _game.PlayerBody.transform.position;
            Assert.Less(at.y, 0.3f, "not on the case of the stone");
            Assert.Greater(Vector3.Distance(at, new Vector3(22, at.y, 414)), 1.5f);
        }

        protected override (string, float, float)[] Spots => new[]
        {
            ("door", 66f, 12f), ("hall", 68f, 28f), ("shop", 80f, 30f), ("antiquities", 22f, 34f), ("burial", 24f, 66f), ("corridor", 72f, 70f), ("whale", 108f, 50f), ("service", 112f, 26f),
            ("landing", 104f, 432f), ("gallery", 72f, 450f), ("reading", 66f, 428f), ("keeper", 22f, 450f), ("research", 22f, 412f),
        };
    }
}
