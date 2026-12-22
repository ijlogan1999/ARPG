using System;
using System.Collections.Generic;

namespace DrownedStar.Core.World
{
    /// <summary>Which cells of the submaps the player has seen. Saved as one bit per cell.</summary>
    public sealed class ExploredMap
    {
        /// <summary>How far the player sees (UI_SPEC 4.10), in metres.</summary>
        public const double RevealRadius = 20;

        private readonly Dictionary<string, byte[]> _seen = new Dictionary<string, byte[]>(StringComparer.Ordinal);

        /// <summary>Goes up with every newly seen cell.</summary>
        public int Version { get; private set; }

        /// <summary>True when a cell was seen.</summary>
        public bool IsSeen(ZoneMap map, int column, int row)
        {
            if (column < 0 || row < 0 || column >= map.Width || row >= map.Height) return false;
            int i = row * map.Width + column;
            return _seen.TryGetValue(map.Id, out byte[] bits) && i / 8 < bits.Length && (bits[i / 8] & (1 << (i % 8))) != 0;
        }

        /// <summary>Marks the cells around a point; an infinite radius shows the whole submap.</summary>
        public void Reveal(ZoneMap map, Entities.Position3 at, double radius = RevealRadius)
        {
            int size = (map.Width * map.Height + 7) / 8;
            if (!_seen.TryGetValue(map.Id, out byte[] bits)) _seen[map.Id] = bits = new byte[size];
            else if (bits.Length < size) { Array.Resize(ref bits, size); _seen[map.Id] = bits; }
            for (int r = 0; r < map.Height; r++)
                for (int c = 0; c < map.Width; c++)
                {
                    int i = r * map.Width + c, bit = 1 << (i % 8);
                    if ((bits[i / 8] & bit) != 0 || !(ZoneMap.Distance(map.Center(c, r), at) <= radius)) continue;
                    bits[i / 8] |= (byte)bit;
                    Version++;
                }
        }

        /// <summary>For the save file.</summary>
        public Dictionary<string, string> Write()
        {
            var all = new Dictionary<string, string>(StringComparer.Ordinal);
            foreach (KeyValuePair<string, byte[]> e in _seen) all[e.Key] = Convert.ToBase64String(e.Value);
            return all;
        }

        /// <summary>From the save file; damaged entries count as not seen.</summary>
        public void Read(Dictionary<string, string> all)
        {
            _seen.Clear();
            Version++;
            if (all == null) return;
            foreach (KeyValuePair<string, string> e in all)
            {
                try { _seen[e.Key] = Convert.FromBase64String(e.Value ?? ""); }
                catch (FormatException) { }
            }
        }
    }
}
