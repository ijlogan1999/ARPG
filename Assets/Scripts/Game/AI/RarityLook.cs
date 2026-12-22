using System.Collections.Generic;
using DrownedStar.Core.Entities;
using UnityEngine;
using UnityEngine.Rendering;

namespace DrownedStar.Game.AI
{
    /// <summary>What sets magic, rare and unique monsters apart at a glance: size and a light around the edge (ENEMIES.md 3).</summary>
    public static class RarityLook
    {
        private static readonly int Tint = Shader.PropertyToID("_Tint");

        /// <summary>Colour of the edge, or null when the monster looks like any other.</summary>
        public static Color? Edge(MonsterRarity rarity)
        {
            switch (rarity)
            {
                case MonsterRarity.Magic: return new Color(0.3f, 0.52f, 1.0f);
                case MonsterRarity.Rare: return new Color(1.0f, 0.78f, 0.16f);
                case MonsterRarity.Unique: return new Color(0.45f, 1.0f, 0.4f);
                default: return null;
            }
        }

        /// <summary>Dresses a new body. Every skin is drawn a second time with the edge light, on the same bones.</summary>
        public static void Apply(GameObject body, MonsterRarity rarity, Material rim)
        {
            Color? edge = Edge(rarity);
            if (edge == null || rim == null) return;
            if (rarity == MonsterRarity.Magic) body.transform.localScale *= 1.05f;
            else if (rarity == MonsterRarity.Rare) body.transform.localScale *= 1.12f;
            var block = new MaterialPropertyBlock();
            block.SetColor(Tint, edge.Value);
            var twins = new Dictionary<Renderer, Renderer>();
            foreach (SkinnedMeshRenderer skin in body.GetComponentsInChildren<SkinnedMeshRenderer>())
            {
                var twin = new GameObject("Edge light").AddComponent<SkinnedMeshRenderer>();
                twin.transform.SetParent(skin.transform, false);
                twin.sharedMesh = skin.sharedMesh;
                twin.bones = skin.bones;
                twin.rootBone = skin.rootBone;
                twin.localBounds = skin.localBounds;
                var all = new Material[skin.sharedMesh.subMeshCount];
                for (int i = 0; i < all.Length; i++) all[i] = rim;
                twin.sharedMaterials = all;
                twin.shadowCastingMode = ShadowCastingMode.Off;
                twin.receiveShadows = false;
                twin.SetPropertyBlock(block);
                twins[skin] = twin;
            }
            foreach (LODGroup group in body.GetComponentsInChildren<LODGroup>())
            {
                LOD[] lods = group.GetLODs();
                for (int i = 0; i < lods.Length; i++)
                {
                    var with = new List<Renderer>(lods[i].renderers);
                    foreach (Renderer r in lods[i].renderers) if (r != null && twins.TryGetValue(r, out Renderer twin)) with.Add(twin);
                    lods[i].renderers = with.ToArray();
                }
                group.SetLODs(lods);
            }
        }
    }
}
