using DrownedStar.Core.Entities;
using DrownedStar.Core.Items;
using DrownedStar.Game.Skills;
using UnityEngine;

namespace DrownedStar.Game.Items
{
    /// <summary>A generated item lying on the ground: the weapon itself or a wrapped parcel, and a beam of light for the good ones.</summary>
    public sealed class LootView : MonoBehaviour
    {
        /// <summary>How close the player must stand to pick an item up.</summary>
        public const float PickupRange = 2.5f;

        /// <summary>How close to the marker the cursor must be to click it (m).</summary>
        public const float ClickRadius = 0.6f;

        private const float DropSeconds = 0.35f, Lies = 0.08f;

        public ItemInstance Item { get; private set; }
        public string Label { get; private set; }
        /// <summary>Seconds since it fell.</summary>
        public float Age => Time.time - _born;
        /// <summary>True once it was picked up.</summary>
        public bool Taken { get; set; }
        private float _born, _width;
        private Transform _thing;
        private LineRenderer _beam;

        /// <summary>Drops the item near a point; <paramref name="index"/> spreads several drops apart.</summary>
        public static LootView Create(ItemInstance item, string itemClass, string label, Vector3 position, int index, ViewCatalog views, Material light, Transform parent)
        {
            var go = new GameObject("Loot " + label);
            go.transform.SetParent(parent);
            Vector3 offset = Quaternion.Euler(0, index * 137.5f, 0) * Vector3.forward * (0.3f + 0.15f * (index % 5));
            go.transform.SetPositionAndRotation(new Vector3(position.x, 0.05f, position.z) + offset, Quaternion.Euler(0, index * 40, 0));
            var view = go.AddComponent<LootView>();
            view.Item = item;
            view.Label = label;
            view._born = Time.time;
            Color color = UI.Ui.RarityColor(item);
            view._thing = view.Shape(itemClass, color, views);

            float height = item.Kind == ItemKind.QuestItem || item.Rarity == RarityIds.Unique ? 4.5f : item.Rarity == RarityIds.Rare ? 2.6f
                : item.Rarity == RarityIds.Magic || item.Kind == ItemKind.Rite || item.Kind == ItemKind.Glyph ? 1.1f : 0;
            if (height <= 0) return view;
            view._width = height > 4 ? 0.5f : height > 2 ? 0.3f : 0.17f;
            view._beam = new GameObject("Beam").AddComponent<LineRenderer>();
            view._beam.transform.SetParent(go.transform, false);
            view._beam.sharedMaterial = light;
            view._beam.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            view._beam.positionCount = 2;
            view._beam.SetPositions(new[] { go.transform.position, go.transform.position + Vector3.up * height });
            view._beam.startColor = color;
            view._beam.endColor = new Color(color.r, color.g, color.b, 0);
            return view;
        }

        private Transform Shape(string itemClass, Color color, ViewCatalog views)
        {
            GameObject model = itemClass != null ? views.PropPrefab(itemClass) : null;
            Transform t = new GameObject("Thing").transform;
            t.SetParent(transform, false);
            if (model != null)
            {
                Transform m = Instantiate(model, t).transform;
                foreach (Collider c in m.GetComponentsInChildren<Collider>()) Destroy(c);
                m.localRotation = Quaternion.Euler(0, 0, 90); // on its side
                m.localScale *= 1.6f; // it must be seen from the camera's height
                return t;
            }
            // Brown paper and a string in the colour of its worth.
            Material paper = views.Effects.Paper;
            RiteEffects.Solid(PrimitiveType.Cube, "Paper", new Color(0.36f, 0.27f, 0.17f), new Vector3(0.34f, 0.15f, 0.26f), t, paper);
            RiteEffects.Solid(PrimitiveType.Cube, "String", color, new Vector3(0.35f, 0.16f, 0.035f), t, paper);
            RiteEffects.Solid(PrimitiveType.Cube, "String", color, new Vector3(0.035f, 0.161f, 0.27f), t, paper);
            return t;
        }

        private void Update()
        {
            float fall = Mathf.Clamp01(Age / DropSeconds);
            _thing.localPosition = Vector3.up * (Lies + Mathf.Sin(fall * Mathf.PI) * 0.7f);
            if (_beam != null) _beam.widthMultiplier = _width * fall * (1 + 0.12f * Mathf.Sin(Time.time * 2.4f));
        }
    }
}
