using UnityEngine;

namespace DrownedStar.Game.Animation
{
    /// <summary>
    /// Brings the left hand onto the shaft the right hand holds. Clips are shared by bodies of different build, so
    /// the second hand ends a little beside the shaft; this closes the gap after the clip has played. A left hand
    /// that is nowhere near the shaft is left alone.
    /// </summary>
    [DefaultExecutionOrder(150)]
    public sealed class SecondHand : MonoBehaviour
    {
        [SerializeField] private Transform _right, _upper, _lower, _hand, _palm;
        [SerializeField] private Vector3 _from, _to; // the shaft, in the space of the right hand
        [SerializeField] private float _near = 0.16f, _far = 0.36f;

        /// <summary>Called by the builder of the prefab.</summary>
        public void Set(Transform right, Transform upper, Transform lower, Transform hand, Transform palm, Vector3 from, Vector3 to)
        {
            _right = right; _upper = upper; _lower = lower; _hand = hand; _palm = palm; _from = from; _to = to;
        }

        private void LateUpdate()
        {
            Vector3 a = _right.TransformPoint(_from), b = _right.TransformPoint(_to), palm = _palm.position, d = b - a;
            Vector3 goal = a + d * Mathf.Clamp01(Vector3.Dot(palm - a, d) / d.sqrMagnitude);
            float weight = Mathf.InverseLerp(_far, _near, Vector3.Distance(goal, palm));
            if (weight <= 0) return;
            Reach(_hand.position + (goal - palm) * Mathf.SmoothStep(0, 1, weight));
        }

        /// <summary>Two bones, the elbow stays in its plane and the hand keeps its turn.</summary>
        private void Reach(Vector3 target)
        {
            Quaternion turn = _hand.rotation;
            Vector3 s = _upper.position, e = _lower.position, h = _hand.position;
            float l1 = Vector3.Distance(s, e), l2 = Vector3.Distance(e, h), reach = Mathf.Clamp(Vector3.Distance(s, target), Mathf.Abs(l1 - l2) + 0.01f, (l1 + l2) * 0.998f);
            Vector3 to = (target - s).normalized, side = Vector3.ProjectOnPlane(e - s, to).normalized;
            if (side == Vector3.zero) return;
            float cos = Mathf.Clamp((l1 * l1 + reach * reach - l2 * l2) / (2 * l1 * reach), -1, 1);
            Vector3 elbow = s + (to * cos + side * Mathf.Sqrt(1 - cos * cos)) * l1;
            _upper.rotation = Quaternion.FromToRotation(e - s, elbow - s) * _upper.rotation;
            _lower.rotation = Quaternion.FromToRotation(_hand.position - _lower.position, s + to * reach - _lower.position) * _lower.rotation;
            _hand.rotation = turn;
        }
    }
}
