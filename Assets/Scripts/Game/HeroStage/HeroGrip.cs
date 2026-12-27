using System;
using System.Collections.Generic;
using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>
    /// Closes the changed hand round what lies in it. Its fingers are longer than those the clips were made for, so each
    /// joint bends until the finger touches the grip; measured once, in the bind pose.
    /// </summary>
    public sealed class HeroGrip
    {
        private const float Reach = 0.021f, Most = 88, Step = 2, Speed = 7; // grip and half a finger, metres; degrees; per second
        private static readonly string[] Fingers = { "Index", "Middle", "Ring", "Little", "Thumb" };
        private static readonly string[] Joints = { "Proximal", "Intermediate", "Distal" };

        private readonly List<(Transform Bone, Quaternion Closed)> _joints = new List<(Transform, Quaternion)>();
        private readonly Transform _socket;

        /// <summary>0..1: how far the hand is closed.</summary>
        public float Closed { get; private set; }

        /// <summary>Call while the bones stand in the bind pose.</summary>
        public HeroGrip(Func<string, Transform> bone)
        {
            _socket = bone("prop_r");
            Transform index = bone("RightIndexProximal"), little = bone("RightLittleProximal");
            if (_socket == null || index == null || little == null) return;
            Vector3 along = (little.position - index.position).normalized;
            foreach (string finger in Fingers)
            {
                Transform[] chain = Array.ConvertAll(Joints, j => bone("Right" + finger + j));
                if (Array.Exists(chain, t => t == null)) continue;
                Quaternion[] rest = Array.ConvertAll(chain, t => t.localRotation);
                float last = Vector3.Distance(chain[1].position, chain[2].position) * 0.8f;
                Vector3 tip = chain[2].InverseTransformPoint(chain[2].position + (chain[2].position - chain[1].position).normalized * last);
                for (int i = 0; i < chain.Length; i++)
                {
                    Vector3 End() => i + 1 < chain.Length ? chain[i + 1].position : chain[2].TransformPoint(tip);
                    Vector3 way = End() - chain[i].position, to = Off(chain[i].position, along);
                    Vector3 axis = finger == "Thumb" ? Vector3.Cross(way, to).normalized : along * Mathf.Sign(Vector3.Dot(Vector3.Cross(way, to), along));
                    float most = finger == "Thumb" ? 35 : Most;
                    for (float a = 0; a < most && Gap(chain[i].position, End(), along) > Reach; a += Step) chain[i].Rotate(axis, Step, Space.World);
                }
                for (int i = 0; i < chain.Length; i++) _joints.Add((chain[i], chain[i].localRotation));
                for (int i = 0; i < chain.Length; i++) chain[i].localRotation = rest[i];
            }
        }

        // From a point to the line of the grip.
        private Vector3 Off(Vector3 p, Vector3 along) => Vector3.ProjectOnPlane(_socket.position - p, along);

        // The nearest a part of a finger comes to that line.
        private float Gap(Vector3 a, Vector3 b, Vector3 along)
        {
            Vector3 p = Off(a, along), d = Vector3.ProjectOnPlane(b - a, along);
            float t = Mathf.Clamp01(Vector3.Dot(p, d) / Mathf.Max(d.sqrMagnitude, 1e-8f));
            return (p - d * Mathf.Max(t, 0.35f)).magnitude;
        }

        /// <summary>After the clips: closes the hand while something is in it.</summary>
        public void Tick(float dt)
        {
            bool holds = false;
            if (_socket != null) foreach (Transform t in _socket) holds |= t.gameObject.activeSelf;
            Closed = Mathf.MoveTowards(Closed, holds ? 1 : 0, dt * Speed);
            if (Closed <= 0) return;
            float w = Mathf.SmoothStep(0, 1, Closed);
            foreach ((Transform bone, Quaternion closed) in _joints) bone.localRotation = Quaternion.Slerp(bone.localRotation, closed, w);
        }
    }
}
