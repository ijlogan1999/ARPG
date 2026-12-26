using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using DrownedStar.Game.Animation;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.HighDefinition;

namespace DrownedStar.Editor.Art
{
    /// <summary>Builds HDRP materials, model material remaps, LOD thresholds, colliders and prefabs from the manifests.</summary>
    public static class ArtPipeline
    {
        public const string MaterialFolder = "Assets/Art/Materials";
        public const string PrefabFolder = "Assets/Prefabs";
        public const string ClipLibraryPath = "Assets/Settings/ClipLibrary.asset";

        /// <summary>Batch entry point: runs the whole pipeline. Throws when an asset is wrong, so batch mode exits non-zero.</summary>
        [MenuItem("Drowned Star/Art/Build Materials and Prefabs")]
        public static void BuildAll()
        {
            ArtManifests man = ArtManifests.Load();
            var problems = new List<string>();
            BuildMaterials(man, problems);
            RemapMaterials(man, problems);
            MapCreatureBones(man);
            BuildClipLibrary(man, problems);
            BuildPrefabs(man, problems);
            AssetDatabase.SaveAssets();
            foreach (string p in problems) Debug.LogError("[ArtPipeline] " + p);
            Debug.Log("[ArtPipeline] materials=" + man.Materials.Count + " models=" + man.ModelsByFile.Count + " problems=" + problems.Count);
            if (problems.Count > 0) throw new InvalidOperationException(problems.Count + " art problems, see the log");
        }

        private static string MaterialPath(MaterialSpec s) => MaterialFolder + "/" + s.Set + "/" + s.Name + ".mat";

        /// <summary>Path of the prefab built for a model.</summary>
        public static string PrefabPath(ModelSpec s) => PrefabFolder + "/" + s.Group + "/" + s.Id + ".prefab";

        // Every rig names its bones after Unity's human bones, so the map is exact. Unity's own guess breaks on boss phases
        // with extra limbs (it took Root for the hips and dropped the feet).
        private static void MapCreatureBones(ArtManifests man)
        {
            foreach (ModelSpec s in man.ModelsByFile.Values)
            {
                if (s.Kind != ModelKind.Humanoid || s.Group != "Creatures") continue;
                Transform[] bones = AssetDatabase.LoadAssetAtPath<GameObject>(s.File).GetComponentsInChildren<Transform>(true);
                var names = new HashSet<string>(bones.Select(b => b.name));
                HumanBone[] human = HumanTrait.BoneName.Where(n => names.Contains(n.Replace(" ", ""))).Select(n => new HumanBone
                {
                    humanName = n, boneName = n.Replace(" ", ""), limit = new HumanLimit { useDefaultValues = true },
                }).ToArray();
                var importer = (ModelImporter)AssetImporter.GetAtPath(s.File);
                HumanDescription d = importer.humanDescription;
                var current = new HashSet<string>(d.human.Select(h => h.humanName + "=" + h.boneName));
                if (current.SetEquals(human.Select(h => h.humanName + "=" + h.boneName))) continue;
                d.human = human;
                d.skeleton = bones.Select(b => new SkeletonBone
                {
                    name = b.name, position = b.localPosition, rotation = b.localRotation, scale = b.localScale,
                }).ToArray();
                importer.humanDescription = d;
                importer.SaveAndReimport();
            }
        }

