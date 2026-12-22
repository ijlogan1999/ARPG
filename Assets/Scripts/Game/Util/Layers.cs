using UnityEngine;

namespace DrownedStar.Game.Util
{
    /// <summary>Physics layers. Actors sit on "Ignore Raycast" so bodies never block sight lines or projectiles.</summary>
    public static class Layers
    {
        /// <summary>Unity's built-in "Ignore Raycast" layer.</summary>
        public const int Actors = 2;

        /// <summary>Moves an object and its children to a layer.</summary>
        public static void Set(GameObject root, int layer)
        {
            foreach (Transform t in root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = layer;
        }
    }
}
