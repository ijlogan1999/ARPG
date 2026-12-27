using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DrownedStar.Game;
using DrownedStar.Game.HeroStage;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace DrownedStar.Tests
{
    /// <summary>The hero as a body of the real game: her arms stay where the clip puts them while no camera sees her, and equipment changes what is shown.</summary>
    public class HeroInGameTests : PlaySceneTest
    {
        protected override GameLaunch Start => new GameLaunch { ClassId = "occult_scholar", Level = 8, Name = "Test", FixedSeed = true };

        [UnityTest, Timeout(600000)]
        public IEnumerator ArmsDoNotDriftWhileNobodyLooks()
        {
            Transform body = _game.PlayerBody.transform;
            Animator a = body.GetComponent<Animator>();
            Transform hand = a.GetBoneTransform(HumanBodyBones.RightHand), hips = a.GetBoneTransform(HumanBodyBones.Hips);
            _camera.enabled = false;
            yield return Frames(30);
            float first = body.InverseTransformPoint(hand.position).y - body.InverseTransformPoint(hips.position).y;
            var heights = new List<float>();
            for (int i = 0; i < 240; i++)
            {
                yield return null;
                heights.Add(body.InverseTransformPoint(hand.position).y - body.InverseTransformPoint(hips.position).y);
            }
            _camera.enabled = true;
            Debug.Log("[Hero] hand above hips: first " + first.ToString("F3") + ", then " + heights.Min().ToString("F3") + " to " + heights.Max().ToString("F3"));
            Assert.Less(heights.Max(), 0.12f, "the right hand stays at the height of the hip while she stands");
            Assert.Less(heights.Max() - heights.Min(), 0.12f, "and stays there");
        }

        /// <summary>How far each upper arm is lifted from hanging straight down, in degrees.</summary>
        public static Vector2 Lift(Animator a)
        {
            float Of(HumanBodyBones upper, HumanBodyBones hand) => Vector3.Angle(Vector3.down, a.GetBoneTransform(hand).position - a.GetBoneTransform(upper).position);
            return new Vector2(Of(HumanBodyBones.RightUpperArm, HumanBodyBones.RightHand), Of(HumanBodyBones.LeftUpperArm, HumanBodyBones.LeftHand));
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator SheStandsTheWayHerClipHasIt()
        {
            Transform body = _game.PlayerBody.transform;
            Animator a = body.GetComponent<Animator>();
            HeroWorn worn = body.GetComponent<HeroWorn>();
            for (int i = 0; i < 4; i++)
            {
                yield return Frames(40);
                Vector2 with = Lift(a);
                worn.enabled = false;
                yield return Frames(3);
                Debug.Log("[Hero] " + SceneName + " arms lifted, right and left: " + with + ", by the clip alone " + Lift(a) + ", action " + _game.PlayerBody.Animator.ActionClip + " " + _game.PlayerBody.Animator.ActionWeight + ", facing " + body.eulerAngles.y);
                worn.enabled = true;
            }
            ((Behaviour)_camera.GetComponent("CinemachineBrain")).enabled = false;
            _camera.transform.position = body.position + body.forward * 4 + body.right * 1.5f + Vector3.up * 1.6f;
            _camera.transform.LookAt(body.position + Vector3.up);
            yield return Frames(6);
            yield return Capture("hero_stands_" + SceneName.Split('/').Last().Replace(".unity", ""));
            Assert.Less(Lift(a).x, 48, "she carries the changed arm before her, about 41 degrees from hanging, and no higher");
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator TheDaggerLiesInHerHand()
        {
            var session = _game.Session;
            var dagger = session.Loot.Generator.Create("base_brass_letter_opener", DrownedStar.Core.Items.RarityIds.Common, 8, new DrownedStar.Core.Rng.Pcg32(7));
            session.Items.Equipment.Equip(dagger, DrownedStar.Core.Entities.EquipmentSlot.MainHand, 8);
            yield return Frames(30);
            Transform held = _game.PlayerBody.Props.Right;
            Assert.IsNotNull(held, "a dagger has a model");
            Transform hand = _game.PlayerBody.GetComponent<Animator>().GetBoneTransform(HumanBodyBones.RightHand);
            Assert.Less(Vector3.Distance(held.position, hand.position), 0.15f, "its grip is in the hand");
            Assert.AreEqual(1, _game.PlayerBody.GetComponent<HeroWorn>().Grip.Closed, 0.01f, "and the hand is closed round it");
            foreach (HumanBodyBones tip in new[] { HumanBodyBones.RightIndexIntermediate, HumanBodyBones.RightMiddleIntermediate, HumanBodyBones.RightRingIntermediate })
                Assert.Less(Vector3.Distance(_game.PlayerBody.GetComponent<Animator>().GetBoneTransform(tip).position, held.position), 0.075f, tip + " is at the grip");
            ((Behaviour)_camera.GetComponent("CinemachineBrain")).enabled = false;
            Transform body = _game.PlayerBody.transform;
            foreach ((string view, Vector3 from) in new[] { ("", new Vector3(0.9f, 0.5f, 1.0f)), ("_side", new Vector3(1.4f, 0.5f, 0)) })
            {
                for (int i = 0; i < 12; i++) // she turns to the pointer, so the camera goes with her
                {
                    _camera.transform.position = hand.position + body.rotation * from;
                    _camera.transform.LookAt(hand.position);
                    yield return null;
                }
                yield return Capture("hero_dagger" + view);
            }
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator EquipmentIsSeen()
        {
            HeroWorn worn = _game.PlayerBody.GetComponent<HeroWorn>();
            Assert.IsNotNull(worn, "the scholar has the hero's body");
            yield return Frames(3);
            Assert.Contains("base_tweed_jacket", worn.Gear.Worn.Values.ToArray());
            _game.Session.Items.Equipment.Unequip(DrownedStar.Core.Entities.EquipmentSlot.Body);
            yield return Frames(3);
            Assert.IsFalse(worn.Gear.Worn.ContainsKey("body"), "the jacket is off");
            Assert.AreEqual("bound_greatcoat", HeroWorn.LookOf("body", "base_army_greatcoat"));
            Assert.AreEqual("bound_boots", HeroWorn.LookOf("feet", "base_army_boots"));
        }
    }

    /// <summary>The same in a real area.</summary>
    public sealed class HeroInZoneTests : HeroInGameTests
    {
        protected override string SceneName => DrownedStar.Game.World.ZoneRuntime.ScenePath("z02_saltworks");
    }
}
