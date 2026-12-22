using UnityEngine;

namespace DrownedStar.Game.World
{
    /// <summary>Spawns one monster pack (a pack template id from enemies.json) when the scene starts.</summary>
    public sealed class PackSpawnPoint : MonoBehaviour
    {
        [SerializeField] private string template = "pk_dockhand_shamble";
        [SerializeField] private int level = 1;

        public string Template => template;
        public int Level => level;

        /// <summary>Sets the point up from code (scene builders).</summary>
        public void Configure(string packTemplate, int monsterLevel) { template = packTemplate; level = monsterLevel; }
    }
}
