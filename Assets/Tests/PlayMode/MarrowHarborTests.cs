using System.Collections;
using System.Collections.Generic;
using DrownedStar.Core.Quests;
using DrownedStar.Game;
using DrownedStar.Game.UI;
using DrownedStar.Game.World;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.TestTools;
using UnityEngine.UIElements;

namespace DrownedStar.Tests
{
    /// <summary>The town: everybody can be reached, the first quest pays out, and the pictures show it.</summary>
    public sealed class MarrowHarborTests : PlaySceneTest
    {
        protected override string SceneName => ZoneRuntime.ScenePath("z00_marrow_harbor");
        protected override GameLaunch Start => new GameLaunch { ClassId = "gunfighter", Name = "Test", FixedSeed = true };

        [UnityTest, Timeout(600000)]
        public IEnumerator EverybodyCanBeReached()
        {
            yield return SkipTalk();
            Vector3 from = _game.PlayerBody.transform.position;
            var path = new NavMeshPath();
            var unreachable = new List<string>();
            foreach (Interactable i in _game.Zone.Interactables)
                if (!NavMesh.SamplePosition(i.transform.position, out NavMeshHit hit, i.Range, NavMesh.AllAreas) || !NavMesh.CalculatePath(from, hit.position, NavMesh.AllAreas, path)
                    || path.status != NavMeshPathStatus.PathComplete) unreachable.Add(i.name);
            Assert.Greater(_game.Zone.Interactables.Count, 12);
            Assert.IsEmpty(unreachable, string.Join("; ", unreachable));
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator RewardsAreChosenOnAScreen()
        {
            yield return SkipTalk();
            foreach (string quest in new[] { "quest_m01_dead_mans_letter", "quest_m02_salt_and_silence" })
            {
                _game.Session.Quests.TryStart(quest);
                foreach (var o in _game.Session.Db.Quests.Get(quest).Objectives) _game.Session.Quests.CompleteObjective(o.Id);
                _game.Session.Quests.TryTurnIn(quest);
                Assert.AreEqual(QuestState.Complete, _game.Session.Quests.GetState(quest));
            }
            yield return Frames(10);
            Assert.IsNotNull(_game.Screens.Find<RewardScreen>());
            yield return Capture("z00_reward");
            for (int i = 0; i < 5 && _game.Session.PendingRewards.Count > 0; i++)
            {
                yield return Click(_game.Screens.Find<RewardScreen>().Root.Q("take-" + _game.Session.PendingRewards[0].Options[0].InstanceId));
                yield return Frames(5);
            }
            Assert.IsNull(_game.Screens.Find<RewardScreen>());
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator Pictures()
        {
            yield return SkipTalk();
            foreach ((string name, float x, float z) in new[] { ("arrival", 6f, 66f), ("station", 38f, 66f), ("square", 106f, 64f), ("street", 146f, 66f), ("hotel", 66f, 40f), ("desk", 44f, 40f),
                ("shop", 146f, 46f), ("quay", 100f, 28f), ("wharf", 176f, 20f) })
            {
                Assert.IsTrue(NavMesh.SamplePosition(new Vector3(x, 0, z), out NavMeshHit hit, 4, NavMesh.AllAreas), name);
                _game.PlayerBody.Warp(hit.position);
                yield return Frames(90);
                yield return Capture("z00_" + name);
            }
        }
    }
}