        // ------------------------------------------------------------------ materials
        private static void BuildMaterials(ArtManifests man, List<string> problems)
        {
            Shader lit = Shader.Find("HDRP/Lit"), unlit = Shader.Find("HDRP/Unlit");
            if (lit == null || unlit == null) throw new InvalidOperationException("HDRP shaders not found");
            foreach (MaterialSpec s in man.Materials.Values)
            {
                string path = MaterialPath(s);
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                Shader shader = s.Unlit ? unlit : lit;
                var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
                bool isNew = mat == null;
                if (isNew) mat = new Material(shader);
                mat.shader = shader;
                Color c = s.BaseColor;
                c.a = s.Alpha;
                if (s.Unlit) mat.SetColor("_UnlitColor", c);
                else
                {
                    mat.SetColor("_BaseColor", c);
                    mat.SetTexture("_BaseColorMap", LoadTexture(s.BaseMap, s, problems));
                    mat.SetTexture("_NormalMap", LoadTexture(s.NormalMap, s, problems));
                    mat.SetTexture("_MaskMap", LoadTexture(s.MaskMap, s, problems));
                    if (s.MaskMap != null)
                    {
                        // An override shifts the mask map's range but keeps its variation.
                        mat.SetFloat("_SmoothnessRemapMin", s.Smoothness.HasValue ? Mathf.Clamp01(s.Smoothness.Value - 0.1f) : 0);
                        mat.SetFloat("_SmoothnessRemapMax", s.Smoothness.HasValue ? Mathf.Clamp01(s.Smoothness.Value + 0.1f) : 1);
                        mat.SetFloat("_MetallicRemapMin", s.Metallic ?? 0);
                        mat.SetFloat("_MetallicRemapMax", s.Metallic ?? 1);
                    }
                    mat.SetFloat("_Smoothness", s.Smoothness ?? 0.5f);
                    mat.SetFloat("_Metallic", s.Metallic ?? 0);
                }
                HDMaterial.SetSurfaceType(mat, s.Transparent);
                mat.SetFloat("_DoubleSidedEnable", s.DoubleSided ? 1 : 0);
                mat.doubleSidedGI = s.DoubleSided;
                if (s.Emission.HasValue)
                {
                    HDMaterial.SetUseEmissiveIntensity(mat, true);
                    HDMaterial.SetEmissiveColor(mat, s.Emission.Value);
                    HDMaterial.SetEmissiveIntensity(mat, s.EmissionEv100, EmissiveIntensityUnit.EV100);
                }
                mat.enableInstancing = true;
                HDMaterial.ValidateMaterial(mat);
                if (isNew) AssetDatabase.CreateAsset(mat, path);
                else EditorUtility.SetDirty(mat);
            }
            AssetDatabase.SaveAssets();
        }

        private static Texture LoadTexture(string path, MaterialSpec s, List<string> problems)
        {
            if (path == null) return null;
            var t = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            if (t == null) problems.Add("material " + s.Name + ": missing texture " + path);
            return t;
        }

        private static void RemapMaterials(ArtManifests man, List<string> problems)
        {
            AssetDatabase.StartAssetEditing();
            try
            {
                foreach (ModelSpec s in man.ModelsByFile.Values)
                {
                    if (s.Kind == ModelKind.HumanoidAnimation || s.Kind == ModelKind.GenericAnimation) continue;
                    var importer = AssetImporter.GetAtPath(s.File) as ModelImporter;
                    if (importer == null) { problems.Add("missing model " + s.File); continue; }
                    var existing = importer.GetExternalObjectMap();
                    bool changed = false;
                    foreach (string name in s.Materials)
                    {
                        if (!man.Materials.TryGetValue(name, out MaterialSpec ms)) { problems.Add(s.Id + ": unknown material " + name); continue; }
                        var mat = AssetDatabase.LoadAssetAtPath<Material>(MaterialPath(ms));
                        var key = new AssetImporter.SourceAssetIdentifier(typeof(Material), name);
                        if (existing.TryGetValue(key, out UnityEngine.Object cur) && cur == mat) continue;
                        importer.AddRemap(key, mat);
                        changed = true;
                    }
                    if (changed) importer.SaveAndReimport();
                }
            }
            finally { AssetDatabase.StopAssetEditing(); }
        }

