using DrownedStar.Core.Items;
using UnityEngine;

namespace DrownedStar.Game.Items
{
    /// <summary>A generated item lying on the ground (a coloured marker until ground meshes exist).</summary>
    public sealed class LootView : MonoBehaviour
    {
        /// <summary>How close the player must stand to pick an item up.</summary>
        public const float PickupRange = 2.5f;

        /// <summary>How close to the marker the cursor must be to click it (m).</summary>
        public const float ClickRadius = 0.6f;

        public ItemInstance Item { get; private set; }
        public string Label { get; private set; }
        /// <summary>Seconds since it fell.</summary>
        public float Age => Time.time - _born;
        /// <summary>True once it was picked up.</summary>
        public bool Taken { get; set; }
        private float _born;

        /// <summary>Drops the marker near a point; <paramref name="index"/> spreads several drops apart.</summary>
        public static LootView Create(ItemInstance item, string label, Vector3 position, int index, Material material, Transform parent)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = "Loot " + label;
            Destroy(go.GetComponent<Collider>());
            go.transform.SetParent(parent);
            Vector3 offset = Quaternion.Euler(0, index * 137.5f, 0) * Vector3.forward * (0.3f + 0.15f * (index % 5));
            go.transform.SetPositionAndRotation(new Vector3(position.x, 0.2f, position.z) + offset, Quaternion.Euler(0, index * 40, 0));
            go.transform.localScale = new Vector3(0.35f, 0.2f, 0.35f);
            var r = go.GetComponent<Renderer>();
            r.sharedMaterial = material;
            var block = new MaterialPropertyBlock();
            block.SetColor("_UnlitColor", UI.Ui.RarityColor(item));
            r.SetPropertyBlock(block);
            var view = go.AddComponent<LootView>();
            view.Item = item;
            view.Label = label;
            view._born = Time.time;
            return view;
        }
    }
}
