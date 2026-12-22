using System;
using System.Collections.Generic;
using System.IO;

namespace DrownedStar.Core.Save
{
    /// <summary>A character on disk.</summary>
    public sealed class SaveEntry
    {
        /// <summary>File key (a GUID).</summary>
        public string Id;
        /// <summary>The save, or null when both the file and its backup are unreadable.</summary>
        public SaveGame Save;
        /// <summary>Why it cannot be read, or null.</summary>
        public string Error;
    }

    /// <summary>
    /// Characters, the shared stash and the settings as files in one folder. A file is written beside the old one and
    /// then swapped in; the previous version stays as <c>.bak</c> and is used when the newest cannot be read.
    /// </summary>
    public sealed class SaveStore
    {
        private const string Extension = ".save.json", StashFile = "stash.json", SettingsFile = "settings.json", BackupSuffix = ".bak";
        private readonly string _folder;

        /// <summary>Uses (and creates) a folder.</summary>
        public SaveStore(string folder)
        {
            _folder = folder ?? throw new ArgumentNullException(nameof(folder));
            Directory.CreateDirectory(folder);
        }

        /// <summary>A key for a new character.</summary>
        public static string NewId() => Guid.NewGuid().ToString("N");

        /// <summary>Writes a character and the stash all characters share.</summary>
        public void Write(string id, SaveGame save)
        {
            WriteFile(PathOf(id), SaveSerializer.Serialize(save));
            WriteFile(Path.Combine(_folder, StashFile), SaveSerializer.Serialize(new SaveGame { Stash = save.Stash }));
        }

        /// <summary>Reads a character with the shared stash.</summary>
        /// <exception cref="SaveLoadException">No readable file.</exception>
        public SaveGame Read(string id)
        {
            SaveGame save = ReadFile(PathOf(id), SaveSerializer.Deserialize);
            StashSave shared = ReadStash();
            if (shared != null) save.Stash = shared;
            return save;
        }

        /// <summary>The shared stash, or null before the first save.</summary>
        public StashSave ReadStash()
        {
            string path = Path.Combine(_folder, StashFile);
            return Exists(path) ? ReadFile(path, SaveSerializer.Deserialize).Stash : null;
        }

        /// <summary>Every character, last played first. Unreadable ones are listed with their error, never hidden.</summary>
        public List<SaveEntry> List()
        {
            var ids = new HashSet<string>(StringComparer.Ordinal);
            foreach (string f in Directory.GetFiles(_folder, "*" + Extension + "*"))
            {
                string name = Path.GetFileName(f);
                ids.Add(name.Substring(0, name.IndexOf(Extension, StringComparison.Ordinal)));
            }
            var list = new List<SaveEntry>();
            foreach (string id in ids)
            {
                var e = new SaveEntry { Id = id };
                try { e.Save = ReadFile(PathOf(id), SaveSerializer.Deserialize); }
                catch (SaveLoadException x) { e.Error = x.Message; }
                list.Add(e);
            }
            list.Sort((a, b) => string.CompareOrdinal(b.Save?.SavedAtUtc ?? "", a.Save?.SavedAtUtc ?? ""));
            return list;
        }

        /// <summary>Deletes a character for good (the player confirmed it).</summary>
        public void Delete(string id)
        {
            File.Delete(PathOf(id));
            File.Delete(PathOf(id) + BackupSuffix);
        }

        /// <summary>Writes the settings.</summary>
        public void WriteSettings(SettingsSave settings) => WriteFile(Path.Combine(_folder, SettingsFile), SaveSerializer.SerializeSettings(settings));

        /// <summary>Reads the settings, or null when there are none or they cannot be read.</summary>
        public SettingsSave ReadSettings()
        {
            string path = Path.Combine(_folder, SettingsFile);
            if (!Exists(path)) return null;
            try { return ReadFile(path, SaveSerializer.DeserializeSettings); }
            catch (SaveLoadException) { return null; }
        }

        private string PathOf(string id)
        {
            if (string.IsNullOrEmpty(id) || id.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0) throw new ArgumentException("bad save id '" + id + "'", nameof(id));
            return Path.Combine(_folder, id + Extension);
        }

        private static bool Exists(string path) => File.Exists(path) || File.Exists(path + BackupSuffix);

        private static void WriteFile(string path, string text)
        {
            string fresh = path + ".tmp";
            File.WriteAllText(fresh, text);
            if (File.Exists(path)) File.Replace(fresh, path, path + BackupSuffix);
            else File.Move(fresh, path);
        }

        private static T ReadFile<T>(string path, Func<string, T> parse)
        {
            SaveLoadException first = null;
            foreach (string p in new[] { path, path + BackupSuffix })
            {
                if (!File.Exists(p)) continue;
                try { return parse(File.ReadAllText(p)); }
                catch (SaveLoadException e) { first ??= e; }
                catch (IOException e) { first ??= new SaveLoadException("Cannot read " + Path.GetFileName(p) + ": " + e.Message, e); }
            }
            throw first ?? new SaveLoadException("No save file " + Path.GetFileName(path) + ".");
        }
    }
}
