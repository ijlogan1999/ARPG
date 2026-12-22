using System;
using System.Collections;
using System.IO;
using DrownedStar.Game.UI;
using DrownedStar.Game.World;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace DrownedStar.Game
{
    /// <summary>
    /// Checks a finished build: started with "-tour folder", the game visits the menu and every area by itself, writes the
    /// frame rate and every error to folder/tour.txt with a picture of each place, and ends (code 1 after an error). It uses
    /// that folder for saves and settings, never the player's own. Without the option it does nothing.
    /// </summary>
    public sealed class BuildTour : MonoBehaviour
    {
        private string _folder;
        private int _errors;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        private static void Begin()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-tour");
            if (at < 0 || at + 1 >= args.Length || Application.isEditor) return;
            string folder = Path.GetFullPath(args[at + 1]);
            Directory.CreateDirectory(folder);
            GameFiles.UseFolder(folder + "/Saves");
            var go = new GameObject("BuildTour");
            DontDestroyOnLoad(go);
            var tour = go.AddComponent<BuildTour>();
            tour._folder = folder;
            File.WriteAllText(folder + "/tour.txt", "");
            Application.logMessageReceived += tour.OnLog;
            Application.runInBackground = true;
        }

        private void OnLog(string text, string stack, LogType type)
        {
            if (type == LogType.Log || type == LogType.Warning) return;
            _errors++;
            if (_errors <= 40) Write(type + ": " + text + "\n    " + stack.Split('\n')[0]);
        }

        private void Write(string line) => File.AppendAllText(_folder + "/tour.txt", line + "\n");

        private IEnumerator Start()
        {
            yield return Look("menu");
            string[] classes = { "occult_scholar", "gunfighter", "zealot" };
            for (int i = 0; i < SceneManager.sceneCountInBuildSettings; i++)
            {
                string path = SceneUtility.GetScenePathByBuildIndex(i);
                if (!path.Contains("/Zones/")) continue;
                string zone = Path.GetFileNameWithoutExtension(path);
                GameBootstrap.Next = new GameLaunch { ClassId = classes[i % 3], Name = "Tour", Level = 10, FixedSeed = true };
                AsyncOperation load = SceneManager.LoadSceneAsync(ZoneRuntime.ScenePath(zone));
                while (!load.isDone) yield return null;
                yield return Look(zone);
                var game = FindFirstObjectByType<GameBootstrap>();
                if (game == null || game.Session == null) { _errors++; Write("Error: no session in " + zone); continue; }
                if (!game.Session.HasMagic) continue; // there is no Sanity before the artifact
                // Once more with a failing mind: that picture has a shader of its own.
                game.Session.Player.SanitySystem.Lose(85, "tour", false);
                int drawn = Vfx.SanityDistortion.Drawn;
                yield return Look(zone + "_low_sanity");
                if (Vfx.SanityDistortion.Drawn == drawn) { _errors++; Write("Error: the low-Sanity picture was not drawn in " + zone); }
            }
            Write("errors " + _errors);
            Application.Quit(_errors > 0 ? 1 : 0);
        }

        private IEnumerator Look(string place)
        {
            yield return new WaitForSecondsRealtime(4);
            foreach (GameUi ui in FindObjectsByType<GameUi>(FindObjectsSortMode.None)) if (place != "menu") ui.CloseAll();
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = -1;
            float from = Time.realtimeSinceStartup, worst = 0;
            int frames = 0;
            while (Time.realtimeSinceStartup - from < 4) { yield return null; frames++; worst = Mathf.Max(worst, Time.unscaledDeltaTime); }
            Write(FormattableString.Invariant($"{place}: {frames / (Time.realtimeSinceStartup - from):0} fps, worst frame {worst * 1000:0} ms, {Screen.width}x{Screen.height}, {SystemInfo.graphicsDeviceName}"));
            ScreenCapture.CaptureScreenshot(_folder + "/" + place + ".png");
            yield return new WaitForSecondsRealtime(0.5f);
        }
    }
}
