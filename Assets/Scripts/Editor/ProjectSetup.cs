using System.IO;
using System.Reflection;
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
            FixHdrpConfiguration();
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

        // The checks of HDRP's own setup window (Window > Rendering > HDRP Wizard) that apply without ray tracing or VR.
        // The window has no public API, so its private "IsXCorrect" / "FixX" pairs are called by name.
        private static readonly string[] HdrpChecks =
        {
            "HdrpAssetGraphicsUsed", "HdrpGlobalSettingsUsed", "DefaultVolumeProfile", "DiffusionProfile", "ColorSpace",
            "Lightmap", "Shadow", "Shadowmask", "MigratableAssets", "HdrpAssetQualityUsed", "SRPBatcher",
        };

        /// <summary>Batch entry point: runs HDRP's configuration checks, fixes what fails and throws if a check still fails.</summary>
        [MenuItem("Drowned Star/Setup/Fix HDRP Configuration")]
        public static void FixHdrpConfiguration()
        {
            const BindingFlags any = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
            System.Type type = System.Type.GetType("UnityEditor.Rendering.HighDefinition.HDWizard, Unity.RenderPipelines.HighDefinition.Editor", true);
            ScriptableObject wizard = ScriptableObject.CreateInstance(type);
            try
            {
                foreach (string name in HdrpChecks)
                {
                    MethodInfo check = type.GetMethod("Is" + name + "Correct", any) ?? throw new System.MissingMethodException(type.Name, name);
                    if ((bool)check.Invoke(wizard, null)) { Debug.Log("[ProjectSetup] HDRP check " + name + ": ok"); continue; }
                    MethodInfo fix = type.GetMethod("Fix" + name, any) ?? throw new System.MissingMethodException(type.Name, "Fix" + name);
                    fix.Invoke(wizard, new object[] { false });
                    if (!(bool)check.Invoke(wizard, null)) throw new System.InvalidOperationException("HDRP check " + name + " still fails after its fix");
                    Debug.Log("[ProjectSetup] HDRP check " + name + ": fixed");
                }
            }
            finally { Object.DestroyImmediate(wizard); }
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
