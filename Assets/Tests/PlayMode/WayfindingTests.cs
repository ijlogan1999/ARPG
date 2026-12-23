using System.Collections;
using System.Linq;
using DrownedStar.Core.AI;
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
    /// <summary>Walks where the arrow points, with the movement keys only.</summary>
    public abstract class WalkTest : PlaySceneTest
    {
        protected GuidePoint Goal => _game.Screens.Hud.Wayfinder.Goal;

        protected void Clear()
        {
            foreach (AiAgent a in _game.Session.Director.Agents.ToList()) a.Despawn("test");
        }

        protected static Vector3 At(GuidePoint p) => new Vector3((float)p.Position.X, 0, (float)p.Position.Z);

        // Holds the keys toward the goal of the arrow until it is in reach.
        protected IEnumerator FollowTheArrow(float reach, int seconds)
        {
            yield return Frames(20);
            Assert.IsNotNull(Goal, "no arrow");
            Vector3 target = At(Goal), start = _game.PlayerBody.transform.position;
            var path = new NavMeshPath();
            int frames = 0;
            while (Flat(_game.PlayerBody.transform.position - target).magnitude > reach)
            {
                Vector3 me = _game.PlayerBody.transform.position;
                if (++frames > seconds * 60) break;
                Assert.IsTrue(NavMesh.SamplePosition(me, out NavMeshHit from, 2, NavMesh.AllAreas), "off the ground at " + me);
                Assert.IsTrue(NavMesh.SamplePosition(target, out NavMeshHit to, 2.5f, NavMesh.AllAreas), "the goal is off the ground: " + target);
                NavMesh.CalculatePath(from.position, to.position, NavMesh.AllAreas, path);
                Vector3 next = path.corners.FirstOrDefault(c => Flat(c - me).magnitude > 0.6f);
                Send(next == default ? target - me : next - me, false);
                yield return null;
            }
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState());
            yield return Frames(3);
            Vector3 end = _game.PlayerBody.transform.position;
            Debug.Log("[Walk] " + start + " -> " + target + " in " + (frames / 60f).ToString("0.0") + " s, ended at " + end);
            Assert.LessOrEqual(Flat(end - target).magnitude, reach + 0.5f, "stuck at " + end + " on the way to " + target);
        }

        protected IEnumerator Press(Key key)
        {
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(key));
            yield return Frames(2);
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState());
            yield return Frames(2);
        }

        protected void Finish(string quest, string before = null)
        {
            _game.Session.Quests.TryStart(quest);
            foreach (var o in _game.Session.Db.Quests.Get(quest).Objectives)
            {
                if (o.Id == before) return;
                _game.Session.Quests.CompleteObjective(o.Id);
            }
            _game.Session.Quests.TryTurnIn(quest);
            while (_game.Session.PendingRewards.Count > 0) _game.Session.ChooseReward(_game.Session.PendingRewards[0].Options[0].InstanceId);
        }
    }

    /// <summary>From the first waystone into town and to Mrs. Rook: where Ian got lost.</summary>
    public sealed class WayIntoTownTests : WalkTest
    {
        protected override string SceneName => ZoneRuntime.ScenePath("z01_rail_cut");
        protected override GameLaunch Start => new GameLaunch { ClassId = "occult_scholar", Name = "Test", FixedSeed = true };

        [UnityTest, Timeout(600000)]
        public IEnumerator TheArrowLeadsFromTheWaystoneToMrsRook()
        {
            yield return SkipTalk();
            Clear();
            Finish("quest_m01_dead_mans_letter", "obj_m01_follow_lanterns");
            _game.PlayerBody.Warp(new Vector3(246, 0, 46));
            yield return Frames(90);
            Assert.AreEqual("Town road, down to the marsh", Goal.Via);
            yield return Capture("way_waystone");
            yield return FollowTheArrow(2, 20);
            yield return Capture("way_exit");
            yield return Press(Key.G);
            yield return Frames(30);
            _game = Object.FindFirstObjectByType<GameBootstrap>();
            Use(_game.Screens);
            Assert.AreEqual("z01b_tide_marsh", _game.Session.World.CurrentZone, "[G] at the end of the road did nothing");
            yield return SkipTalk();
            Clear();
            yield return FollowTheArrow(4, 60); // the ferryman's hut
            yield return Frames(10);
            Assert.AreEqual("obj_m01_lantern_bearer", Goal.ObjectiveId);
            yield return FollowTheArrow(2.4f, 60);
            yield return Press(Key.G);
            yield return Frames(10);
            Assert.IsNotNull(_game.Screens.Find<DialogueScreen>(), "[G] beside the ferryman did nothing");
            yield return SkipTalk();
            yield return Frames(20);
            Assert.AreEqual("Boardwalk into town", Goal.Via);
            yield return FollowTheArrow(2, 60);
            yield return Capture("way_marsh_end");
            yield return Press(Key.G);
            yield return Frames(30);
            _game = Object.FindFirstObjectByType<GameBootstrap>();
            Use(_game.Screens);
            Assert.AreEqual("z00_marrow_harbor", _game.Session.World.CurrentZone, "[G] at the end of the boards did nothing");
            yield return SkipTalk();
            yield return Frames(60);
            Assert.AreEqual("obj_m01_speak_rook", Goal.ObjectiveId);
            yield return Capture("way_town");
            yield return FollowTheArrow(2.4f, 60);
            yield return Capture("way_rook");
            yield return Press(Key.G);
            yield return Frames(10);
            Assert.IsNotNull(_game.Screens.Find<DialogueScreen>(), "[G] beside Mrs. Rook did nothing");
            yield return SkipTalk();

            // The map, and the setting that hides the arrow.
            _game.PlayerBody.Warp(new Vector3(110, 0, 66));
            yield return Frames(30);
            yield return Press(Key.M);
            yield return Frames(20);
            Assert.IsNotNull(_game.Screens.Find<AreaMapScreen>());
            yield return Capture("way_map_town");
            yield return Press(Key.M);
            Assert.IsNull(_game.Screens.Find<AreaMapScreen>());

            _game.Screens.Settings.Accessibility.ObjectiveArrow = false;
            yield return Frames(3);
            Assert.AreEqual(DisplayStyle.None, Root.Q("goal").resolvedStyle.display, "the setting does not hide the arrow");
            _game.Screens.Settings.Accessibility.ObjectiveArrow = true;
        }
    }

    /// <summary>From the town's waystone to the hotel.</summary>
    public sealed class WayToTheHotelTests : WalkTest
    {
        protected override string SceneName => ZoneRuntime.ScenePath("z00_marrow_harbor");
        protected override GameLaunch Start => new GameLaunch { ClassId = "gunfighter", Name = "Test", Level = 3, FixedSeed = true };

        [UnityTest, Timeout(600000)]
        public IEnumerator TheArrowLeadsFromTheWaystoneToTheHotel()
        {
            yield return SkipTalk();
            Finish("quest_m01_dead_mans_letter", "obj_m01_speak_rook");
            _game.PlayerBody.Warp(new Vector3(110, 0, 66));
            yield return FollowTheArrow(2.4f, 60);
            Interactable shut = _game.Zone.Interactables.First(i => i.Kind == InteractKind.Exit && i.Id == "z03_hollow_fields");
            _game.PlayerBody.Warp(shut.transform.position);
            yield return Frames(60);
            StringAssert.Contains("Closed until", _game.WhyClosed(shut));
            yield return Capture("way_closed");
        }
    }

    /// <summary>From the first waystone of the wharf to the Harbourmaster's Office.</summary>
    public sealed class WayThroughTheWharfTests : WalkTest
    {
        protected override string SceneName => ZoneRuntime.ScenePath("z02_saltworks");
        protected override GameLaunch Start => new GameLaunch { ClassId = "zealot", Name = "Test", Level = 5, FixedSeed = true };

        [UnityTest, Timeout(600000)]
        public IEnumerator TheArrowLeadsToTheHarbourmastersOffice()
        {
            yield return SkipTalk();
            Clear();
            Finish("quest_m01_dead_mans_letter");
            Finish("quest_m02_salt_and_silence", "obj_m02_light_haven");
            _game.PlayerBody.Warp(new Vector3(30, 0, 94));
            yield return Frames(60);
            Assert.AreEqual("obj_m02_light_haven", Goal.ObjectiveId);
            yield return Capture("way_wharf");
            yield return FollowTheArrow(2.4f, 120);
            yield return Press(Key.M);
            yield return Frames(20);
            yield return Capture("way_map_wharf");
        }
    }
}
