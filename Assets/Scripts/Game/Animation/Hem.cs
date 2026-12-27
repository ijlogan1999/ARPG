using UnityEngine;

namespace DrownedStar.Game.Animation
{
    /// <summary>
    /// Coats, skirts and aprons below the hips. Every bone of the hem goes where the legs take the cloth, and trails behind on a spring.
    /// It gives way outward and sideways only, never toward the legs, so nothing comes through that did not before.
    /// </summary>
    [DefaultExecutionOrder(160)]
    public sealed class Hem : MonoBehaviour
    {
        private const float Damp = 0.45f, Drag = 2.4f, Step = 1f / 60, Jump = 0.7f, Sudden = 60;
        [SerializeField] private Transform _hips;
        [SerializeField] private Renderer[] _skins;
        [SerializeField] private Transform[] _bones, _follow; // four to follow for each bone
        [SerializeField] private float[] _weights, _drop;     // how far below the hips, in metres
        [SerializeField] private Vector3[] _at;               // of the bone, in the space of what it follows
        [SerializeField] private Quaternion[] _turn;
        [SerializeField] private float _height;               // of the hips above the ground
        private Vector3[] _was, _off, _speed, _pace;
        private bool _started;

        /// <summary>Called by the builder of the prefab, in the bind pose.</summary>
        public void Set(Transform hips, Renderer[] skins, Transform[] bones, Transform[] follow, float[] weights)
        {
            _hips = hips; _skins = skins; _bones = bones; _follow = follow; _weights = weights;
            _at = new Vector3[follow.Length]; _turn = new Quaternion[follow.Length]; _drop = new float[bones.Length];
            _height = hips.position.y - transform.position.y;
            for (int i = 0; i < bones.Length; i++)
            {
                _drop[i] = hips.position.y - bones[i].position.y;
                for (int j = 4 * i; j < 4 * i + 4; j++)
                {
                    _at[j] = follow[j].InverseTransformPoint(bones[i].position);
                    _turn[j] = Quaternion.Inverse(follow[j].rotation) * bones[i].rotation;
                }
            }
        }

        private void Awake()
        {
            int n = _bones.Length;
            _was = new Vector3[n]; _off = new Vector3[n]; _speed = new Vector3[n]; _pace = new Vector3[n];
        }

        private void OnEnable() => _started = false;

        private bool Seen()
        {
            foreach (Renderer r in _skins) if (r != null && r.isVisible) return true;
            return false;
        }

        private void LateUpdate()
        {
            float dt = Mathf.Min(Time.deltaTime, 0.1f);
            bool swings = Seen();
            Vector3 hips = _hips.position;
            // Somebody who lies or kneels: the cloth lies too.
            float free = Mathf.InverseLerp(0.45f, 0.85f, (hips.y - transform.position.y) / _height);
            for (int i = 0; i < _bones.Length; i++)
            {
                Vector3 goal = Vector3.zero;
                Quaternion turn = default, first = Quaternion.identity;
                for (int j = 4 * i; j < 4 * i + 4; j++)
                {
                    float w = _weights[j];
                    if (w <= 0) continue;
                    goal += w * _follow[j].TransformPoint(_at[j]);
                    Quaternion q = _follow[j].rotation * _turn[j];
                    if (j == 4 * i) first = q;
                    if (Quaternion.Dot(q, first) < 0) w = -w;
                    turn = new Quaternion(turn.x + w * q.x, turn.y + w * q.y, turn.z + w * q.z, turn.w + w * q.w);
                }
                turn.Normalize();
                Vector3 off = Vector3.zero;
                if (!_started || !swings || (goal - _was[i]).sqrMagnitude > Jump * Jump) { _speed[i] = _pace[i] = Vector3.zero; }
                else if (dt > 0)
                {
                    off = Swing(i, goal, hips, dt, free);
                }
                else off = _off[i];
                _was[i] = goal;
                _off[i] = off;
                Vector3 hang = goal - hips;
                _bones[i].SetPositionAndRotation(goal + off, Quaternion.FromToRotation(hang, hang + off) * turn);
            }
            _started = true;
        }

        // Seen from the place the legs give it: pushed back when that place speeds up, held back by the air while it moves.
        private Vector3 Swing(int i, Vector3 goal, Vector3 hips, float dt, float free)
        {
            Vector3 off = _off[i], speed = _speed[i], pace = (goal - _was[i]) / dt, push = Vector3.ClampMagnitude((pace - _pace[i]) / dt, Sudden);
            _pace[i] = pace;
            float omega = Mathf.Sqrt(9.81f / Mathf.Max(0.12f, _drop[i])) * 1.9f, most = 0.32f * _drop[i] * free;
            Vector3 outward = goal - hips;
            outward.y = 0;
            outward.Normalize();
            int steps = Mathf.CeilToInt(dt / Step);
            float h = dt / steps;
            for (int s = 0; s < steps; s++)
            {
                speed += h * (-push - Drag * pace - omega * omega * off);
                speed /= 1 + 2 * Damp * omega * h;
                off += h * speed;
                float inward = Vector3.Dot(off, outward);
                if (inward < 0) { off -= inward * outward; speed -= Mathf.Min(0, Vector3.Dot(speed, outward)) * outward; }
                off.y = Mathf.Clamp(off.y, 0, 0.3f * most);
                if (off.sqrMagnitude > most * most) { off = off.normalized * most; speed *= 0.5f; }
            }
            _speed[i] = speed;
            return off;
        }
    }
}
