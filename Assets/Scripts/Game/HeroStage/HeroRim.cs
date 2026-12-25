using UnityEngine;
using UnityEngine.Rendering.HighDefinition;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>
    /// The small light behind and above her as the camera sees her, so that she never sinks into the murk: a cold sheen on the wet stones
    /// round her against which the dark coat stands, and a thin edge on shoulders and hair. It stands for the open sky.
    /// Where a lamp burns behind her it goes over to that side and takes its colour: a black coat gives back so little of the real one that she looked cut out in front of a lit wall.
    /// </summary>
    [DefaultExecutionOrder(210)]
    [RequireComponent(typeof(Light))]
    public sealed class HeroRim : MonoBehaviour
    {
        [SerializeField] private Transform hero;
        [SerializeField] private Camera eye;
        [SerializeField, Tooltip("Metres behind her and above her chest")] private Vector2 away = new(2.86f, 1.3f);
        [SerializeField, Tooltip("Degrees by which it stands to the side of straight behind her (minus: left in the picture), so that it runs across the folds, and how strong it is")] private Vector2 aside = new(-40, 3.8f);
        [SerializeField, Tooltip("Metres it keeps from a wall")] private float clear = 1.5f;
        [SerializeField, Tooltip("The lamp that may stand behind her")] private Light lamp;
        [SerializeField, Tooltip("Metres from the lamp in which she is wholly in its light, and where that ends")] private Vector2 reach = new(3.2f, 7);
        [SerializeField, Tooltip("Metres from her towards the lamp and above her chest, and how much stronger it is there")] private Vector3 warm = new(1.6f, 1.0f, 3);
        [SerializeField, Tooltip("Least angle in degrees between the warm light and the way straight behind her: from there no edge would be lit")] private float beside = 70;
        [SerializeField, Tooltip("How far the warm light reaches: to her, not to the stones, or the puddle would show a second lamp")] private float brief = 2.8f;
        [SerializeField, Tooltip("How much less yellow it is than the lamp: black wool turns tobacco brown soon enough")] private float pale = 1.2f;
        [SerializeField, Tooltip("Metres from the camera to her between which this light grows to its full strength, and what is left of it close by: there it burned her brow white and turned leather to chalk")] private Vector3 grow = new(3.4f, 8, 0.10f);
        [SerializeField, Tooltip("Metres from the camera to her below which the lamp draws a finer shadow: with the coarse one the edges on cloth and skin look combed")] private float close = 7;
        private Light _light;
        private HDAdditionalLightData _shade;
        private float _full, _cold, _long;
        private int _fine;

        /// <summary>Set by the scene builder.</summary>
        public void Wire(Transform body, Camera lens, Light gas) { hero = body; eye = lens; lamp = gas; }

        private void LateUpdate() => Follow();

        /// <summary>Goes to its place for the camera as it stands now.</summary>
        public void Follow()
        {
            if (hero == null || eye == null) return;
            if (_light == null) { _light = GetComponent<Light>(); _full = _light.intensity; _cold = _light.colorTemperature; _long = _light.range; }
            int fine = (hero.position - eye.transform.position).magnitude < close ? 2048 : 1024;
            if (fine != _fine && lamp != null && (_shade != null || lamp.TryGetComponent(out _shade))) _shade.SetShadowResolution(_fine = fine);
            Vector3 back = Vector3.ProjectOnPlane(hero.position - eye.transform.position, Vector3.up).normalized;
            Vector3 chest = hero.position + Vector3.up * 1.3f, way = Vector3.up * away.y + Quaternion.Euler(0, aside.x, 0) * back * away.x;
            float lit = 0;
            if (lamp != null && lamp.isActiveAndEnabled)
            {
                Vector3 to = Vector3.ProjectOnPlane(lamp.transform.position - hero.position, Vector3.up);
                lit = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(reach.y, reach.x, to.magnitude)) * Mathf.SmoothStep(0, 1, Mathf.InverseLerp(-0.25f, 0.35f, Vector3.Dot(to.normalized, back)));
                float turn = Vector3.SignedAngle(back, to, Vector3.up), wide = Mathf.Max(Mathf.Abs(turn), beside);
                way = Vector3.Lerp(way, Quaternion.Euler(0, turn < 0 ? -wide : wide, 0) * back * Mathf.Min(warm.x, to.magnitude) + Vector3.up * warm.y, lit);
            }
            _light.range = Mathf.Lerp(_long, brief, lit);
            _light.colorTemperature = Mathf.Lerp(_cold, lamp != null ? lamp.colorTemperature * pale : _cold, lit);
            float full = _full * Mathf.Lerp(aside.y, warm.z, lit) * Mathf.Lerp(grow.z, 1, Mathf.InverseLerp(grow.x, grow.y, (chest - eye.transform.position).magnitude));
            float far = way.magnitude, room = far;
            // Close to a wall it comes nearer to her and fades, or it would burn a spot into the bricks.
            if (Physics.Raycast(chest, way / far, out RaycastHit wall, far + 3 * clear, 1, QueryTriggerInteraction.Ignore))
                room = Mathf.Clamp(wall.distance - clear / Mathf.Max(0.3f, -Vector3.Dot(way / far, wall.normal)), 0, far);
            transform.position = chest + way * (room / far);
            transform.rotation = Quaternion.LookRotation(hero.position + Vector3.up * 0.95f - transform.position);
            _light.intensity = full * Mathf.SmoothStep(0, 1, room / far);
        }
    }
}
