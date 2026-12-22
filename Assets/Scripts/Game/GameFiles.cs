using DrownedStar.Core.Data;
using DrownedStar.Core.Save;
using UnityEngine;

namespace DrownedStar.Game
{
    /// <summary>Who enters the world next. Given to a play scene by the menu, a zone change or a test.</summary>
    public sealed class GameLaunch
    {
        /// <summary>Class id.</summary>
        public string ClassId;
        /// <summary>Level of a new character.</summary>
        public int Level = 1;
        /// <summary>The character's name.</summary>
        public string Name = "";
        /// <summary>File key, or null when nothing is saved yet.</summary>
        public string SaveId;
        /// <summary>The same random numbers every time (tests).</summary>
        public bool FixedSeed;
        /// <summary>The state to restore, or null for a new character.</summary>
        public SaveGame Save;
    }

    /// <summary>The save folder and the settings that all scenes share.</summary>
    public static class GameFiles
    {
        private static SaveStore _store;
        private static SettingsSave _settings;

        /// <summary>Another folder than the player's own (tests).</summary>
        public static string FolderOverride { get; private set; }

        /// <summary>Uses another folder; null goes back to the player's own.</summary>
        public static void UseFolder(string folder)
        {
            FolderOverride = folder;
            _store = null;
            _settings = null;
        }

        /// <summary>Characters, stash and settings on disk.</summary>
        public static SaveStore Store => _store ?? (_store = new SaveStore(FolderOverride ?? Application.persistentDataPath + "/Saves"));

        /// <summary>The settings (read once).</summary>
        public static SettingsSave Settings(GameDatabase db) => _settings ?? (_settings = Store.ReadSettings() ?? SettingsSave.CreateDefault(db));

        /// <summary>Writes the settings and applies those that belong to the engine.</summary>
        public static void ApplySettings()
        {
            if (_settings == null) return;
            Store.WriteSettings(_settings);
            GraphicsSettings g = _settings.Graphics;
            QualitySettings.vSyncCount = g.VSync ? 1 : 0;
            Application.targetFrameRate = g.FpsCap > 0 ? g.FpsCap : -1;
            AudioListener.volume = FolderOverride != null ? 0 : (float)_settings.Audio.Master; // tests make no noise
            if (Application.isEditor || FolderOverride != null) return; // the window of the editor or of a test is not ours to resize
            FullScreenMode mode = g.Fullscreen == "windowed" ? FullScreenMode.Windowed : g.Fullscreen == "fullscreen" ? FullScreenMode.ExclusiveFullScreen : FullScreenMode.FullScreenWindow;
            int w = g.Width > 0 ? g.Width : Screen.currentResolution.width, h = g.Height > 0 ? g.Height : Screen.currentResolution.height;
            if (Screen.width != w || Screen.height != h || Screen.fullScreenMode != mode) Screen.SetResolution(w, h, mode);
        }
    }
}
