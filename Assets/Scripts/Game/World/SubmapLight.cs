using UnityEngine;

namespace DrownedStar.Game.World
{
    /// <summary>The sun or moon of a zone with rooms below the ground: how much of it reaches each submap.</summary>
    [RequireComponent(typeof(Light))]
    public sealed class SubmapLight : MonoBehaviour
    {
        [SerializeField] private float[] share = { 1 };
        private Light _light;
        private float _full;

        /// <summary>Share of the full light per submap.</summary>
        public void Configure(params float[] shares) => share = shares;

        /// <summary>Where the player is.</summary>
        public int Submap { get; set; }
        /// <summary>True where so little of it arrives that the player carries a light.</summary>
        public bool Gloomy => share[Mathf.Min(Submap, share.Length - 1)] < 0.6f;
        /// <summary>How much a boss leaves of it, 0 to 1.</summary>
        public float Dim { get; set; } = 1;

        private void Awake()
        {
            _light = GetComponent<Light>();
            _full = _light.intensity;
        }

        private void LateUpdate() => _light.intensity = _full * share[Mathf.Min(Submap, share.Length - 1)] * Dim;
    }
}
