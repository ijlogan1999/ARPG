using System.Collections;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Game;
using DrownedStar.Game.Audio;
using DrownedStar.Game.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace DrownedStar.Tests
{
    /// <summary>What is heard follows what happens (in the test level, with the volume at zero).</summary>
    public sealed class SoundTests : PlaySceneTest
    {
        protected override GameLaunch Start => new GameLaunch { ClassId = "gunfighter", Name = "Test", Level = 4, FixedSeed = true };

        private int Times(string id) => _game.Audio.Player.Played.TryGetValue(id, out int n) ? n : 0;

        [UnityTest, Timeout(300000)]
        public IEnumerator AFightIsHeard()
        {
            GameAudio audio = _game.Audio;
            Assert.AreEqual(1, Object.FindObjectsByType<AudioListener>(FindObjectsSortMode.None).Length);
            Assert.AreEqual(0, AudioListener.volume, "tests must be silent");
            Assert.Greater(Times(_game.Session.Db.SoundsData.Zones[0].Bed), 0, "a level without a zone sounds like the first one");
            AiAgent prey = _game.Session.Director.Agents.First(a => a.Profile.Enemy.Id == "enemy_tidebound_dockhand");
            float loudest = 0, most = 0;
            for (int i = 0; i < 60 * 40; i++)
            {
                Vector3 at = new Vector3((float)prey.Position.X, 0, (float)prey.Position.Z);
                Vector3 me = _game.PlayerBody.transform.position;
                if (!prey.Monster.IsAlive)
                {
                    prey = _game.Session.Director.Agents.Where(a => a.Monster.IsAlive).OrderBy(a => a.DistToPlayer).FirstOrDefault();
                    if (prey == null) break;
                }
                _game.Session.Player.Life.Fill();
                Send((at - me).magnitude > 7 ? at - me : Vector3.zero, (at - me).magnitude < 9, at);
                yield return null;
                loudest = Mathf.Max(loudest, audio.Music.LevelOf("mus_combat_l1"));
                most = Mathf.Max(most, audio.Player.Active);
            }
            Debug.Log("[Sound] most voices " + most + "; " + string.Join(", ", audio.Player.Played.OrderByDescending(p => p.Value).Select(p => p.Key + " " + p.Value)));
            Assert.Greater(Times(_game.Session.Db.SoundsData.Zones[0].Step), 5);
            Assert.Greater(_game.Session.Db.SoundsData.Rites.Sum(r => Times(r.Cast)), 5, "shots");
            Assert.Greater(Times("sfx_dockhand_alert_call"), 0);
            Assert.Greater(Times("sfx_dockhand_death_splash"), 0);
            Assert.Greater(Times("sfx_reload"), 0);
            Assert.AreEqual(1, loudest, 0.01f, "combat music");
            Assert.Less(most, _game.Session.Db.SoundsData.Mix.MaxVoices);
        }

        [UnityTest, Timeout(300000)]
        public IEnumerator ALostMindIsHeardAndMenusAreQuiet()
        {
            GameAudio audio = _game.Audio;
            foreach (AiAgent a in _game.Session.Director.Agents.ToList()) a.Despawn("test");
            yield return Frames(120);
            Assert.AreEqual(0, Times("syn_heartbeat"));
            _game.Session.Player.SanitySystem.Lose(80, "test", false);
            yield return Frames(400);
            Assert.Greater(Times("syn_heartbeat"), 5);
            Assert.Greater(Times("sfx_sanity_mad"), 0);
            Assert.IsTrue(Object.FindFirstObjectByType<AudioLowPassFilter>().enabled);
            double loud = audio.Player.Mix.GroupGain("ambience", _game.Screens.Settings.Audio);
            _game.Screens.Open(new PauseScreen());
            yield return Frames(5);
            Assert.Less(audio.Player.Mix.GroupGain("ambience", _game.Screens.Settings.Audio), loud * 0.5);
            Assert.Greater(Times("sfx_ui_open_panel"), 0);
        }

        [UnityTest]
        public IEnumerator EveryEventHasItsClipsAndPlays()
        {
            SoundPlayer player = _game.Audio.Player;
            foreach (var e in _game.Session.Db.SoundsData.Events.Where(e => e.Loop != true))
            {
                player.Tick(30); // longer than any clip or cooldown
                SoundPlayer.Voice v = player.Play(e.Id, player.Ear);
                Assert.IsNotNull(v, e.Id);
                Assert.IsTrue(v.IsPlaying, e.Id);
            }
            yield return null;
        }
    }
}
