using System.Collections;
using System.IO;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Items;
using DrownedStar.Core.Rng;
using DrownedStar.Game;
using DrownedStar.Game.UI;
using DrownedStar.Game.World;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.TestTools;
using UnityEngine.UIElements;

namespace DrownedStar.Tests
{
    /// <summary>Rat nests can be closed with real punches and shots, in every zone that has one.</summary>
    [TestFixture("z01_rail_cut", 1), TestFixture("z02_saltworks", 4), TestFixture("z04_st_brine", 11)]
    public sealed class RatNestTests : PlaySceneTest
    {
        private readonly string _zone;
        private readonly int _level;

        public RatNestTests(string zone, int level) { _zone = zone; _level = level; }

        protected override string SceneName => ZoneRuntime.ScenePath(_zone);
        protected override GameLaunch Start => new GameLaunch { ClassId = "gunfighter", Name = "Test", Level = _level, FixedSeed = true };

        [UnityTest, Timeout(600000)]
        public IEnumerator ShotsCloseTheNest()
        {
            yield return SkipTalk();
            var session = _game.Session;
            Assert.IsNotEmpty(_game.Zone.Cracks, "no nest in " + _zone);
            int nests = _game.Zone.Cracks.Count;
            (Transform hole, AiPack pack) = _game.Zone.Cracks[0];
            foreach (AiAgent a in session.Director.Agents.ToList()) if (a.Pack != pack) a.Despawn("test");
            Vector3 at = hole.position, stand = at + hole.forward * 5;
            if (UnityEngine.AI.NavMesh.SamplePosition(stand, out var ground, 3, UnityEngine.AI.NavMesh.AllAreas)) stand = ground.position;
            _game.PlayerBody.Warp(stand);
            int all = pack.Members.Count;
            yield return Frames(20);
            yield return Capture("nest_" + _zone.Substring(0, 3));
            int inside = pack.InCrack;
            for (int i = 0; i < 60 * 20 && !pack.SpawnerDestroyed; i++)
            {
                session.Player.Life.Fill();
                Send(Vector3.zero, true, at);
                yield return null;
            }
            Send(Vector3.zero, false);
            Debug.Log("[Nest] " + _zone + ": " + all + " rats, inside when seen " + inside + ", came out " + pack.Members.Count(m => !m.IsDespawned));
            Assert.IsTrue(pack.SpawnerDestroyed, "the nest still stands");
            yield return Frames(4);
            Assert.AreEqual(nests - 1, _game.Zone.Cracks.Count);
            Assert.IsTrue(hole == null, "the hole is still seen");
            Assert.Greater(_game.Audio.Player.Played["sfx_rats_crack_destroyed"], 0);
            yield return Capture("nest_closed_" + _zone.Substring(0, 3));
        }
    }

    /// <summary>The keys that did nothing, the sounds that were missing and how special monsters look (test level).</summary>
    public sealed class FinishTests : PlaySceneTest
    {
        protected override GameLaunch Start => new GameLaunch { ClassId = "gunfighter", Name = "Test", Level = 6, FixedSeed = true };

        private int Times(string id) => _game.Audio.Player.Played.TryGetValue(id, out int n) ? n : 0;

