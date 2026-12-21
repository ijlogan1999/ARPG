using System;
using System.Collections.Generic;
using System.Text;

namespace DrownedStar.Core.Data
{
    /// <summary>
    /// Thrown when game data cannot be loaded: a file fails to parse, breaks its schema shape,
    /// defines a duplicate id or references an id that does not exist. <see cref="Errors"/> holds
    /// every problem found (the loader does not stop at the first one), each prefixed with
    /// <c>file.json.path</c> so the broken field can be found quickly.
    /// </summary>
    public sealed class DataLoadException : Exception
    {
        /// <summary>All problems found, one line each.</summary>
        public IReadOnlyList<string> Errors { get; }

        /// <summary>Creates the exception from the collected errors.</summary>
        public DataLoadException(IReadOnlyList<string> errors) : base(BuildMessage(errors))
        {
            Errors = errors;
        }

        private static string BuildMessage(IReadOnlyList<string> errors)
        {
            const int shown = 50;
            var sb = new StringBuilder();
            sb.Append("Game data failed to load (").Append(errors.Count).Append(errors.Count == 1 ? " error" : " errors").Append("):");
            for (int i = 0; i < errors.Count && i < shown; i++) sb.Append("\n  - ").Append(errors[i]);
            if (errors.Count > shown) sb.Append("\n  ... ").Append(errors.Count - shown).Append(" more (see Errors)");
            return sb.ToString();
        }
    }
}
