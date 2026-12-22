using UnityEngine;

namespace DrownedStar.Game.World
{
    /// <summary>
    /// A place in a boss's arena that its fight needs: <c>centre</c>, <c>brazier</c>, <c>drum</c>, <c>salt</c>, or
    /// <c>add:</c> and the tag or enemy id of the adds that appear there. Its lights belong to it.
    /// </summary>
    public sealed class ArenaPoint : MonoBehaviour
    {
        [SerializeField] private string kind;

        /// <summary>What it is.</summary>
        public string Kind { get => kind; set => kind = value; }
    }
}
