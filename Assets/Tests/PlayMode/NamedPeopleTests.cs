using System.Collections;
using System.Linq;
using DrownedStar.Game;
using DrownedStar.Game.Animation;
using DrownedStar.Game.World;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace DrownedStar.Tests
{
    /// <summary>People with a name have a body of their own, and those who sit have something under them.</summary>
    public abstract class NamedPeopleTests : PlaySceneTest
    {
        protected abstract string Zone { get; }
        protected abstract string[] People { get; }
        /// <summary>The quest somebody is only there for, or null.</summary>
        protected virtual string Quest => null;
        protected override string SceneName => ZoneRuntime.ScenePath(Zone);
        protected override GameLaunch Start => new GameLaunch { ClassId = "occult_scholar", Name = "Test", Level = 8, FixedSeed = true };

        [UnityTest, Timeout(600000)]
        public IEnumerator TheyAreThemselves()
        {
            yield return SkipTalk();
            if (Quest != null)
            {
                Begin(Quest);
                yield return Reload();
                yield return SkipTalk();
            }
            foreach (var a in _game.Session.Director.Agents.ToList()) a.Despawn("picture");
            foreach (string id in People)
            {
                Interactable who = _game.Zone.Interactables.Single(i => i.Id == id);
                Animator body = who.GetComponentInChildren<Animator>();
                Assert.IsNotNull(body, id + " has a body");
                StringAssert.StartsWith(id, body.name, id + " has a body of their own");
                _game.PlayerBody.Warp(who.transform.position + who.transform.forward * 2.2f + who.transform.right * 1.2f);
                yield return Frames(60);
                yield return Capture("named_" + id + "_game");
                float hips = body.GetBoneTransform(HumanBodyBones.Hips).position.y - who.transform.position.y;
                bool sits = ClipLibrary.SeatOf(id) != null;
                Assert.That(hips, sits ? Is.InRange(0.45f, 0.75f) : Is.GreaterThan(0.8f), id + (sits ? " sits" : " stands"));
                if (sits) Assert.IsNotNull(GameObject.Find("Seat " + id), "a seat for " + id);
                var brain = (Behaviour)_camera.GetComponent("CinemachineBrain");
                brain.enabled = false;
                Vector3 middle = who.transform.position + Vector3.up * (sits ? 0.75f : 1.0f);
                _camera.transform.position = middle + who.transform.forward * 5.2f - who.transform.right * 2.6f + Vector3.up * 1.6f;
                _camera.transform.LookAt(middle);
                yield return Frames(4);
                yield return Capture("named_" + id);
                brain.enabled = true;
            }
        }
    }

    public sealed class NamedInTownTests : NamedPeopleTests
    {
        protected override string Zone => "z00_marrow_harbor";
        protected override string[] People => new[] { "npc_miriam_coffin", "npc_tom_greeley" };
    }

    public sealed class NamedAtTheCutTests : NamedPeopleTests
    {
        protected override string Zone => "z01_rail_cut";
        protected override string[] People => new[] { "npc_hollis_marsh" };
    }

    public sealed class NamedInTheLighthouseTests : NamedPeopleTests
    {
        protected override string Zone => "z02b_lighthouse";
        protected override string[] People => new[] { "npc_abijah_lowe" };
    }

    public sealed class NamedInTheChurchTests : NamedPeopleTests
    {
        protected override string Zone => "z04_st_brine";
        protected override string[] People => new[] { "npc_eben_coffin" };
        protected override string Quest => "quest_m04_the_drowned_church";
    }
}
