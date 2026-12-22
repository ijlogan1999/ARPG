using System.Collections;
using System.IO;
using System.Linq;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Save;
using DrownedStar.Core.Session;
using DrownedStar.Game;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace DrownedStar.Tests
{
    /// <summary>
    /// Characters from before the museum keep everything and can travel there. Uses a copy of real saves in Logs/ian_saves;
    /// without one there is nothing to test.
    /// </summary>
    public sealed class OldSaveTests : PlaySceneTest
    {
        [UnityTest, Timeout(600000)]
        public IEnumerator OldCharactersKeepEverythingAndReachTheMuseum()
        {
            if (!Directory.Exists("Logs/ian_saves")) Assert.Ignore("no copy of saves in Logs/ian_saves");
            string work = GameFiles.FolderOverride;
            foreach (string f in Directory.GetFiles("Logs/ian_saves")) File.Copy(f, Path.Combine(work, Path.GetFileName(f)), true);
            GameFiles.UseFolder(work);
            var all = GameFiles.Store.List();
            Assert.IsNotEmpty(all);
            foreach (SaveEntry entry in all)
            {
                Assert.IsNull(entry.Error, entry.Id);
                SaveGame old = entry.Save;
                int items = old.Character.Inventory.Count;
                string zone = old.World.CurrentZone;
                _game.Play(new GameLaunch { ClassId = old.Character.ClassId, SaveId = entry.Id, Save = old });
                yield return Frames(40);
                _game = Object.FindFirstObjectByType<GameBootstrap>();
                Use(_game.Screens);
                yield return SkipTalk();
                GameSession s = _game.Session;
                Debug.Log("[OldSave] " + s.Player.ClassId + " level " + s.Player.Level + " in " + s.World.CurrentZone + " rites=" + Enumerable.Range(0, 6).Count(i => s.Skills.Panel.RiteItemAt(i) != null));
                Assert.AreEqual(zone, s.World.CurrentZone);
                Assert.AreEqual(old.Character.Level, s.Player.Level);
                Assert.AreEqual(items, s.Items.Inventory.Items.Count);
                Assert.IsTrue(s.HasMagic);
                Assert.AreEqual(QuestState.Complete, s.Quests.GetState(GameSession.OpeningQuest));
                Assert.IsTrue(_game.TravelTo("wp_museum"), "the waystone of the museum");
                yield return Frames(40);
                _game = Object.FindFirstObjectByType<GameBootstrap>();
                Use(_game.Screens);
                Assert.AreEqual(GameSession.MuseumZone, _game.Session.World.CurrentZone);
                Assert.AreEqual(old.Character.Level, _game.Session.Player.Level);
            }
        }
    }
}
