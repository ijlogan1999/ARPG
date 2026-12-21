namespace DrownedStar.Core.Data
{
    /// <summary>
    /// One data file's text plus its path relative to the data root, e.g. <c>rites.json</c> or
    /// <c>dialogue/intro_arrival.json</c>. Lets Unity feed the loader from TextAssets,
    /// StreamingAssets or Addressables without the core touching the file system.
    /// </summary>
    public sealed class DataSource
    {
        /// <summary>Path relative to the data root, forward slashes (e.g. <c>dialogue/barks.json</c>).</summary>
        public string RelativePath { get; }

        /// <summary>The file's JSON text.</summary>
        public string Json { get; }

        /// <summary>Creates a source.</summary>
        public DataSource(string relativePath, string json)
        {
            RelativePath = (relativePath ?? string.Empty).Replace('\\', '/');
            Json = json;
        }
    }
}
