using DrownedStar.Core.Data;
using Unity.Cinemachine;
using UnityEngine;

namespace DrownedStar.Game.World
{
    /// <summary>
    /// What the follow camera looks at: the player plus a little look-ahead toward the cursor. Also zooms and shakes.
    /// Every number comes from constants.camera and constants.feedback.screen_shake.
    /// </summary>
    public sealed class CameraRig : MonoBehaviour
    {
        private ConstantsCamera _cfg;
        private Transform _player;
        private CinemachineFollow _body;
        private CinemachineCamera _camera;
        private Quaternion _rotation;
        private Vector3 _ahead, _aheadVelocity;
        private float _distance, _wanted, _zoomVelocity;
        private float _amplitude, _duration, _frequency, _shakeLeft;

        /// <summary>Distance the camera is moving to (m).</summary>
        public float WantedDistance => _wanted;
        /// <summary>Shake strength multiplier (settings: screen_shake_intensity).</summary>
        public float ShakeIntensity { get; set; } = 1;
        /// <summary>True while the camera shakes.</summary>
        public bool IsShaking => _shakeLeft > 0;

        /// <summary>Creates the rig and makes the camera follow it.</summary>
        public static CameraRig Create(CinemachineCamera camera, Transform player, ConstantsCamera cfg)
        {
            var rig = new GameObject("Camera Target").AddComponent<CameraRig>();
            rig._cfg = cfg;
            rig._player = player;
            rig._camera = camera;
            rig._body = camera.GetComponent<CinemachineFollow>();
            rig._rotation = Quaternion.Euler((float)cfg.PitchDeg, (float)cfg.YawDeg, 0);
            rig._distance = rig._wanted = (float)cfg.DistanceDefault;
            rig.transform.position = player.position;
            camera.Follow = rig.transform;
            return rig;
        }

        private void OnEnable() => CinemachineCore.CameraUpdatedEvent.AddListener(ApplyShake);
        private void OnDisable() => CinemachineCore.CameraUpdatedEvent.RemoveListener(ApplyShake);

        /// <summary>Zooms by wheel steps (positive = closer).</summary>
        public void Zoom(float steps) =>
            _wanted = Mathf.Clamp(_wanted - steps * (float)_cfg.ZoomStep, (float)_cfg.DistanceMin, (float)_cfg.DistanceMax);

        /// <summary>Moves the target. Call once per frame after the player moved.</summary>
        public void Tick(Vector3 aim, float dt)
        {
            Vector3 toCursor = aim - _player.position;
            toCursor.y = 0;
            Vector3 ahead = Vector3.ClampMagnitude(toCursor * (float)_cfg.LookaheadRatio, (float)_cfg.LookaheadMax);
            _ahead = Vector3.SmoothDamp(_ahead, ahead, ref _aheadVelocity, (float)_cfg.LookaheadSmoothTime, Mathf.Infinity, dt);
            transform.position = _player.position + _ahead;
            _distance = Mathf.SmoothDamp(_distance, _wanted, ref _zoomVelocity, (float)_cfg.ZoomSmoothTime, Mathf.Infinity, dt);
            _body.FollowOffset = _rotation * Vector3.back * _distance + Vector3.up;
            if (_shakeLeft > 0) _shakeLeft -= dt;
        }

        /// <summary>Goes to the player at once instead of gliding there (after a jump to another place).</summary>
        public void Cut()
        {
            _ahead = _aheadVelocity = Vector3.zero;
            transform.position = _player.position;
            _camera.PreviousStateIsValid = false;
        }

        /// <summary>Starts a shake; a weaker one never cuts a stronger one short.</summary>
        public void Shake(float amplitude, float duration, float frequency)
        {
            amplitude *= ShakeIntensity;
            if (amplitude <= 0 || (_shakeLeft > 0 && _amplitude * _shakeLeft / _duration > amplitude)) return;
            _amplitude = amplitude;
            _duration = _shakeLeft = duration;
            _frequency = frequency;
        }

        // After the brain placed the camera, so follow damping does not swallow the shake.
        private void ApplyShake(CinemachineBrain brain)
        {
            if (_shakeLeft <= 0) return;
            float t = Time.time * _frequency, a = _amplitude * _shakeLeft / _duration;
            Transform c = brain.transform;
            c.position += (c.right * (Mathf.PerlinNoise(t, 0.3f) - 0.5f) + c.up * (Mathf.PerlinNoise(0.7f, t) - 0.5f)) * (2 * a);
        }
    }
}
