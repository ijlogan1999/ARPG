using DrownedStar.Core.Entities;
using UnityEngine;

namespace DrownedStar.Game.Util
{
    /// <summary>Position3 and Vector3 conversions (ARCHITECTURE 4, rule 5).</summary>
    public static class CoreConversions
    {
        /// <summary>Core position to Unity vector.</summary>
        public static Vector3 ToUnity(this Position3 p) => new Vector3(p.X, p.Y, p.Z);

        /// <summary>Unity vector to Core position.</summary>
        public static Position3 ToCore(this Vector3 v) => new Position3(v.x, v.y, v.z);
    }
}
