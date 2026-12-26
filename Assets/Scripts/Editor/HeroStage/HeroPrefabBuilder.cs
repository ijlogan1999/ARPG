using System.Collections.Generic;
using System.IO;
using System.Linq;
using DrownedStar.Game;
using DrownedStar.Game.Animation;
using DrownedStar.Game.HeroStage;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;

namespace DrownedStar.Editor.HeroStage
{
    /// <summary>Makes the hero a body of the real game: her prefab with hand sockets and lighter versions, her clips in the game's library, her entry in the catalog.</summary>
    public static class HeroPrefabBuilder
    {
        public const string PrefabPath = "Assets/Prefabs/Characters/occult_scholar_hero.prefab";
        /// <summary>The class she is the body of, until players can choose one.</summary>
        public const string ClassId = "occult_scholar";
        private const string OldBody = "Assets/Prefabs/Characters/occult_scholar.prefab", Clips = "Assets/Settings/ClipLibrary.asset", Catalog = "Assets/Settings/ViewCatalog.asset";

        /// <summary>Unity -batchmode -executeMethod DrownedStar.Editor.HeroStage.HeroPrefabBuilder.Build -quit</summary>
        [MenuItem("Drowned Star/Hero Stage/Put the hero into the game")]
        public static void Build()
        {
            GameObject prefab = Prefab();
            var catalog = AssetDatabase.LoadAssetAtPath<ViewCatalog>(Catalog);
            if (catalog == null || catalog.Clips == null) throw new FileNotFoundException("no catalog; run Drowned Star/Levels/Build Greybox first", Catalog);
            AddClips(catalog.Clips);
            catalog.SetClass(ClassId, prefab);
            EditorUtility.SetDirty(catalog);
            AssetDatabase.SaveAssets();
            Debug.Log("[HeroStage] the hero is the body of " + ClassId);
        }

        private static GameObject Prefab()
        {
            var body = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(HeroStageBuild.Model));
            try
            {
                body.name = "occult_scholar_hero";
                var json = AssetDatabase.LoadAssetAtPath<TextAsset>(HeroStageBuild.Json);
                HeroFile file = HeroFile.Read(json.text);
                HeroSceneBuilder.Meshes(body, body, file);
                foreach (HeroLamp k in file.lamps) HeroSceneBuilder.Glow(body, k);
                Animator animator = body.GetComponent<Animator>();
                animator.applyRootMotion = false;
                animator.cullingMode = AnimatorCullingMode.AlwaysAnimate; // what follows the bones adds to them, so they must be laid anew in every frame, seen or not
                Sockets(body);
                Scatter(body);
                body.AddComponent<HeroWorn>().Wire(json);
                return PrefabUtility.SaveAsPrefabAsset(body, PrefabPath);
            }
            finally { Object.DestroyImmediate(body); }
        }

        // Skin, vellum and cloth are drawn pink wherever no volume lists their diffusion profiles, so she brings the list with her. It holds nothing else and leaves the air of the zones alone.
        private static void Scatter(GameObject body)
        {
            const string path = HeroStageBuild.Settings + "/HeroProfiles.asset";
            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
            if (profile == null)
            {
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, path);
            }
            if (!profile.TryGet(out DiffusionProfileList list))
            {
                list = profile.Add<DiffusionProfileList>(true);
                list.name = nameof(DiffusionProfileList);
                AssetDatabase.AddObjectToAsset(list, profile);
            }
            list.diffusionProfiles.value = new[] { "HeroSkin", "HeroVellum", "HeroCloth" }.Select(q => AssetDatabase.LoadAssetAtPath<DiffusionProfileSettings>(HeroStageBuild.Settings + "/" + q + ".asset")).Where(q => q != null).ToArray();
            list.diffusionProfiles.overrideState = true;
            EditorUtility.SetDirty(list);
            EditorUtility.SetDirty(profile);
            var g = new GameObject("Skin and cloth profiles");
            g.transform.SetParent(body.transform, false);
            Volume v = g.AddComponent<Volume>();
            v.isGlobal = true;
            v.priority = 50;
            v.sharedProfile = profile;
        }

        // Weapons are modelled in the frame of the old bodies' hands. The new hands have other axes, so the place is carried over by what a hand is made of: the way to the middle finger and the way across the knuckles.
        internal static void Sockets(GameObject body)
        {
            var old = (GameObject)Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(OldBody));
            try
            {
                foreach ((string side, string socket) in new[] { ("Right", "prop_r"), ("Left", "prop_l") })
                {
                    Transform from = old.GetComponentsInChildren<Transform>(true).First(t => t.name == socket);
                    (Vector3 at, Quaternion turn, float size) a = Hand(old, side), b = Hand(body, side);
                    Transform hand = Find(body, side + "Hand");
                    var s = new GameObject(socket).transform;
                    s.SetPositionAndRotation(b.at + b.turn * (Quaternion.Inverse(a.turn) * (from.position - a.at)) * (b.size / a.size), b.turn * Quaternion.Inverse(a.turn) * from.rotation);
                    s.SetParent(hand, true);
                    Debug.Log($"[HeroStage] {socket}: hand {b.size * 100:F1} cm, the old one {a.size * 100:F1} cm; {(s.position - hand.position).magnitude * 100:F1} cm from the wrist");
                }
            }
            finally { Object.DestroyImmediate(old); }
        }

        private static (Vector3, Quaternion, float) Hand(GameObject body, string side)
        {
            Vector3 wrist = Find(body, side + "Hand").position, middle = Find(body, side + "MiddleProximal").position - wrist, across = Find(body, side + "IndexProximal").position - Find(body, side + "LittleProximal").position;
            return (wrist, Quaternion.LookRotation(middle, across), middle.magnitude);
        }

        private static Transform Find(GameObject body, string name) => body.GetComponentsInChildren<Transform>(true).First(t => t.name == name || t.name == name + "_fixed");

        // Her own standing and walking; everything else she does with the clips all bodies share.
        private static void AddClips(ClipLibrary library)
        {
            HeroClips info = HeroClips.Read(AssetDatabase.LoadAssetAtPath<TextAsset>(HeroStageBuild.ClipsJson).text);
            List<ClipLibrary.Entry> all = library.Entries.Where(e => e.set != HeroWorn.ClipSet).ToList();
            foreach (string id in new[] { "idle", "walk", "run" })
            {
                HeroClip k = info.Find(id);
                all.Add(new ClipLibrary.Entry { set = HeroWorn.ClipSet, name = id, clip = HeroImport.ClipOf(HeroStageBuild.Hero + "/Anim_" + id + ".fbx"), speed = k.speed, loop = true });
            }
            library.Set(all, library.BaseHumanScale);
            EditorUtility.SetDirty(library);
        }
    }
}
