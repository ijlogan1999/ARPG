using System;
using System.Collections.Generic;
using Newtonsoft.Json;
using Newtonsoft.Json.Converters;
using Newtonsoft.Json.Linq;
using Newtonsoft.Json.Serialization;

namespace DrownedStar.Core.Save
{
    /// <summary>Upgrades a save's JSON from <see cref="FromVersion"/> to <c>FromVersion + 1</c>.</summary>
    public interface ISaveMigration
    {
        /// <summary>The version this migration reads.</summary>
        int FromVersion { get; }

        /// <summary>Transforms the JSON in place (or returns a new object) and sets <c>version</c> to <c>FromVersion + 1</c>.</summary>
        JObject Migrate(JObject save);
    }

    /// <summary>Thrown when a save or settings file cannot be read.</summary>
    public sealed class SaveLoadException : Exception
    {
        /// <summary>Creates the exception.</summary>
        public SaveLoadException(string message, Exception inner = null) : base(message, inner) { }
    }

    /// <summary>
    /// JSON (de)serialization for <see cref="SaveGame"/> and <see cref="SettingsSave"/>, with a version field and a
    /// migration chain. Enums are written as snake_case strings. File I/O is the Unity layer's job
    /// (<c>Application.persistentDataPath</c>); this class only converts to and from text.
    /// </summary>
    public static class SaveSerializer
    {
        private static readonly List<ISaveMigration> Migrations = new List<ISaveMigration>();

        private static JsonSerializerSettings Settings() => new JsonSerializerSettings
        {
            Formatting = Formatting.Indented,
            DateParseHandling = DateParseHandling.None,
            FloatParseHandling = FloatParseHandling.Double,
            TypeNameHandling = TypeNameHandling.None,
            ObjectCreationHandling = ObjectCreationHandling.Replace,
            Converters = { new StringEnumConverter(new SnakeCaseNamingStrategy()) },
        };

        /// <summary>Registers a migration (call at boot, one per version step).</summary>
        public static void RegisterMigration(ISaveMigration migration)
        {
            if (Migrations.Exists(m => m.FromVersion == migration.FromVersion))
                throw new InvalidOperationException("A save migration from version " + migration.FromVersion + " is already registered.");
            Migrations.Add(migration);
        }

        /// <summary>Serializes a save to indented JSON.</summary>
        public static string Serialize(SaveGame save)
        {
            if (save == null) throw new ArgumentNullException(nameof(save));
            save.Version = SaveGame.CurrentVersion;
            return JsonConvert.SerializeObject(save, Settings());
        }

        /// <summary>Reads a save, migrating older versions forward.</summary>
        /// <exception cref="SaveLoadException">Corrupt JSON, a newer version than this build, or a missing migration.</exception>
        public static SaveGame Deserialize(string json)
        {
            JObject root = ParseRoot(json, "save");
            int version = ReadVersion(root, "save");
            if (version > SaveGame.CurrentVersion)
                throw new SaveLoadException("Save version " + version + " is newer than this build supports (" + SaveGame.CurrentVersion + ").");
            while (version < SaveGame.CurrentVersion)
            {
                ISaveMigration m = Migrations.Find(x => x.FromVersion == version);
                if (m == null) throw new SaveLoadException("No migration from save version " + version + ".");
                root = m.Migrate(root);
                int next = ReadVersion(root, "save");
                if (next != version + 1) throw new SaveLoadException("Migration from version " + version + " produced version " + next + ".");
                version = next;
            }
            try
            {
                return root.ToObject<SaveGame>(JsonSerializer.Create(Settings()));
            }
            catch (JsonException e)
            {
                throw new SaveLoadException("Save file is corrupt: " + e.Message, e);
            }
        }

        /// <summary>Serializes settings.</summary>
        public static string SerializeSettings(SettingsSave settings)
        {
            settings.Version = SettingsSave.CurrentVersion;
            return JsonConvert.SerializeObject(settings, Settings());
        }

        /// <summary>Reads settings; missing fields keep their defaults.</summary>
        public static SettingsSave DeserializeSettings(string json)
        {
            JObject root = ParseRoot(json, "settings");
            int version = ReadVersion(root, "settings");
            if (version > SettingsSave.CurrentVersion)
                throw new SaveLoadException("Settings version " + version + " is newer than this build supports.");
            try
            {
                return root.ToObject<SettingsSave>(JsonSerializer.Create(Settings()));
            }
            catch (JsonException e)
            {
                throw new SaveLoadException("Settings file is corrupt: " + e.Message, e);
            }
        }

        private static JObject ParseRoot(string json, string what)
        {
            if (string.IsNullOrWhiteSpace(json)) throw new SaveLoadException("The " + what + " file is empty.");
            try
            {
                using (var reader = new JsonTextReader(new System.IO.StringReader(json)) { DateParseHandling = DateParseHandling.None, FloatParseHandling = FloatParseHandling.Double })
                {
                    JToken t = JToken.ReadFrom(reader);
                    if (t is JObject o) return o;
                    throw new SaveLoadException("The " + what + " file is not a JSON object.");
                }
            }
            catch (JsonReaderException e)
            {
                throw new SaveLoadException("The " + what + " file is not valid JSON: " + e.Message, e);
            }
        }

        private static int ReadVersion(JObject root, string what)
        {
            JToken v = root["version"];
            if (v == null || v.Type != JTokenType.Integer) throw new SaveLoadException("The " + what + " file has no integer 'version'.");
            return v.Value<int>();
        }
    }
}