        // ------------------------------------------------------------------ animation
        // One library of every clip, found by set and name at run time; the bodies need no Animator Controller.
        private static void BuildClipLibrary(ArtManifests man, List<string> problems)
        {
            var entries = new List<ClipLibrary.Entry>();
            string[] classes = man.ModelsByFile.Values.Where(m => m.Group == "Characters").Select(m => m.Id).ToArray();
            foreach (ModelSpec s in man.ModelsByFile.Values)
            {
                if (s.Kind != ModelKind.HumanoidAnimation && s.Kind != ModelKind.GenericAnimation) continue;
                AnimationClip clip = AssetDatabase.LoadAllAssetsAtPath(s.File).OfType<AnimationClip>().FirstOrDefault(x => x.name == s.Id);
                if (clip == null) { problems.Add("no clip " + s.Id + " in " + s.File); continue; }
                var e = new ClipLibrary.Entry { clip = clip, speed = (float?)s.Raw["speed_mps"] ?? 0, loop = (bool)s.Raw["loop"] };
                if (s.Kind == ModelKind.GenericAnimation)
                {
                    e.set = s.Class;
                    e.name = (string)s.Raw["clip"];
                    entries.Add(e);
                    if (e.name != "move") continue;
                    foreach (string gait in new[] { "walk", "run" }) { e.name = gait; entries.Add(e); }
                    continue;
                }
                e.name = s.Id.StartsWith("A_", StringComparison.Ordinal) ? s.Id.Substring(2) : s.Id;
                e.set = classes.FirstOrDefault(c => e.name.StartsWith(c + "_", StringComparison.Ordinal)) ?? (e.name.StartsWith("people_", StringComparison.Ordinal) ? e.name.Substring(0, "people_1".Length) : e.name.StartsWith(ClipLibrary.Drowned + "_", StringComparison.Ordinal) ? ClipLibrary.Drowned : ClipLibrary.Shared);
                if (e.set.Length > 0) e.name = e.name.Substring(e.set.Length + 1);
                entries.Add(e);
                string drowned = e.name == "idle_drowned" ? "idle" : e.name == "shamble" ? "walk" : e.name == "lurch" ? "run" : null;
                if (drowned == null) continue;
                e.set = ClipLibrary.Drowned;
                e.name = drowned;
                entries.Add(e);
            }
            var library = AssetDatabase.LoadAssetAtPath<ClipLibrary>(ClipLibraryPath);
            bool isNew = library == null;
            if (isNew) library = ScriptableObject.CreateInstance<ClipLibrary>();
            library.Set(entries.OrderBy(e => e.set, StringComparer.Ordinal).ThenBy(e => e.name, StringComparer.Ordinal).ToList(), HumanScale());
            if (isNew) AssetDatabase.CreateAsset(library, ClipLibraryPath);
            else EditorUtility.SetDirty(library);
        }

        private static float HumanScale()
        {
            var go = (GameObject)UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(ArtManifests.HumanoidBase));
            try { return go.GetComponent<Animator>().humanScale; }
            finally { UnityEngine.Object.DestroyImmediate(go); }
        }

        // ------------------------------------------------------------------ prefabs
        private static void BuildPrefabs(ArtManifests man, List<string> problems)
        {
            foreach (ModelSpec s in man.ModelsByFile.Values)
            {
                if (s.Kind == ModelKind.HumanoidAnimation || s.Kind == ModelKind.GenericAnimation) continue;
                var model = AssetDatabase.LoadAssetAtPath<GameObject>(s.File);
                if (model == null) { problems.Add("model did not import: " + s.File); continue; }
                var go = (GameObject)PrefabUtility.InstantiatePrefab(model);
                try
                {
                    go.name = s.Id;
                    CheckMaterials(go, s, problems);
                    SetupLods(go, s, problems);
                    if (s.Kind != ModelKind.Static) SetupAnimator(go, s, problems);
                    else if (!IsAccessory(s)) AddCollider(go, s);
                    string path = PrefabPath(s);
                    Directory.CreateDirectory(Path.GetDirectoryName(path));
                    PrefabUtility.SaveAsPrefabAsset(go, path);
                }
                finally { UnityEngine.Object.DestroyImmediate(go); }
            }
        }

        private static bool IsAccessory(ModelSpec s) => s.Class == ArtManifests.WeaponClass || s.Class == ArtManifests.CompanionClass;

