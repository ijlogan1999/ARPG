using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>
    /// Moves the hero with weight: speed is built up and lost, the course bends instead of jumping, and the body turns after the course.
    /// Rolls and blows take their way from the clip.
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    public sealed class HeroMover : MonoBehaviour
    {
        [SerializeField, Tooltip("Metres per second when walking; 0 takes the speed of the clip")] private float walkSpeed;
        [SerializeField, Tooltip("Metres per second when running; 0 takes the speed of the clip")] private float runSpeed;
        [SerializeField] private float walkGain = 5.5f, runGain = 9, brake = 11;
        [SerializeField, Tooltip("Degrees per second the course can bend, standing and at full speed")] private float turnSlow = 720, turnFast = 330;
        [SerializeField, Tooltip("Seconds in which the body follows its course, from standing and once she goes")] private float turnStand = 0.13f, turnSmooth = 0.085f;

        private CharacterController _body;
        private float _speed, _free = 1, _course, _glide, _yaw, _yawSpeed, _fall;

        /// <summary>Metres per second over the ground, as far as walls let her: the legs follow the way really made.</summary>
        public float Speed => _speed * _free;
        /// <summary>Degrees per second the body turns right now.</summary>
        public float Turning => _yawSpeed;
        /// <summary>Degrees the body still has to turn until it looks along its course.</summary>
        public float Ahead => Mathf.DeltaAngle(_yaw, _course);
        /// <summary>Walking and running speed in use.</summary>
        public float Walk { get; private set; } = 1.4f;
        public float Run { get; private set; } = 4.2f;

        /// <summary>Takes the speeds of the clips where nothing else is set.</summary>
        public void Begin(float walk, float run)
        {
            _body = GetComponent<CharacterController>();
            Walk = walkSpeed > 0 ? walkSpeed : walk;
            Run = runSpeed > 0 ? runSpeed : run;
            _yaw = _course = transform.eulerAngles.y;
            _speed = _yawSpeed = 0;
            _free = 1;
        }

        /// <summary>Puts her somewhere without a way there.</summary>
        public void Place(Vector3 at, float yaw)
        {
            _body.enabled = false;
            at.y = HeroGround.Level(at, at.y);
            _fall = 0;
            transform.SetPositionAndRotation(at, Quaternion.Euler(0, yaw, 0));
            _body.enabled = true;
            _yaw = _course = yaw;
            _speed = _yawSpeed = 0;
            _free = 1;
        }

        /// <summary>One step of walking or running. <paramref name="wish"/> is a direction on the ground, length 0..1.</summary>
        public void Step(Vector3 wish, bool run, float dt)
        {
            float want = Mathf.Min(1, wish.magnitude) * (run ? Run : Walk);
            if (want > 0.01f)
            {
                float to = Mathf.Atan2(wish.x, wish.z) * Mathf.Rad2Deg, off = Mathf.DeltaAngle(_course, to);
                // A sharp turn costs speed first; from standing the course is free.
                if (_speed < 0.25f) _course = to;
                else
                {
                    _course += Mathf.Clamp(off, -1, 1) * Mathf.Min(Mathf.Abs(off), Mathf.Lerp(turnSlow, turnFast, _speed / Run) * dt);
                    want *= Mathf.Lerp(1, 0.25f, Mathf.InverseLerp(60, 170, Mathf.Abs(off)));
                }
            }
            // She turns first and then goes: as long as the body looks elsewhere the way stays short, or the legs would cross.
            want *= Mathf.Lerp(1, 0.2f, Mathf.InverseLerp(35, 100, Mathf.Abs(Mathf.DeltaAngle(_yaw, _course))));
            float rate = want > _speed ? (run ? runGain : walkGain) : brake;
            _speed = Mathf.MoveTowards(_speed, want, rate * dt);
            Turn(_course, dt);
            _glide = _course;
            float made = Go(Quaternion.Euler(0, _course, 0) * Vector3.forward * (_speed * dt), dt);
            if (made < 0) return;
            _free = Mathf.MoveTowards(_free, made, 7 * dt);
            if (made < 0.4f) _speed = Mathf.MoveTowards(_speed, Mathf.Min(_speed, Walk), 3 * brake * dt); // head-on into a wall: the run is lost, she still pushes
        }

        /// <summary>One step of a clip that moves her itself: metres right and forward of the body. <paramref name="brakes"/>: a run before it is not cut off, she loses it along her old course.</summary>
        public void Follow(Vector2 way, float yaw, float dt, float keep, bool brakes)
        {
            _course = yaw;
            Turn(yaw, dt);
            Vector3 rest = brakes ? Quaternion.Euler(0, _glide, 0) * Vector3.forward * (_speed * dt) : Vector3.zero;
            Go(Quaternion.Euler(0, _course, 0) * new Vector3(way.x, 0, way.y) + rest, dt);
            if (dt > 0) _speed = Mathf.MoveTowards(_speed, keep, brake * dt);
        }

        private void Turn(float to, float dt)
        {
            if (dt <= 0) return;
            _yaw = Mathf.SmoothDampAngle(_yaw, to, ref _yawSpeed, Mathf.Lerp(turnStand, turnSmooth, _speed / Walk), 900, dt);
            transform.rotation = Quaternion.Euler(0, _yaw, 0);
        }

        // Returns the share of the way that was free, or -1 if it is too short to tell.
        private float Go(Vector3 way, float dt)
        {
            Vector3 before = transform.position;
            if (way.sqrMagnitude > 0) _body.Move(way);
            Vector3 at = transform.position;
            at.y = dt > 0 ? Mathf.SmoothDamp(before.y, HeroGround.Level(at, before.y), ref _fall, 0.07f, 2, dt) : before.y; // the yard is flat but for the puddles
            transform.position = at;
            float wanted = way.magnitude;
            at.y = before.y;
            return wanted > 0.002f ? Mathf.Clamp01((at - before).magnitude / wanted) : -1;
        }
    }
}
