using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>
    /// The eye gets used to the lamp: with the camera close to her and she right under it the picture gets darker, or a black coat is grey there.
    /// From the game's camera nothing changes, or the yard would pump while she walks.
    /// </summary>
    [DefaultExecutionOrder(221)]
    public sealed class HeroIris : MonoBehaviour
    {
        [SerializeField] private Transform hero;
        [SerializeField] private Camera eye;
        [SerializeField] private Light lamp;
        [SerializeField] private Volume film;
        [SerializeField, Tooltip("Metres from the lamp to her chest: where the eye is wholly used to it, and where that begins")] private Vector2 used = new(1.7f, 3.4f);
        [SerializeField, Tooltip("Stops by which the picture is darker then")] private float stops = 1;
        private Exposure _exposure;
        private float _full;

        /// <summary>Set by the scene builder.</summary>
        public void Wire(Transform body, Camera lens, Light gas, Volume volume) { hero = body; eye = lens; lamp = gas; film = volume; }

        private void LateUpdate() => Follow();

        /// <summary>Takes the value for the camera as it stands now.</summary>
        public void Follow()
        {
            if (hero == null || eye == null || lamp == null || film == null) return;
            if (_exposure == null)
            {
                if (!film.profile.TryGet(out _exposure)) return; // a copy that lives as long as the scene runs
                _full = _exposure.fixedExposure.value;
            }
            float lit = lamp.isActiveAndEnabled ? Mathf.SmoothStep(0, 1, Mathf.InverseLerp(used.y, used.x, Vector3.Distance(lamp.transform.position, hero.position + Vector3.up * 1.3f))) : 0;
            _exposure.fixedExposure.value = _full + stops * lit * (1 - HeroFar.Away(hero.position, eye));
        }
    }
}
