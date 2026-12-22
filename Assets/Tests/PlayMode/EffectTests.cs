using System;
using System.Collections;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Data;
using DrownedStar.Game;
using DrownedStar.Game.Util;
using DrownedStar.Game.Vfx;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;
using Object = UnityEngine.Object;

namespace DrownedStar.Tests
{
    /// <summary>Marks, particles and the picture of a failing mind, in the test level without monsters.</summary>
    public sealed class EffectTests : PlaySceneTest
    {
        protected override GameLaunch Start => new GameLaunch { ClassId = "occult_scholar", Name = "Test", Level = 4, FixedSeed = true };

        private IEnumerator Empty()
        {
            foreach (AiAgent a in _game.Session.Director.Agents.ToList()) a.Despawn("test");
            yield return Frames(30);
        }

        [UnityTest, Timeout(300000)]
        public IEnumerator EveryKindOfStuffIsSeen()
        {
            yield return Empty();
            var set = Resources.FindObjectsOfTypeAll<EffectSet>().First();
            foreach (Material m in new[] { set.Add, set.Cover, set.Hue, set.Ground, set.HueSolid }) Assert.IsTrue(m.shader.isSupported, m.shader.name);
            Vector3 middle = _game.PlayerBody.transform.position;
            Vector3 right = Quaternion.Euler(0, 45, 0) * Vector3.right, up = Quaternion.Euler(0, 45, 0) * Vector3.forward;
            Array all = Enum.GetValues(typeof(Stuff));
            for (int round = 0; round < 12; round++)
            {
                for (int i = 0; i < all.Length; i++)
                {
                    var s = (Stuff)all.GetValue(i);
                    bool flat = s >= Stuff.Ring, one = flat || s == Stuff.Flash || s == Stuff.HueFlash || s == Stuff.Glint;
                    if (flat && round % 6 != 5) continue;
                    _game.Particles.Burst(s, middle + right * ((i % 7 - 3) * 2.2f) + up * ((i / 7 - 1.5f) * 2.6f) + Vector3.up * (flat ? 0 : 0.5f), one ? 1 : 2, scale: flat ? 1.8f : 1);
                }
                yield return Frames(3);
            }
            Assert.Greater(_game.Particles.Alive, 100);
            yield return Capture("fx_stuff");
            yield return Frames(60 * 12);
            Assert.AreEqual(0, _game.Particles.Alive, "nothing is left over");
        }

        [UnityTest, Timeout(300000)]
        public IEnumerator EveryKindOfMarkIsSeen()
        {
            yield return Empty();
            var set = Resources.FindObjectsOfTypeAll<EffectSet>().First();
            Vector3 middle = _game.PlayerBody.transform.position + Vector3.up * 0.03f;
            Vector3 right = Quaternion.Euler(0, 45, 0) * Vector3.right, up = Quaternion.Euler(0, 45, 0) * Vector3.forward;
            var danger = new Color32(0xFF, 0x5A, 0x1F, 255);
            for (int i = 0; i < 8; i++)
            {
                var look = (GroundLook)i;
                Color c = look == GroundLook.Water ? new Color(0.05f, 0.17f, 0.17f, 0.75f) : look == GroundLook.Salt ? new Color(0.9f, 0.9f, 0.85f, 0.85f) : look == GroundLook.Dust ? new Color(0.35f, 0.35f, 0.36f, 0.7f) : look == GroundLook.Light ? new Color(1, 0.7f, 0.35f, 0.3f) : (Color)danger;
                GroundMark m = GroundMark.Sector("Look " + look, 1.4f, 0, 360, c, look, set.Ground, _game.transform);
                m.Fill = 0.5f;
                m.Object.transform.position = middle + right * ((i % 4 - 1.5f) * 3.1f) + up * (i / 4 * 3.1f);
            }
            GroundMark cone = GroundMark.Sector("Cone", 3, 0, 70, danger, GroundLook.Plain, set.Ground, _game.transform), strip = GroundMark.Strip("Strip", 1.2f, 4, danger, GroundLook.Plain, set.Ground, _game.transform), ring = GroundMark.Sector("Ring", 1.6f, 0.9f, 360, danger, GroundLook.Eldritch, set.Ground, _game.transform);
            cone.Fill = strip.Fill = ring.Fill = 0.6f;
            cone.Object.transform.SetPositionAndRotation(middle - up * 4 - right * 4, Quaternion.LookRotation(up));
            strip.Object.transform.SetPositionAndRotation(middle - up * 4.5f, Quaternion.LookRotation(up));
            ring.Object.transform.position = middle - up * 3 + right * 4;
            yield return Capture("fx_marks");
        }

        [UnityTest, Timeout(300000)]
        public IEnumerator AFailingMindChangesThePicture()
        {
            yield return Empty();
            Assert.AreEqual(Vector4.zero, _game.Vision.Weights);
            yield return Capture("fx_mind_clear");
            int before = SanityDistortion.Drawn;
            _game.Session.Player.SanitySystem.Lose(88, "test", false);
            yield return Frames(120);
            Assert.Greater(_game.Vision.Weights.x, 0.4f);
            Assert.Greater(_game.Vision.Weights.w, 0.2f);
            yield return Capture("fx_mind_lost");
            Assert.Greater(SanityDistortion.Drawn, before, "HDRP draws it");
            for (int i = 0; i < 60 * 45 && _game.Vision.Flashes == 0; i++)
            {
                _game.Session.Player.Life.Fill();
                yield return null;
            }
            Assert.Greater(_game.Vision.Flashes, 0, "the Hue flashes");
            yield return Frames(8);
            yield return Capture("fx_mind_flash");
            _game.Screens.Settings.Accessibility.DistortionIntensity = 0;
            _game.Session.Player.SanitySystem.DistortionIntensity = 0;
            yield return Frames(120);
            Assert.AreEqual(Vector4.zero, _game.Vision.Weights, "the setting turns it off");
        }
    }
}
