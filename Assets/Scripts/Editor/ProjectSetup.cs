using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;

namespace DrownedStar.Editor
{
    /// <summary>One-time, repeatable project configuration (swarm/UNITY_SETUP.md). Safe to run again.</summary>
    public static class ProjectSetup
    {
        private const string SettingsFolder = "Assets/Settings";
        private const string PipelinePath = SettingsFolder + "/HDRP_DrownedStar.asset";

        /// <summary>Batch entry point: applies player, editor and HDRP settings.</summary>
        [MenuItem("Drowned Star/Setup/Apply Project Settings")]
        public static void Apply()
        {
            PlayerSettings.companyName = "Drowned Star";
            PlayerSettings.productName = "Project Drowned Star";
            PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.SetApiCompatibilityLevel(NamedBuildTarget.Standalone, ApiCompatibilityLevel.NET_Standard);
            EditorSettings.serializationMode = SerializationMode.ForceText;
            VersionControlSettings.mode = "Visible Meta Files";
            UseInputSystemPackage();
            AssignPipeline();
            AssetDatabase.SaveAssets();
            Debug.Log("[ProjectSetup] done; pipeline = " + GraphicsSettings.defaultRenderPipeline);
        }

        // There is no public API for "Active Input Handling". 1 = Input System package only; applies on next launch.
        private static void UseInputSystemPackage()
        {
            Object asset = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/ProjectSettings.asset")[0];
            var so = new SerializedObject(asset);
            SerializedProperty handler = so.FindProperty("activeInputHandler");
            if (handler == null) throw new System.InvalidOperationException("ProjectSettings has no activeInputHandler");
            handler.intValue = 1;
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        private static void AssignPipeline()
        {
            Directory.CreateDirectory(SettingsFolder);
            var pipeline = AssetDatabase.LoadAssetAtPath<HDRenderPipelineAsset>(PipelinePath);
            if (pipeline == null)
            {
                pipeline = ScriptableObject.CreateInstance<HDRenderPipelineAsset>();
                AssetDatabase.CreateAsset(pipeline, PipelinePath);
            }
            GraphicsSettings.defaultRenderPipeline = pipeline;
            int current = QualitySettings.GetQualityLevel();
            for (int i = 0; i < QualitySettings.names.Length; i++)
            {
                QualitySettings.SetQualityLevel(i, false);
                QualitySettings.renderPipeline = pipeline;
            }
            QualitySettings.SetQualityLevel(current, false);
        }
    }
}
