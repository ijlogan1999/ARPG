using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;

namespace DrownedStar.Editor.Art
{
    /// <summary>Photographs every model of the game beside the hero, once with the angle and distance of the game's camera and once from near, under one neutral light. Pictures go to Logs/compare.</summary>
    public static class ArtCompare
    {
        private const string Hero = "Assets/Prefabs/Characters/occult_scholar_hero.prefab", Out = "Logs/compare";

        /// <summary>Batch entry point (needs a graphics device). "-only text" keeps the prefabs whose path contains the text.</summary>
        public static void Render()
        {
            Directory.CreateDirectory(Out);
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-only");
            string only = at >= 0 ? args[at + 1] : "";
            string[] all = AssetDatabase.FindAssets("t:Prefab", new[] { ArtPipeline.PrefabFolder }).Select(AssetDatabase.GUIDToAssetPath).Where(p => p != Hero && p.Contains(only)).OrderBy(p => p, StringComparer.Ordinal).ToArray();
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Camera cam = Stage();
            var hero = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Hero));
            Dress(hero);
            var lines = new List<string>();
            foreach (string path in all)
            {
                var go = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path));
                try { lines.Add(Shoot(cam, hero, go, path)); }
                catch (Exception e) { Debug.LogError("[Compare] " + path + ": " + e.Message); }
                finally { UnityEngine.Object.DestroyImmediate(go); }
            }
            File.WriteAllLines(Out + "/list.tsv", lines);
            Debug.Log("[Compare] " + lines.Count + " of " + all.Length + " photographed");
        }

        private static string Shoot(Camera cam, GameObject hero, GameObject go, string path)
        {
            Renderer[] shown = go.GetComponentsInChildren<Renderer>().Where(r => r.enabled && !(r is ParticleSystemRenderer)).ToArray();
            if (shown.Length == 0) return path + "\tnothing to see";
            Bounds b = shown[0].bounds;
            foreach (Renderer r in shown) b.Encapsulate(r.bounds);
            go.transform.position += new Vector3(-b.min.x + 0.6f, -b.min.y, -b.center.z);
            b.center += new Vector3(-b.min.x + 0.6f, -b.min.y, -b.center.z);
            hero.transform.SetPositionAndRotation(new Vector3(-0.3f, 0, 0), Quaternion.Euler(0, 180, 0));
            go.transform.RotateAround(b.center, Vector3.up, go.GetComponentInChildren<SkinnedMeshRenderer>() != null ? 180 : 0);
            string name = path.Substring(ArtPipeline.PrefabFolder.Length + 1).Replace(".prefab", "").Replace('/', '_');
            Vector3 middle = new(Mathf.Min(b.center.x, 3) * 0.6f, Mathf.Min(b.center.y, 2.5f), 0);
            float size = Mathf.Max(2, b.size.magnitude);
            View(cam, middle, 50, 200, 30, Mathf.Max(16, size * 1.6f), name + "_game");
            View(cam, new Vector3(middle.x, Mathf.Max(0.95f, middle.y), 0), 12, 195, 30, Mathf.Max(4.6f, size * 2.1f), name + "_near");
            int level0 = go.GetComponentInChildren<LODGroup>() is { } g ? g.GetLODs()[0].renderers.Where(r => r != null).Sum(Tris) : shown.Sum(Tris);
            return string.Join("\t", name, level0, b.size.ToString("F1"), shown.SelectMany(r => r.sharedMaterials).Where(m => m != null).Select(m => m.name).Distinct().Count());
        }

        private static int Tris(Renderer r)
        {
            Mesh m = r is SkinnedMeshRenderer s ? s.sharedMesh : r.TryGetComponent(out MeshFilter f) ? f.sharedMesh : null;
            return m == null ? 0 : Enumerable.Range(0, m.subMeshCount).Sum(i => (int)m.GetIndexCount(i) / 3);
        }

        private static void View(Camera cam, Vector3 at, float pitch, float yaw, float fov, float distance, string name)
        {
            cam.fieldOfView = fov;
            Quaternion turn = Quaternion.Euler(pitch, yaw - 180, 0);
            cam.transform.SetPositionAndRotation(at - turn * Vector3.forward * distance, turn);
            ArtPreview.Capture(cam, Out + "/" + name + ".png", 960, 600);
        }

        // The model holds all clothes at once; here she wears what she starts the game with.
        private static void Dress(GameObject hero)
        {
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>(HeroStage.HeroStageBuild.Json);
            var gear = new Game.HeroStage.HeroGear(Game.HeroStage.HeroFile.Read(json.text), hero.GetComponentsInChildren<SkinnedMeshRenderer>(true));
            gear.Wear(new[] { "base_tweed_jacket", "base_worn_oxfords", "base_satchel_strap", "chained_folio" });
            foreach (Light l in hero.GetComponentsInChildren<Light>(true)) l.enabled = gear.Shows(l.name);
        }

        private static Camera Stage()
        {
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            Exposure e = profile.Add<Exposure>(true);
            e.mode.value = ExposureMode.Fixed;
            e.fixedExposure.value = 12.5f;
            profile.Add<VisualEnvironment>(true).skyType.value = (int)SkyType.Gradient;
            GradientSky sky = profile.Add<GradientSky>(true);
            sky.top.value = new Color(0.35f, 0.42f, 0.5f);
            sky.middle.value = new Color(0.5f, 0.52f, 0.52f);
            sky.bottom.value = new Color(0.2f, 0.2f, 0.2f);
            sky.skyIntensityMode.value = SkyIntensityMode.Exposure;
            sky.exposure.value = 11.5f;
            var v = new GameObject("Volume").AddComponent<Volume>();
            v.isGlobal = true;
            v.sharedProfile = profile;
            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.gameObject.AddComponent<HDAdditionalLightData>();
            sun.lightUnit = LightUnit.Lux;
            sun.intensity = 20000;
            sun.shadows = LightShadows.Soft;
            sun.transform.rotation = Quaternion.Euler(42, 35, 0);
            GameObject ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
            ground.transform.localScale = Vector3.one * 20;
            var m = new Material(Shader.Find("HDRP/Lit"));
            m.SetColor("_BaseColor", new Color(0.32f, 0.32f, 0.32f));
            m.SetFloat("_Smoothness", 0.2f);
            ground.GetComponent<Renderer>().sharedMaterial = m;
            var cam = new GameObject("Camera").AddComponent<Camera>();
            cam.gameObject.AddComponent<HDAdditionalCameraData>();
            cam.farClipPlane = 400;
            return cam;
        }
    }
}