        private IEnumerator Press(params Key[] keys)
        {
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(keys));
            yield return Frames(2);
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState());
            yield return Frames(2);
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator LogPictureAndHiddenDisplay()
        {
            Hud hud = _game.Screens.Hud;
            yield return Press(Key.L);
            Assert.IsTrue(hud.Log.IsShown());
            AiAgent prey = _game.Session.Director.Agents.First(a => a.Profile.Enemy.Id == "enemy_tidebound_dockhand");
            for (int i = 0; i < 60 * 15 && hud.Log.childCount < 10; i++)
            {
                _game.Session.Player.Life.Fill();
                var at = new Vector3((float)prey.Position.X, 0, (float)prey.Position.Z);
                Vector3 me = _game.PlayerBody.transform.position;
                if (!prey.Monster.IsAlive) prey = _game.Session.Director.Agents.First(a => a.Monster.IsAlive);
                Send((at - me).magnitude > 6 ? at - me : Vector3.zero, (at - me).magnitude < 9, at);
                yield return null;
            }
            Send(Vector3.zero, false);
            Assert.GreaterOrEqual(hud.Log.childCount, 10);
            yield return Capture("combat_log");
            yield return Press(Key.L);
            Assert.IsFalse(hud.Log.IsShown());

            Assert.AreEqual(2, _game.Screens.Input.KeyName("toggle_hud").Split('+').Length, _game.Screens.Input.KeyName("toggle_hud"));
            VisualElement orbs = Root.Q("skill-0");
            Assert.IsTrue(Seen(orbs));
            yield return Press(Key.H);
            Assert.IsTrue(Seen(orbs), "H alone does nothing");
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(Key.LeftCtrl));
            yield return Frames(2);
            yield return Press(Key.LeftCtrl, Key.H);
            Assert.IsFalse(Seen(orbs));
            yield return Capture("hidden_display");
            InputSystem.QueueStateEvent(_keyboard, new KeyboardState(Key.LeftCtrl));
            yield return Frames(2);
            yield return Press(Key.LeftCtrl, Key.H);
            Assert.IsTrue(Seen(orbs));

            yield return Press(Key.F12);
            StringAssert.StartsWith(GameFiles.FolderOverride.Replace('\\', '/'), _game.Screens.LastPicture.Replace('\\', '/'));
        }

        private static bool Seen(VisualElement v)
        {
            for (; v != null; v = v.parent) if (v.resolvedStyle.display == DisplayStyle.None) return false;
            return true;
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator ReloadOnTheMoveAndUniqueLootAreHeard()
        {
            var session = _game.Session;
            foreach (AiAgent a in session.Director.Agents.ToList()) a.Despawn("test");
            Vector3 aim = _game.PlayerBody.transform.position + Vector3.right * 6;
            for (int i = 0; i < 200 && session.Skills.Chambers.Rounds >= session.Skills.Chambers.Capacity - 1; i++) { Send(Vector3.zero, true, aim); yield return null; }
            Send(Vector3.zero, false);
            yield return Frames(40);
            Assert.AreEqual(0, Times("sfx_reload_perfect"));
            yield return Press(Key.Space);
            Assert.AreEqual(1, Times("sfx_reload_perfect"));

            yield return Frames(60); // the roll ends
            ItemInstance unique = session.Loot.Generator.CreateUnique(session.Db.UniquesData.Uniques[0].Id, 10, new Pcg32(3, 3));
            Vector3 me = _game.PlayerBody.transform.position;
            session.Bus.Publish(new OnItemDropped(unique, new Position3(me.x + 1, 0, me.z + 1), "test"));
            yield return Frames(30);
            Assert.AreEqual(1, Times("sfx_loot_beam_unique"));
            yield return Press(Key.G);
            yield return Frames(20);
            Assert.IsEmpty(_game.GroundLoot);
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator SpecialMonstersStandOut()
        {
            var session = _game.Session;
            foreach (AiAgent a in session.Director.Agents.ToList()) a.Despawn("test");
            Vector3 me = _game.PlayerBody.transform.position;
            var ranks = new[] { MonsterRarity.Normal, MonsterRarity.Magic, MonsterRarity.Rare, MonsterRarity.Unique };
            string[] who = { "enemy_tidebound_dockhand", "enemy_gill_gutter" };
            for (int row = 0; row < who.Length; row++)
                for (int i = 0; i < ranks.Length; i++)
                    session.Director.Spawn(who[row], 5, ranks[i], new Position3(me.x + 2.2f * (i - 1.5f) + 2.5f * row, 0, me.z + 2.2f * (1.5f - i) + 2.5f * row + 1));
            yield return Frames(2);
            foreach (var e in _game.Enemies)
            {
                int twins = e.Value.GetComponentsInChildren<SkinnedMeshRenderer>().Count(r => r.name == "Edge light");
                Assert.AreEqual(e.Key.Monster.Rarity != MonsterRarity.Normal, twins > 0, e.Key.Monster.Rarity.ToString());
                e.Value.Freeze(10);
            }
            for (int i = 0; i < 12; i++) { session.Player.Life.Fill(); yield return null; }
            yield return Capture("rarity_look");
        }
    }
}
