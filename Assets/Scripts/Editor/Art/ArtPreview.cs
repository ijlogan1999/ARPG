using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;

namespace DrownedStar.Editor.Art
{
    /// <summary>Renders screenshots of the built prefabs to Logs/previews for a visual check.</summary>
    public static class ArtPreview
    {
        /// <summary>Batch entry point (needs a graphics device: do not pass -nographics).</summary>
        [MenuItem("Drowned Star/Art/Render Previews")]
        public static void Render()
        {
            Directory.CreateDirectory("Logs/previews");
            Sheet("characters", 1.6f, new[]
            {
                "Characters/occult_scholar", "Characters/gunfighter", "Characters/zealot", "Characters/npc_dutch_calloway",
                "Characters/npc_adelaide_voss", "Characters/npc_townsfolk_male",
            }, new Vector3(0, 1.4f, 8.5f), new Vector3(0, 0.95f, 0));
            Sheet("creatures", 2.4f, new[]
            {
                "Creatures/enemy_tidebound_dockhand", "Creatures/enemy_congregation_gunman", "Creatures/enemy_blighted_heifer",
                "Creatures/enemy_lath_crawler", "Creatures/enemy_elite_wreck_captain", "Creatures/enemy_boss_tide_bishop",
            }, new Vector3(0, 2.6f, 12.5f), new Vector3(0, 1.1f, 0));
            Sheet("buildings", 15f, new[]
            {
                "Environment/Town/EN_Harbor_Building_House_2Storey", "Environment/Town/EN_Harbor_Building_Hotel_3Storey",
                "Environment/Town/EN_Harbor_Building_Shop_2Storey",
            }, new Vector3(-14, 22, 46), new Vector3(0, 5, 0));
        }

        private static void Sheet(string name, float spacing, string[] prefabs, Vector3 cameraPos, Vector3 lookAt)
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            Exposure exposure = profile.Add<Exposure>(true);
            exposure.mode.value = ExposureMode.Fixed;
            exposure.fixedExposure.value = 12.5f;
            VisualEnvironment env = profile.Add<VisualEnvironment>(true);
            env.skyType.value = (int)SkyType.Gradient;
            GradientSky sky = profile.Add<GradientSky>(true);
            sky.top.value = new Color(0.35f, 0.42f, 0.5f);
            sky.middle.value = new Color(0.5f, 0.52f, 0.52f);
            sky.bottom.value = new Color(0.2f, 0.2f, 0.2f);
            sky.skyIntensityMode.value = SkyIntensityMode.Exposure;
            sky.exposure.value = 11.5f;
            var volume = new GameObject("Volume").AddComponent<Volume>();
            volume.isGlobal = true;
            volume.sharedProfile = profile;

            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.gameObject.AddComponent<HDAdditionalLightData>();
            sun.lightUnit = LightUnit.Lux;
            sun.intensity = 20000;
            sun.shadows = LightShadows.Soft;
            sun.transform.rotation = Quaternion.Euler(42, 205, 0);

            GameObject ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
            ground.transform.localScale = Vector3.one * 20;
            var gm = new Material(Shader.Find("HDRP/Lit"));
            gm.SetColor("_BaseColor", new Color(0.32f, 0.32f, 0.32f));
            gm.SetFloat("_Smoothness", 0.2f);
            ground.GetComponent<Renderer>().sharedMaterial = gm;

            for (int i = 0; i < prefabs.Length; i++)
            {
                string path = ArtPipeline.PrefabFolder + "/" + prefabs[i] + ".prefab";
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (prefab == null) throw new FileNotFoundException(path);
                var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
                go.transform.position = new Vector3((i - (prefabs.Length - 1) / 2f) * spacing, 0, 0);
            }

            var cam = new GameObject("Camera").AddComponent<Camera>();
            cam.gameObject.AddComponent<HDAdditionalCameraData>();
            cam.fieldOfView = 35;
            cam.farClipPlane = 300;
            cam.transform.position = cameraPos;
            cam.transform.LookAt(lookAt);
            Capture(cam, "Logs/previews/" + name + ".png", 1920, 1080);
        }

        /// <summary>Renders a camera to a PNG; several passes let HDRP's sky and history settle.</summary>
        public static void Capture(Camera cam, string file, int width, int height)
        {
            var rt = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            cam.targetTexture = rt;
            for (int i = 0; i < 8; i++) cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(width, height, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            tex.Apply();
            File.WriteAllBytes(file, tex.EncodeToPNG());
            RenderTexture.active = null;
            cam.targetTexture = null;
            Object.DestroyImmediate(rt);
            Object.DestroyImmediate(tex);
            Debug.Log("[ArtPreview] wrote " + file);
        }
    }
}
