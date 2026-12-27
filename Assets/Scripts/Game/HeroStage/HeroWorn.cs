using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace DrownedStar.Game.HeroStage
{
    /// <summary>
    /// The hero as a body of the real game: the game's own animator moves the bones, this adds what follows them (coat, book, chain,
    /// corrective shapes, eyes) and shows what is worn. The test yard has its own driver, <see cref="HeroStage"/>.
    /// </summary>
    public sealed class HeroWorn : MonoBehaviour
    {
        /// <summary>Her own clips in the game's library.</summary>
        public const string ClipSet = "occult_scholar_hero";

        // The first word found in an item's id decides which piece stands for it until it has a model of its own.
        private static readonly (string slot, string word, string item)[] Looks =
        {
            ("body", "tweed", "base_tweed_jacket"), ("body", "suit", "base_tweed_jacket"), ("body", "pea_coat", "base_tweed_jacket"), ("body", "slicker", "base_tweed_jacket"), ("body", "", "bound_greatcoat"),
            ("hands", "", "bound_glove"),
            ("feet", "oxfords", "base_worn_oxfords"), ("feet", "shoes", "base_worn_oxfords"), ("feet", "galoshes", "base_worn_oxfords"), ("feet", "", "bound_boots"),
            ("belt", "satchel", "base_satchel_strap"), ("belt", "", "bound_belt"),
        };

        [SerializeField] private TextAsset hero;
        [SerializeField] private Vector3 wind = new(0.4f, 0, 0.2f);
        private readonly Dictionary<string, Transform> _bones = new();
        private readonly HashSet<string> _hung = new();
        private HeroSprings _springs;
        private HeroRopes _ropes;
        private HeroTwist _twist;
        private HeroArms _arms;
        private HeroShapes _shapes;
        private HeroFace _face;
        private string _worn;

        /// <summary>What she wears.</summary>
        public HeroGear Gear { get; private set; }

        /// <summary>Set by the prefab builder.</summary>
        public void Wire(TextAsset json) => hero = json;

        /// <summary>The piece that stands for an item of the game, or null when there is none for its slot.</summary>
        public static string LookOf(string slot, string itemId)
        {
            if (itemId == null) return null;
            foreach ((string s, string word, string item) in Looks) if (s == slot && itemId.Contains(word)) return item;
            return null;
        }

        /// <summary>Shows the pieces for what is equipped: base item by slot (canon names), and whether a book is carried.</summary>
        public void Wear(Func<string, string> baseIn, bool book)
        {
            string[] ids = new[] { "body", "hands", "feet", "belt" }.Select(s => LookOf(s, baseIn(s))).Append(book ? "chained_folio" : null).Where(i => i != null).ToArray();
            string key = string.Join(",", ids);
            if (key == _worn) return;
            _worn = key;
            Gear.Wear(ids);
        }

        // In Awake the bones still stand in the bind pose, on which everything below is measured.
        private void Awake()
        {
            foreach (Transform t in GetComponentsInChildren<Transform>(true)) _bones.TryAdd(t.name, t);
            Transform Bone(string id) => _bones.TryGetValue(id, out Transform t) ? t : null;
            HeroFile file = HeroFile.Read(hero.text);
            SkinnedMeshRenderer[] meshes = GetComponentsInChildren<SkinnedMeshRenderer>(true);
            Light[] glows = GetComponentsInChildren<Light>(true); // each is named after the zone it belongs to
            Gear = new HeroGear(file, meshes);
            Gear.Changed += () =>
            {
                foreach (Light l in glows) l.enabled = Gear.Shows(l.name);
                _hung.Clear();
                foreach (HeroBox b in file.boxes ?? Array.Empty<HeroBox>()) if (Gear.Visible.Any(z => z.StartsWith(b.zone))) _hung.Add(b.zone);
                foreach (HeroSpring s in file.springs) if (!string.IsNullOrEmpty(s.shortZone) && Gear.Visible.Any(z => z.StartsWith(s.shortZone))) _hung.Add(s.shortZone);
            };
            Gear.Wear(new[] { "base_tweed_jacket", "base_worn_oxfords", "base_satchel_strap", "chained_folio" }); // what she starts the game with; the menu shows her so
            _springs = new HeroSprings(file, Bone, transform) { Wind = wind, Worn = _hung.Contains };
            _ropes = new HeroRopes(file, Bone, transform);
            _twist = new HeroTwist(Bone, transform);
            Grip = new HeroGrip(Bone);
            _arms = new HeroArms(file, Bone, transform) { Worn = _hung.Contains };
            _springs.Pressed = zone => _arms.On(zone);
            _shapes = new HeroShapes(file, Bone, transform, meshes);
            _face = new HeroFace(transform, Bone, meshes.Where(m => m.sharedMesh.GetBlendShapeIndex("Blink_L") >= 0).ToArray(), file.eyes);
        }

        // The game puts the whole player on a layer of its own; cameras look for volumes on the default one.
        private void Start()
        {
            foreach (Volume v in GetComponentsInChildren<Volume>(true)) v.gameObject.layer = 0;
        }

        private void LateUpdate()
        {
            float dt = Mathf.Max(Time.deltaTime, 1e-4f); // the animator lays the bones anew in every frame, also while the game is paused
            _arms.Look(dt);
            _twist.Tick();
            Grip.Tick(dt);
            _face.Tick(transform.position + transform.forward * 4 + Vector3.up * 1.5f, 0, dt);
            _springs.Floor = transform.position.y;
            _springs.Tick(dt);
            _arms.Tick(1);
            _twist.Tick();
            _shapes.Tick();
            _ropes.Grip = 0;
            _ropes.Tick();
        }

        /// <summary>Her changed hand, closed round what lies in it.</summary>
        public HeroGrip Grip { get; private set; }

        /// <summary>After a jump to another place: nothing swings from the way there.</summary>
        public void Settle() => _springs.Reset();
    }
}
