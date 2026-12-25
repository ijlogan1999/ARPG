using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>Lets her stand on the ground: tells the shader of the same name where her body, coat and book are, as a string of balls.</summary>
    [DefaultExecutionOrder(220)]
    [RequireComponent(typeof(Renderer))]
    public sealed class HeroShade : MonoBehaviour
    {
        private const int Most = 64;
        // from this bone, towards that one, how far (1 = there), radius in metres; the zone it belongs to, or none for the body
        private static readonly (string from, string to, float t, float r, string zone)[] Body =
        {
            ("Head", "Neck", -0.55f, 0.105f, null), ("UpperChest", "Neck", 0.4f, 0.13f, null), ("Chest", "UpperChest", 0.3f, 0.14f, null), ("Hips", "Spine", 0.2f, 0.15f, null),
            ("LeftUpperLeg", "LeftLowerLeg", 0.3f, 0.085f, null), ("LeftUpperLeg", "LeftLowerLeg", 0.7f, 0.07f, null), ("LeftLowerLeg", "LeftFoot", 0.1f, 0.06f, null), ("LeftLowerLeg", "LeftFoot", 0.45f, 0.058f, null), ("LeftLowerLeg", "LeftFoot", 0.8f, 0.05f, null),
            ("LeftFoot", "LeftToes", 0.0f, 0.052f, null), ("LeftFoot", "LeftToes", 0.55f, 0.05f, null), ("LeftFoot", "LeftToes", 1.25f, 0.042f, null),
            ("RightUpperLeg", "RightLowerLeg", 0.3f, 0.085f, null), ("RightUpperLeg", "RightLowerLeg", 0.7f, 0.07f, null), ("RightLowerLeg", "RightFoot", 0.1f, 0.06f, null), ("RightLowerLeg", "RightFoot", 0.45f, 0.058f, null), ("RightLowerLeg", "RightFoot", 0.8f, 0.05f, null),
            ("RightFoot", "RightToes", 0.0f, 0.052f, null), ("RightFoot", "RightToes", 0.55f, 0.05f, null), ("RightFoot", "RightToes", 1.25f, 0.042f, null),
            ("LeftUpperArm", "LeftLowerArm", 0.6f, 0.055f, null), ("LeftLowerArm", "LeftHand", 0.5f, 0.045f, null), ("LeftHand", "LeftLowerArm", -0.3f, 0.045f, null),
            ("RightUpperArm", "RightLowerArm", 0.6f, 0.05f, null), ("RightLowerArm", "RightHand", 0.5f, 0.04f, null), ("RightHand", "RightLowerArm", -0.3f, 0.045f, null),
            ("Folio_2", "Folio_1", -0.6f, 0.13f, "Bound_Folio"),
        };
        private static readonly string[] Tails = { "Coat_F", "Coat_LF", "Coat_L", "Coat_LS", "Coat_LB", "Coat_B", "Coat_E", "Coat_RB" };

        [SerializeField] private HeroStage stage;
        [SerializeField] private Light lamp;
        [SerializeField, Tooltip("Light of the lamp against that of the night at one metre")] private float lampShare = 16;
        [SerializeField] private float half = 2.6f;

        private static readonly int Balls = Shader.PropertyToID("_Balls"), Count = Shader.PropertyToID("_Count"), LampAt = Shader.PropertyToID("_LampAt"), Middle = Shader.PropertyToID("_Middle");
        private readonly Vector4[] _balls = new Vector4[Most];
        private readonly List<(Transform from, Transform to, float t, float r, string zone)> _of = new();
        private readonly HashSet<string> _bare = new(); // zones she does not wear now
        private MaterialPropertyBlock _block;
        private Renderer _patch;

        /// <summary>Set by the scene builder.</summary>
        public void Wire(HeroStage hero, Light gas) { stage = hero; lamp = gas; }

        private void Find()
        {
            _patch = GetComponent<Renderer>();
            _block = new MaterialPropertyBlock();
            foreach ((string from, string to, float t, float r, string zone) in Body)
                if (stage.Bone(from) != null && stage.Bone(to) != null) _of.Add((stage.Bone(from), stage.Bone(to), t, r, zone));
            foreach (string n in Tails)
            {
                // the lower half of a tail: the middle of its last two pieces and its end
                int last = 1;
                while (stage.Bone(n + "_" + (last + 1)) != null) last++;
                Transform a = stage.Bone(n + "_" + (last - 1)), b = stage.Bone(n + "_" + last);
                if (a == null || b == null) continue;
                foreach ((float t, float r) in new[] { (0.35f, 0.095f), (1.0f, 0.09f), (1.45f, 0.08f), (1.8f, 0.06f) }) _of.Add((a, b, t, r, "Bound_Coat"));
            }
            void Dressed()
            {
                string[] worn = stage.Gear.Visible.ToArray();
                _bare.Clear();
                foreach (string zone in _of.Select(q => q.zone).Where(z => z != null).Distinct()) if (!Array.Exists(worn, z => z.StartsWith(zone))) _bare.Add(zone);
            }
            stage.Gear.Changed += Dressed;
            Dressed();
        }

        private void LateUpdate() => Follow();

        /// <summary>Reads the places of all balls again.</summary>
        public void Follow()
        {
            if (stage == null || stage.Gear == null) return;
            if (_block == null) Find();
            int n = 0;
            foreach ((Transform from, Transform to, float t, float r, string zone) in _of)
            {
                if (n == Most || (zone != null && _bare.Contains(zone))) continue;
                Vector3 p = Vector3.LerpUnclamped(from.position, to.position, t);
                _balls[n++] = new Vector4(p.x, p.y, p.z, r);
            }
            Vector3 at = stage.transform.position;
            transform.SetPositionAndRotation(at, Quaternion.identity);
            transform.localScale = new Vector3(2 * half, 0.3f, 2 * half);
            _block.SetVectorArray(Balls, _balls);
            _block.SetFloat(Count, n);
            _block.SetVector(Middle, new Vector4(at.x, at.y, at.z, half));
            Vector3 l = lamp != null ? lamp.transform.position : at + Vector3.up * 100;
            _block.SetVector(LampAt, new Vector4(l.x, l.y, l.z, lamp != null && lamp.isActiveAndEnabled ? lampShare : 0));
            _patch.SetPropertyBlock(_block);
        }
    }
}
