using DrownedStar.Editor.Art;
using DrownedStar.Game;
using DrownedStar.Game.UI;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;
using UnityEngine.SceneManagement;

namespace DrownedStar.Editor.Levels
{
    /// <summary>Builds the main menu scene: a dark pier, three stands and a lamp over each.</summary>
    public static class MenuBuilder
    {
        /// <summary>The scene this builder writes.</summary>
        public const string ScenePath = "Assets/Scenes/MainMenu.unity";
        private const string VolumePath = "Assets/Settings/Greybox/Menu_Volume.asset";

        /// <summary>Builds and saves the scene.</summary>
        public static void Build(string catalogPath)
        {
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            // After NewScene, which unloads assets that nothing references.
            var views = AssetDatabase.LoadAssetAtPath<ViewCatalog>(catalogPath);
            Look();
            var root = new GameObject("Pier").transform;
            Material planks = GreyboxBuilder.Lit("M_MenuPlanks", new Color(0.12f, 0.1f, 0.08f)), posts = GreyboxBuilder.Lit("M_MenuPosts", new Color(0.08f, 0.07f, 0.06f));
            for (int i = 0; i < 24; i++) GreyboxBuilder.Box(root, "Plank", new Vector3(0, -0.06f, -3 + i * 0.5f), new Vector3(14, 0.12f, 0.46f), planks);
            for (int i = -3; i <= 3; i++) GreyboxBuilder.Box(root, "Post", new Vector3(i * 2.2f, 0.6f, 4), new Vector3(0.24f, 1.4f, 0.24f), posts);

            var stands = new Transform[3];
            var lamps = new Light[3];
            for (int i = 0; i < 3; i++)
            {
                stands[i] = new GameObject("Stand " + i).transform;
                stands[i].SetPositionAndRotation(new Vector3((i - 1) * 2.4f, 0, 0), Quaternion.Euler(0, 180 - (i - 1) * 12, 0));
                lamps[i] = Lamp("Lamp " + i, stands[i].position + new Vector3(-0.8f, 3.6f, -2.4f), stands[i].position + Vector3.up, 55, new Color(1, 0.78f, 0.52f));
                Lamp("Rim " + i, stands[i].position + new Vector3(0.6f, 2.8f, 2.6f), stands[i].position + Vector3.up * 1.3f, 50, new Color(0.45f, 0.85f, 0.9f)).intensity = 4000;
            }

            var camera = new GameObject("Main Camera").AddComponent<Camera>();
            camera.tag = "MainCamera";
            camera.gameObject.AddComponent<HDAdditionalCameraData>();
            camera.gameObject.AddComponent<AudioListener>();
            camera.fieldOfView = 32;
            camera.transform.SetPositionAndRotation(new Vector3(0, 1.2f, -7.2f), Quaternion.Euler(4, 0, 0));

            GameUi ui = GreyboxBuilder.Screens();
            var so = new SerializedObject(new GameObject("Menu").AddComponent<MenuBootstrap>());
            so.FindProperty("views").objectReferenceValue = views;
            so.FindProperty("ui").objectReferenceValue = ui;
            so.FindProperty("menuCamera").objectReferenceValue = camera;
            Fill(so.FindProperty("stands"), stands);
            Fill(so.FindProperty("lamps"), lamps);
            so.ApplyModifiedPropertiesWithoutUndo();
            EditorSceneManager.SaveScene(scene, ScenePath);
        }

        private static void Fill(SerializedProperty list, Object[] values)
        {
            list.arraySize = values.Length;
            for (int i = 0; i < values.Length; i++) list.GetArrayElementAtIndex(i).objectReferenceValue = values[i];
        }

        private static Light Lamp(string name, Vector3 at, Vector3 target, float angle, Color color)
        {
            var l = new GameObject(name).AddComponent<Light>();
            l.type = LightType.Spot;
            l.gameObject.AddComponent<HDAdditionalLightData>();
            l.spotAngle = angle;
            l.range = 14;
            l.color = color;
            l.shadows = LightShadows.Soft;
            l.transform.position = at;
            l.transform.LookAt(target);
            return l;
        }

        private static void Look()
        {
            AssetDatabase.DeleteAsset(VolumePath);
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, VolumePath);
            Exposure exposure = profile.Add<Exposure>(true);
            exposure.mode.value = ExposureMode.Fixed;
            exposure.fixedExposure.value = 6;
            VisualEnvironment env = profile.Add<VisualEnvironment>(true);
            env.skyType.value = (int)SkyType.Gradient;
            GradientSky sky = profile.Add<GradientSky>(true);
            sky.top.value = new Color(0.03f, 0.06f, 0.08f);
            sky.middle.value = new Color(0.08f, 0.16f, 0.17f);
            sky.bottom.value = new Color(0.01f, 0.02f, 0.03f);
            sky.skyIntensityMode.value = SkyIntensityMode.Exposure;
            sky.exposure.value = 6;
            foreach (VolumeComponent c in profile.components) AssetDatabase.AddObjectToAsset(c, profile);
            EditorUtility.SetDirty(profile);
            var volume = new GameObject("Volume").AddComponent<Volume>();
            volume.isGlobal = true;
            volume.sharedProfile = profile;
        }
    }
}
