using System;
using System.IO;
using DrownedStar.Core.Data;

namespace DrownedStar.Core.Tests
{
    /// <summary>Locates the repo's Assets/Data and caches one loaded database for all tests.</summary>
    internal static class TestData
    {
        private static readonly Lazy<GameDatabase> _db = new Lazy<GameDatabase>(() => GameDatabase.LoadFromDirectory(DataDirectory));

        public static GameDatabase Db => _db.Value;

        public static string DataDirectory
        {
            get
            {
                string dir = AppContext.BaseDirectory;
                while (dir != null)
                {
                    string candidate = Path.Combine(dir, "Assets", "Data");
                    if (File.Exists(Path.Combine(candidate, "stats.json"))) return candidate;
                    dir = Path.GetDirectoryName(dir);
                }
                throw new DirectoryNotFoundException("Assets/Data not found above " + AppContext.BaseDirectory);
            }
        }
    }
}
