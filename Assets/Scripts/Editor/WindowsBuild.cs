using System;
using System.IO;
using System.Linq;
using DrownedStar.Game.Vfx;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace DrownedStar.Editor
{
    /// <summary>Makes the Windows version in Builds/Windows (batch: -executeMethod DrownedStar.Editor.WindowsBuild.Build).</summary>
    public static class WindowsBuild
    {
        private const string Folder = "Builds/Windows", Exe = "ProjectDrownedStar.exe";

        /// <summary>Batch entry point.</summary>
        [MenuItem("Drowned Star/Build/Windows")]
        public static void Build()
        {
            IncludeShader(SanityDistortion.ShaderName);
            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x); // IL2CPP needs a module that is not installed
            PlayerSettings.SetManagedStrippingLevel(NamedBuildTarget.Standalone, ManagedStrippingLevel.Disabled); // the data loader and HDRP registration use reflection
            AssetDatabase.SaveAssets();
            BuildReport report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray(),
                locationPathName = Folder + "/" + Exe,
                target = BuildTarget.StandaloneWindows64,
            });
            if (report.summary.result != BuildResult.Succeeded) throw new BuildFailedException("Windows build: " + report.summary.result + ", " + report.summary.totalErrors + " errors");
            int files = CopyData(Folder + "/" + Path.GetFileNameWithoutExtension(Exe) + "_Data/Data");
            Debug.Log("[WindowsBuild] done: " + report.summary.totalSize / 1048576 + " MB in " + report.summary.totalTime.TotalMinutes.ToString("0.0") + " min, " + files + " data files");
        }

        // The game reads its JSON from Application.dataPath + "/Data", which a build does not contain by itself.
        private static int CopyData(string to)
        {
            if (Directory.Exists(to)) Directory.Delete(to, true);
            string from = Path.GetFullPath("Assets/Data");
            int n = 0;
            foreach (string file in Directory.GetFiles(from, "*.json", SearchOption.AllDirectories))
            {
                string name = Path.GetFullPath(file).Substring(from.Length + 1);
                if (name.StartsWith("_schemas", StringComparison.Ordinal)) continue;
                string target = Path.Combine(to, name);
                Directory.CreateDirectory(Path.GetDirectoryName(target));
                File.Copy(file, target);
                n++;
            }
            return n;
        }

        // Found by name only, so Unity would leave it out.
        private static void IncludeShader(string name)
        {
            Shader shader = Shader.Find(name) ?? throw new BuildFailedException("no shader " + name);
            var so = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset")[0]);
            SerializedProperty list = so.FindProperty("m_AlwaysIncludedShaders");
            for (int i = 0; i < list.arraySize; i++) if (list.GetArrayElementAtIndex(i).objectReferenceValue == shader) return;
            list.InsertArrayElementAtIndex(list.arraySize);
            list.GetArrayElementAtIndex(list.arraySize - 1).objectReferenceValue = shader;
            so.ApplyModifiedPropertiesWithoutUndo();
        }
    }
}
