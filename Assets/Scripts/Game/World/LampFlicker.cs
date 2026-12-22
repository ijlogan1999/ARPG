using UnityEngine;

namespace DrownedStar.Game.World
{
    /// <summary>A flame that is not steady (ART_DIRECTION light table). Haven lamps do not have this: they never flicker.</summary>
    [RequireComponent(typeof(Light))]
    public sealed class LampFlicker : MonoBehaviour
    {
        [SerializeField] private float amount = 0.1f;
        [SerializeField] private float speed = 3;
        private Light _light;
        private float _intensity, _offset;

        /// <summary>Sets the share of the light that comes and goes.</summary>
        public void Configure(float newAmount) => amount = newAmount;

        private void Awake()
        {
            _light = GetComponent<Light>();
            _intensity = _light.intensity;
            _offset = transform.position.x * 3.1f + transform.position.z * 7.7f;
        }

        private void Update() => _light.intensity = _intensity * (1 + amount * (Mathf.PerlinNoise(Time.time * speed, _offset) * 2 - 1));
    }
}