        private static void CheckMaterials(GameObject go, ModelSpec s, List<string> problems)
        {
            foreach (Renderer r in go.GetComponentsInChildren<Renderer>(true))
                foreach (Material m in r.sharedMaterials)
                    if (m == null || !AssetDatabase.GetAssetPath(m).StartsWith(MaterialFolder, StringComparison.Ordinal))
                        problems.Add(s.Id + "/" + r.name + ": slot '" + (m != null ? m.name : "null") + "' is not remapped");
        }

        // ART_DIRECTION 8.1 screen-size thresholds.
        private static void SetupLods(GameObject go, ModelSpec s, List<string> problems)
        {
            var levels = new SortedDictionary<int, List<Renderer>>();
            foreach (Renderer r in go.GetComponentsInChildren<Renderer>(true))
            {
                int i = r.name.LastIndexOf("_LOD", StringComparison.Ordinal);
                if (i < 0 || !int.TryParse(r.name.Substring(i + 4), out int lod)) continue;
                if (!levels.TryGetValue(lod, out List<Renderer> list)) levels[lod] = list = new List<Renderer>();
                list.Add(r);
            }
            if (levels.Count == 0)
            {
                if (!IsAccessory(s)) problems.Add(s.Id + ": no _LODn meshes");
                return;
            }
            float[] t;
            float cull;
            if (s.IsBoss) { t = new[] { 0.15f }; cull = 0.001f; }
            else if (s.Kind != ModelKind.Static) { t = new[] { 0.25f, 0.10f }; cull = 0.01f; }
            else if (s.Class == "building") { t = new[] { 0.20f, 0.06f }; cull = 0.005f; }
            else { t = new[] { 0.15f, 0.05f }; cull = 0.015f; }
            var group = go.GetComponent<LODGroup>();
            if (group == null) group = go.AddComponent<LODGroup>();
            int n = levels.Count, k = 0;
            var lods = new LOD[n];
            foreach (List<Renderer> rs in levels.Values)
            {
                lods[k] = new LOD(k == n - 1 ? cull : t[Math.Min(k, t.Length - 1)], rs.ToArray());
                k++;
            }
            group.SetLODs(lods);
            group.RecalculateBounds();
        }

        private static void SetupAnimator(GameObject go, ModelSpec s, List<string> problems)
        {
            var a = go.GetComponent<Animator>();
            if (a == null) a = go.AddComponent<Animator>();
            a.applyRootMotion = false;
            if (s.Kind == ModelKind.Generic) return;
            // Models with a copied avatar contain none of their own, so the prefab needs the shared one.
            if (a.avatar == null && s.Group == "Characters")
                a.avatar = AssetDatabase.LoadAllAssetsAtPath(ArtManifests.HumanoidBase).OfType<Avatar>().FirstOrDefault();
            if (a.avatar == null || !a.avatar.isValid || !a.avatar.isHuman) problems.Add(s.Id + ": no valid Humanoid avatar");
            a.runtimeAnimatorController = null; // ActorAnimator plays the clips
        }

        // Props get a box from the manifest bounds; everything else uses its lowest LOD mesh so doorways stay open.
        private static void AddCollider(GameObject go, ModelSpec s)
        {
            if (s.Class == "prop")
            {
                Vector3 min = Vec(s.Raw["bounds_min"]), max = Vec(s.Raw["bounds_max"]);
                var box = go.AddComponent<BoxCollider>();
                box.center = (min + max) / 2;
                box.size = max - min;
                return;
            }
            var group = go.GetComponent<LODGroup>();
            if (group == null) return;
            LOD[] lods = group.GetLODs();
            foreach (Renderer r in lods[lods.Length - 1].renderers)
                r.gameObject.AddComponent<MeshCollider>().sharedMesh = r.GetComponent<MeshFilter>().sharedMesh;
        }

        private static Vector3 Vec(JToken t) => new Vector3((float)t[0], (float)t[1], (float)t[2]);
    }
}
