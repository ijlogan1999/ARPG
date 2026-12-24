using System;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace DrownedStar.Editor.HeroStage
{
    /// <summary>
    /// One command from the files in place to the finished stage:
    /// Unity -batchmode -projectPath ... -executeMethod DrownedStar.Editor.HeroStage.HeroStageBuild.All -quit
    /// Model, textures, clips and hero.json can be exchanged at any time; nothing here knows their contents, only their names.
    /// </summary>
    public static class HeroStageBuild
    {
        public const string Hero = "Assets/Art/Characters/occult_scholar_hero";
        public const string Model = Hero + "/occult_scholar_hero.fbx";
        public const string Textures = Hero + "/Textures";
        public const string Materials = Hero + "/Materials";
        public const string Json = Hero + "/hero.json";
        public const string ClipsJson = Hero + "/clips.json";
        public const string Settings = "Assets/Settings/HeroStage";
        public const string SetArt = "Assets/Art/HeroStage";
        public const string ScenePath = "Assets/Scenes/HeroStage.unity";

        /// <summary>Imports what lies in the hero's folder and builds the scene anew.</summary>
        [MenuItem("Drowned Star/Hero Stage/Rebuild")]
        public static void All()
        {
            Step("textures", () => HeroImport.TextureSettings(Textures, 4096));
            Step("materials", HeroMaterials.Build);
            Step("model", HeroImport.ModelSettings);
            Step("clips", HeroImport.ClipSettings);
            Step("set", HeroSet.ImportArt);
            Step("scene", HeroSceneBuilder.Build);
        }

        /// <summary>Only the hero: textures, materials, model, clips.</summary>
        [MenuItem("Drowned Star/Hero Stage/Import hero")]
        public static void Import()
        {
            Step("textures", () => HeroImport.TextureSettings(Textures, 4096));
            Step("materials", HeroMaterials.Build);
            Step("model", HeroImport.ModelSettings);
            Step("clips", HeroImport.ClipSettings);
        }

        /// <summary>Only the scene, with whatever is imported.</summary>
        [MenuItem("Drowned Star/Hero Stage/Rebuild scene")]
        public static void Scene()
        {
            Step("materials", HeroMaterials.Build);
            Step("set", HeroSet.ImportArt);
            Step("scene", HeroSceneBuilder.Build);
        }

        private static void Step(string name, Action work)
        {
            var clock = System.Diagnostics.Stopwatch.StartNew();
            try { work(); }
            catch (Exception e)
            {
                Debug.LogError("[HeroStage] " + name + " failed: " + e);
                if (Application.isBatchMode) EditorApplication.Exit(3);
                throw;
            }
            AssetDatabase.SaveAssets();
            Debug.Log("[HeroStage] " + name + " done in " + (clock.ElapsedMilliseconds / 1000f).ToString("0.0") + " s");
        }

        /// <summary>Creates a folder of the project with all folders above it.</summary>
        public static void Folder(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            Folder(Path.GetDirectoryName(path).Replace('\\', '/'));
            AssetDatabase.CreateFolder(Path.GetDirectoryName(path).Replace('\\', '/'), Path.GetFileName(path));
        }

        /// <summary>Writes an asset over the one that is there, so that references to it stay alive.</summary>
        public static T Keep<T>(T made, string path) where T : UnityEngine.Object
        {
            T old = AssetDatabase.LoadAssetAtPath<T>(path);
            if (old == null) { AssetDatabase.CreateAsset(made, path); return made; }
            string name = old.name;
            EditorUtility.CopySerialized(made, old);
            old.name = name;
            EditorUtility.SetDirty(old);
            UnityEngine.Object.DestroyImmediate(made);
            return old;
        }
    }
}
