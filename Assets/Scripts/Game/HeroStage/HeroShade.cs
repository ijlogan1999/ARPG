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
        private const int Most = 64, Waves = 8;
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

        private static readonly int Balls = Shader.PropertyToID("_Balls"), Count = Shader.PropertyToID("_Count"), LampAt = Shader.PropertyToID("_LampAt"), Middle = Shader.PropertyToID("_Middle"),
            Pond = Shader.PropertyToID("_Pond"), PondSize = Shader.PropertyToID("_PondSize"), Rings = Shader.PropertyToID("_Rings");
        private readonly Vector4[] _balls = new Vector4[Most], _rings = new Vector4[Waves]; // a ring: x and z of its middle, age in seconds, strength
        private readonly Transform[] _feet = new Transform[4]; // left ankle and toes, right ankle and toes
        private Vector2 _bore;
        private float _next;
        private int _ring;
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
            for (int i = 0; i < 4; i++) _feet[i] = stage.Bone((i < 2 ? "Left" : "Right") + (i % 2 == 0 ? "Foot" : "Toes"));
            for (int i = 0; i < Waves; i++) _rings[i] = new Vector4(0, 0, 100, 0);
            void Dressed()
            {
                string[] worn = stage.Gear.Visible.ToArray();
                _bare.Clear();
                foreach (string zone in _of.Select(q => q.zone).Where(z => z != null).Distinct()) if (!Array.Exists(worn, z => z.StartsWith(zone))) _bare.Add(zone);
            }
            stage.Gear.Changed += Dressed;
            Dressed();
        }

        private void LateUpdate()
        {
            Follow();
            if (_block != null && stage.Feet != null) Stir(Time.deltaTime);
        }

        // Each foot that comes down in a puddle or leaves it sends out a ring; while she stands there her weight sends small ones.
        private void Stir(float dt)
        {
            for (int i = 0; i < Waves; i++) _rings[i].z += dt;
            Vector2 bears = stage.Feet.Borne;
            for (int i = 0; i < 2; i++)
            {
                if (bears[i] > 0.5f == _bore[i] > 0.5f) continue;
                Ring(i, bears[i] > 0.5f ? 1 : 0.6f, bears[i] > 0.5f ? 0.45f : 0.8f);
            }
            _bore = bears;
            if ((_next -= dt) > 0) return;
            _next = UnityEngine.Random.Range(0.7f, 1.5f);
            Ring(UnityEngine.Random.value < 0.5f ? 0 : 1, 0.45f, 0.35f);
        }

        private void Ring(int foot, float strength, float ahead)
        {
            Transform a = _feet[2 * foot], b = _feet[2 * foot + 1];
            if (a == null || b == null) return;
            Vector3 at = Vector3.Lerp(a.position, b.position, ahead);
            if (HeroGround.Water(at) < 0.006f || Mathf.Min(a.position.y - 0.10f, b.position.y) > 0.06f) return;
            _rings[_ring] = new Vector4(at.x, at.z, 0, strength);
            _ring = (_ring + 1) % Waves;
        }

        /// <summary>For pictures: rings that were sent out a moment ago.</summary>
        public void Still()
        {
            if (_block == null) return;
            for (int i = 0; i < Waves; i++) _rings[i].z = 100;
            for (int i = 0; i < 2; i++) { Ring(i, 0.7f, 0.45f); _rings[(_ring + Waves - 1) % Waves].z = 0.16f + 0.13f * i; Ring(i, 0.5f, 0.35f); _rings[(_ring + Waves - 1) % Waves].z = 0.42f + 0.1f * i; }
            _next = 100;
            Follow();
        }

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
            _block.SetTexture(Pond, HeroGround.Map != null ? HeroGround.Map : Texture2D.blackTexture);
            _block.SetVector(PondSize, HeroGround.Measure);
            _block.SetVectorArray(Rings, _rings);
            _patch.SetPropertyBlock(_block);
        }
    }
}
