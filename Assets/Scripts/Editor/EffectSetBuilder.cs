using System.IO;
using DrownedStar.Game.Vfx;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.HighDefinition;

namespace DrownedStar.Editor
{
    /// <summary>Makes the materials of all effects from the shaders in Assets/Shaders and the pictures of tools/vfx/atlas.py.</summary>
    public static class EffectSetBuilder
    {
        private const string Folder = "Assets/Settings/Effects", Art = "Assets/Art/VFX";

        /// <summary>Builds or updates the set.</summary>
        public static EffectSet Create()
        {
            Texture2D atlas = Import(Art + "/T_EffectAtlas.png", true);
            Material cover = Particle("M_Fx_Cover", atlas, 0, 10), add = Particle("M_Fx_Add", atlas, 0, 1), hue = Particle("M_Fx_Hue", atlas, 1, 1);
            Material ground = Make("M_Fx_Ground", "DrownedStar/Ground"), solid = Make("M_Fx_HueSolid", "DrownedStar/Hue Solid"), paper = Make("M_Fx_Paper", "HDRP/Lit"), rim = Make("M_Fx_Rim", "DrownedStar/Rim");
            paper.SetFloat("_Smoothness", 0.25f);
            HDMaterial.ValidateMaterial(paper);
            string path = Folder + "/EffectSet.asset";
            var set = AssetDatabase.LoadAssetAtPath<EffectSet>(path);
            if (set == null) AssetDatabase.CreateAsset(set = ScriptableObject.CreateInstance<EffectSet>(), path);
            set.Set(cover, add, hue, ground, solid, paper, rim);
            EditorUtility.SetDirty(set);
            return set;
        }

        /// <summary>A puddle for the decal projector; three outlines.</summary>
        public static Material Puddle(int index)
        {
            Material m = Make("M_Puddle_" + (index + 1), "HDRP/Decal");
            m.SetTexture("_BaseColorMap", Import(Art + "/T_Puddle_" + (index + 1) + ".png", true));
            m.SetTexture("_MaskMap", Import(Art + "/T_PuddleMask.png", false));
            m.SetFloat("_AffectAlbedo", 1);
            m.SetFloat("_AffectNormal", 0);
            m.SetFloat("_AffectAO", 0);
            m.SetFloat("_AffectMetal", 0);
            m.SetFloat("_AffectSmoothness", 1);
            m.SetFloat("_MaskBlendSrc", 0); // opacity from the outline
            m.SetFloat("_SmoothnessRemapMin", 0);
            m.SetFloat("_SmoothnessRemapMax", 0.97f);
            m.SetColor("_BaseColor", new Color(1, 1, 1, 0.8f));
            HDMaterial.ValidateMaterial(m);
            EditorUtility.SetDirty(m);
            return m;
        }

        private static Material Particle(string name, Texture2D atlas, float hue, float destination)
        {
            Material m = Make(name, "DrownedStar/Effect");
            m.SetTexture("_MainTex", atlas);
            m.SetFloat("_Hue", hue);
            m.SetFloat("_Dst", destination);
            return m;
        }

        private static Material Make(string name, string shader)
        {
            if (!AssetDatabase.IsValidFolder(Folder)) AssetDatabase.CreateFolder("Assets/Settings", "Effects");
            Shader s = Shader.Find(shader);
            if (s == null) throw new FileNotFoundException("no shader " + shader);
            string path = Folder + "/" + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) AssetDatabase.CreateAsset(m = new Material(s), path);
            m.shader = s;
            EditorUtility.SetDirty(m);
            return m;
        }

        private static Texture2D Import(string path, bool color)
        {
            var i = (TextureImporter)AssetImporter.GetAtPath(path);
            if (i.wrapMode != TextureWrapMode.Clamp || i.sRGBTexture != color || i.textureCompression != TextureImporterCompression.CompressedHQ)
            {
                i.wrapMode = TextureWrapMode.Clamp;
                i.sRGBTexture = color;
                i.alphaSource = TextureImporterAlphaSource.FromInput;
                i.alphaIsTransparency = false;
                i.textureCompression = TextureImporterCompression.CompressedHQ;
                i.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }
    }
}
