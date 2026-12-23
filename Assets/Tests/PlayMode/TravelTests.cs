using System.Collections;
using System.Linq;
using DrownedStar.Game;
using DrownedStar.Game.UI;
using DrownedStar.Game.World;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using UnityEngine.UIElements;

namespace DrownedStar.Tests
{
    /// <summary>The way back out of a zone, and the chart of waystones.</summary>
    public sealed class TravelTests : PlaySceneTest
    {
        protected override string SceneName => ZoneRuntime.ScenePath("z00_marrow_harbor");

        private IEnumerator Loaded(string scene)
        {
            for (int i = 0; i < 300 && SceneManager.GetActiveScene().name != scene; i++) yield return null;
            Assert.AreEqual(scene, SceneManager.GetActiveScene().name);
            yield return Frames(3);
            _game = Object.FindFirstObjectByType<GameBootstrap>();
            Use(_game.Screens);
            _panel.clearColor = false;
            yield return Frames(3);
        }

        private Interactable Thing(InteractKind kind, string id) => _game.Zone.Interactables.First(i => i.Kind == kind && i.Id == id);

        [UnityTest]
        public IEnumerator TheRoadLeadsBackAndWaystonesCarryThePlayer()
        {
            yield return SkipTalk();
            _game.Use(Thing(InteractKind.Waypoint, "wp_marrow_harbor"));
            yield return Frames(3);
            Assert.IsFalse(Root.Q<Button>("stone-wp_gallows_cut").enabledSelf, "an unknown stone can be used");
            _game.Screens.CloseAll();

            _game.Use(Thing(InteractKind.Exit, "z01b_tide_marsh"));
            yield return Loaded("z01b_tide_marsh");
            Vector3 exit = Thing(InteractKind.Exit, "z00_marrow_harbor").transform.position;
            Assert.Less(Flat(exit - _game.PlayerBody.transform.position).magnitude, 5, "not at the gate one came through");

            _game.Use(Thing(InteractKind.Exit, "z01_rail_cut"));
            yield return Loaded("z01_rail_cut");
            exit = Thing(InteractKind.Exit, "z01b_tide_marsh").transform.position;
            Assert.Less(Flat(exit - _game.PlayerBody.transform.position).magnitude, 5, "not at the gate one came through");

            _game.Use(Thing(InteractKind.Waypoint, "wp_gallows_cut"));
            yield return Frames(3);
            yield return Capture("travel_chart");
            yield return Click(Root.Q<Button>("stone-wp_marrow_harbor"));
            yield return Loaded("z00_marrow_harbor");
            Vector3 stone = Thing(InteractKind.Waypoint, "wp_marrow_harbor").transform.position;
            Assert.Less(Flat(stone - _game.PlayerBody.transform.position).magnitude, 5, "not at the waystone");
            Assert.AreEqual(0, _game.Screens.OpenCount);
        }
    }
}
