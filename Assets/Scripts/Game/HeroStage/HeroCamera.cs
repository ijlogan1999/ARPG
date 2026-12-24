using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>The camera of the game (50 degrees down, 45 round, wheel zooms) and a close one that turns round her with the mouse.</summary>
    [RequireComponent(typeof(Camera))]
    public sealed class HeroCamera : MonoBehaviour
    {
        [Header("As in constants.json")]
        [SerializeField] private float pitch = 50, yaw = 45, fov = 30, distance = 22, nearest = 16, farthest = 26, zoomStep = 2;
        [SerializeField] private float zoomSmooth = 0.15f, followSmooth = 0.12f, lookAhead = 0.2f, lookAheadMax = 2, lookAheadSmooth = 0.3f;
        [Header("Close")]
        [SerializeField] private float closeFov = 32, closeDistance = 2.6f, closeNearest = 0.42f, closeFarthest = 6, mouse = 0.16f;

        private Camera _camera;
        private float _want, _zoom, _zoomSpeed, _blend, _orbitYaw, _orbitPitch = 6, _closeWant, _closeNow, _closeSpeed;
        private Vector3 _at, _atSpeed, _ahead, _aheadSpeed, _eyes;

        /// <summary>True while the close camera is on.</summary>
        public bool Close { get; private set; }
        /// <summary>The camera itself.</summary>
        public Camera Lens => _camera != null ? _camera : _camera = GetComponent<Camera>();
        /// <summary>Her eyes as seen from her feet; the close camera looks there when it is near.</summary>
        public Vector3 Eyes { get; set; } = new(0, 1.7f, 0);
        /// <summary>Direction of W on the ground.</summary>
        public Vector3 Forward => Quaternion.Euler(0, transform.eulerAngles.y, 0) * Vector3.forward;

        /// <summary>Starts at her without a flight.</summary>
        public void Begin(Vector3 hero)
        {
            _want = _zoom = distance;
            _closeWant = _closeNow = closeDistance;
            _at = hero;
            _eyes = Eyes;
            _ahead = _aheadSpeed = _atSpeed = Vector3.zero;
            _blend = Close ? 1 : 0;
            Aim(hero);
        }

        /// <summary>Changes between both cameras.</summary>
        public void Toggle(float heroYaw)
        {
            Close = !Close;
            if (Close) _orbitYaw = heroYaw + 180 + 24;
        }

        /// <summary>Sets the close camera directly, for tests.</summary>
        public void Orbit(float round, float down, float away) { _orbitYaw = round; _orbitPitch = down; _closeWant = _closeNow = away; }

        /// <summary>Follows her.</summary>
        public void Tick(Vector3 hero, in HeroIntent wish, bool grabbed, float dt)
        {
            if (Close)
            {
                if (grabbed) { _orbitYaw += wish.Look.x * mouse; _orbitPitch = Mathf.Clamp(_orbitPitch - wish.Look.y * mouse, -25, 70); }
                _closeWant = Mathf.Clamp(_closeWant * Mathf.Pow(0.86f, wish.Zoom), closeNearest, closeFarthest);
            }
            else _want = Mathf.Clamp(_want - wish.Zoom * zoomStep, nearest, farthest);
            if (dt <= 0) { Aim(hero); return; }
            _zoom = Mathf.SmoothDamp(_zoom, _want, ref _zoomSpeed, zoomSmooth, 1e4f, dt);
            // when her head goes down, as in a roll, the close camera backs away, or it would be inside her
            float room = Mathf.InverseLerp(1.5f, 1.1f, Eyes.y) * closeDistance;
            _closeNow = Mathf.SmoothDamp(_closeNow, Mathf.Max(_closeWant, room), ref _closeSpeed, room > _closeNow ? 0.07f : zoomSmooth * 2, 1e4f, dt);
            // the nearer the close camera, the less it may stay behind: at her face a run would carry her out of the picture
            float follow = Close ? followSmooth * Mathf.InverseLerp(closeNearest, closeDistance, _closeNow) : followSmooth;
            _at = Vector3.SmoothDamp(_at, hero, ref _atSpeed, follow, 1e4f, dt);
            _eyes = Vector3.Lerp(_eyes, Eyes, 1 - Mathf.Exp(-6 * dt));
            Vector3 off = Vector3.zero;
            if (!Close && Ground(wish.Pointer, hero.y, out Vector3 cursor)) off = Vector3.ClampMagnitude((cursor - hero) * lookAhead, lookAheadMax);
            _ahead = Vector3.SmoothDamp(_ahead, off, ref _aheadSpeed, lookAheadSmooth, 1e4f, dt);
            _blend = Mathf.MoveTowards(_blend, Close ? 1 : 0, dt / 0.7f);
            Aim(hero);
        }

        /// <summary>Where the cursor touches the ground.</summary>
        public bool Ground(Vector2 pointer, float height, out Vector3 at)
        {
            Ray r = Lens.ViewportPointToRay(new Vector3(pointer.x, pointer.y, 0));
            at = default;
            if (r.direction.y > -0.01f) return false;
            at = r.GetPoint((height - r.origin.y) / r.direction.y);
            return true;
        }

        private void Aim(Vector3 hero)
        {
            Quaternion game = Quaternion.Euler(pitch, yaw, 0), near = Quaternion.Euler(_orbitPitch, _orbitYaw, 0);
            Vector3 gameAt = _at + _ahead + Vector3.up - game * Vector3.forward * _zoom;
            Vector3 feet = new(_at.x, hero.y, _at.z), back = near * Vector3.back;
            // walls hold the close camera off (layer Default; the ground and low things are on another one)
            float room = Physics.SphereCast(feet + Vector3.up * 1.4f, 0.15f, back, out RaycastHit wall, _closeNow, 1, QueryTriggerInteraction.Ignore) ? wall.distance : _closeNow;
            // near her face the camera looks at the face, further away at the whole figure
            Vector3 nearAt = feet + Vector3.Lerp(_eyes + Vector3.down * 0.03f, Vector3.up * 0.98f, Mathf.InverseLerp(0.5f, 3.4f, room)) + back * room;
            nearAt.y = Mathf.Max(nearAt.y, hero.y + 0.08f);
            float b = _blend * _blend * (3 - 2 * _blend);
            transform.SetPositionAndRotation(Vector3.Lerp(gameAt, nearAt, b), Quaternion.Slerp(game, near, b));
            Lens.fieldOfView = Mathf.Lerp(fov, closeFov, b);
            Lens.nearClipPlane = Mathf.Lerp(0.5f, 0.05f, b);
        }
    }
}
