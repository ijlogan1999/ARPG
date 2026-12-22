using System.Collections.Generic;
using DrownedStar.Core.Entities;
using DrownedStar.Game.Util;
using UnityEngine;

namespace DrownedStar.Game.World
{
    /// <summary>A level marker the AI can query (cover, water, wall and corner anchors, lights, hazards).</summary>
    public sealed class AiMarker : MonoBehaviour
    {
        [SerializeField] private AiMarkerKind kind;
        [SerializeField] private float radius = 1;

        private static readonly List<AiMarker> Active = new List<AiMarker>();

        /// <summary>Every enabled marker.</summary>
        public static IReadOnlyList<AiMarker> All => Active;
        public AiMarkerKind Kind => kind;
        public float Radius => radius;
        public Position3 Position => transform.position.ToCore();

        /// <summary>Sets the marker up from code (scene builders).</summary>
        public void Configure(AiMarkerKind markerKind, float markerRadius) { kind = markerKind; radius = markerRadius; }

        private void OnEnable() => Active.Add(this);
        private void OnDisable() => Active.Remove(this);
    }
}
