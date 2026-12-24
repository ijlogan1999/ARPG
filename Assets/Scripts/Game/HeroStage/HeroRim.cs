using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>
    /// The small light behind and above her as the camera sees her, so that she never sinks into the murk: a cold sheen on the wet stones
    /// round her against which the dark coat stands, and a thin edge on shoulders and hair. It stands for the open sky; no lamp, no glow.
    /// </summary>
    [DefaultExecutionOrder(210)]
    [RequireComponent(typeof(Light))]
    public sealed class HeroRim : MonoBehaviour
    {
        [SerializeField] private Transform hero;
        [SerializeField] private Camera eye;
        [SerializeField, Tooltip("Metres behind her and above her chest")] private Vector2 away = new(2.1f, 1.75f);
        [SerializeField, Tooltip("Metres it keeps from a wall")] private float clear = 1.5f;
        private Light _light;
        private float _full;

        /// <summary>Set by the scene builder.</summary>
        public void Wire(Transform body, Camera lens) { hero = body; eye = lens; }

        private void LateUpdate() => Follow();

        /// <summary>Goes to its place for the camera as it stands now.</summary>
        public void Follow()
        {
            if (hero == null || eye == null) return;
            if (_light == null) { _light = GetComponent<Light>(); _full = _light.intensity; }
            Vector3 back = Vector3.ProjectOnPlane(hero.position - eye.transform.position, Vector3.up).normalized;
            Vector3 chest = hero.position + Vector3.up * 1.3f, way = Vector3.up * away.y + back * away.x;
            float far = way.magnitude, room = far;
            // Close to a wall it comes nearer to her and fades, or it would burn a spot into the bricks.
            if (Physics.Raycast(chest, way / far, out RaycastHit wall, far + 3 * clear, 1, QueryTriggerInteraction.Ignore))
                room = Mathf.Clamp(wall.distance - clear / Mathf.Max(0.3f, -Vector3.Dot(way / far, wall.normal)), 0, far);
            transform.position = chest + way * (room / far);
            _light.intensity = _full * Mathf.SmoothStep(0, 1, room / far);
        }
    }
}
