using System.Collections;
using System.Linq;
using DrownedStar.Game;
using DrownedStar.Game.World;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.TestTools;

namespace DrownedStar.Tests
{
    /// <summary>Nothing in the areas is a plain box any more, and one can walk up to what stands there.</summary>
    public abstract class FurnitureTests : PlaySceneTest
    {
        protected abstract string Zone { get; }
        protected abstract (string Name, float X, float Z)[] Spots { get; }
        protected override string SceneName => ZoneRuntime.ScenePath(Zone);
        protected override GameLaunch Start => new GameLaunch { ClassId = "occult_scholar", Name = "Test", Level = 8, FixedSeed = true };

        [UnityTest, Timeout(600000)]
        public IEnumerator RealThingsStandThere()
        {
            yield return SkipTalk();
            foreach (var a in _game.Session.Director.Agents.ToList()) a.Despawn("picture");
            Assert.IsEmpty(GameObject.Find("Set").GetComponentsInChildren<Transform>().Where(t => t.name == "Box"), "plain boxes");
            foreach ((string name, float x, float z) in Spots)
            {
                Assert.IsTrue(NavMesh.SamplePosition(new Vector3(x, 0, z), out NavMeshHit hit, 4, NavMesh.AllAreas), name);
                _game.PlayerBody.Warp(hit.position);
                yield return Frames(90);
                yield return Capture("set_" + name);
            }
        }
    }

    public sealed class FurnitureInTownTests : FurnitureTests
    {
        protected override string Zone => "z00_marrow_harbor";
        protected override (string, float, float)[] Spots => new[] { ("hotel_bar", 44f, 40f), ("hotel_hearth", 76f, 43f), ("shop", 149f, 45f), ("shop_store", 116f, 43f) };
    }

    public sealed class FurnitureInSaltworksTests : FurnitureTests
    {
        protected override string Zone => "z02_saltworks";
        protected override (string, float, float)[] Spots => new[] { ("harbourmaster", 200f, 75f), ("cannery", 146f, 78f), ("nets", 91f, 55f), ("cradle", 24f, 49f), ("coldhouse", 255f, 54f) };
    }

    public sealed class FurnitureInLighthouseTests : FurnitureTests
    {
        protected override string Zone => "z02b_lighthouse";
        protected override (string, float, float)[] Spots => new[] { ("lens", 115f, 66f), ("cottage", 98f, 23f), ("boat", 30f, 8f) };
    }

    public sealed class FurnitureInFieldsTests : FurnitureTests
    {
        protected override string Zone => "z03_hollow_fields";
        protected override (string, float, float)[] Spots => new[] { ("barn", 73f, 73f), ("farmhouse", 195f, 73f), ("nursery", 216f, 73f), ("tent", 140f, 13f), ("well", 262f, 42f) };
    }

    public sealed class FurnitureInChurchTests : FurnitureTests
    {
        protected override string Zone => "z04_st_brine";
        protected override (string, float, float)[] Spots => new[] { ("vestry", 165f, 53f) };
    }

    public sealed class FurnitureInCisternTests : FurnitureTests
    {
        protected override string Zone => "z05_cistern";
        protected override (string, float, float)[] Spots => new[] { ("phonograph", 70f, 18.5f) };
    }

    public sealed class FurnitureInMuseumTests : FurnitureTests
    {
        protected override string Zone => "z00m_museum";
        protected override (string, float, float)[] Spots => new[] { ("great_stair", 68f, 40f), ("desk", 71f, 9f), ("museum_shop", 82f, 30f), ("back_stair", 122f, 18f), ("stairwell", 106f, 424f) };
    }

    public sealed class FurnitureInRuinTests : FurnitureTests
    {
        protected override string Zone => "z00a_museum_ruin";
        protected override (string, float, float)[] Spots => new[] { ("great_stair_ruin", 68f, 40f), ("back_stair_ruin", 122f, 18f), ("desk_ruin", 71f, 9f) };
    }
}
