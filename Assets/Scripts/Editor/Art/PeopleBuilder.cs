using System;
using System.IO;
using System.Linq;
using DrownedStar.Editor.HeroStage;
using DrownedStar.Game;
using DrownedStar.Game.Animation;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.HighDefinition;

namespace DrownedStar.Editor.Art
{
    /// <summary>People made with the hero's tools (tools/blender/people): one folder, one sheet, one avatar each. They take the place of the older body of the same name in the catalog.</summary>
    public static class PeopleBuilder
    {
        public const string Folder = "Assets/Art/People", Prefabs = "Assets/Prefabs/People", Catalog = "Assets/Settings/ViewCatalog.asset";

        /// <summary>Unity -batchmode -executeMethod DrownedStar.Editor.Art.PeopleBuilder.Build -quit</summary>
        [MenuItem("Drowned Star/Art/Put the new people into the game")]
        public static void Build()
        {
            foreach (string dir in Directory.GetDirectories(Folder).OrderBy(d => d, StringComparer.Ordinal))
            {
                string id = Path.GetFileName(dir);
                Avatar avatar = Import(id);
                Prefab(id, avatar);
            }
            AddClips(AssetDatabase.LoadAssetAtPath<ClipLibrary>("Assets/Settings/ClipLibrary.asset"));
            AssetDatabase.SaveAssets();
            var catalog = AssetDatabase.LoadAssetAtPath<ViewCatalog>(Catalog);
            if (catalog == null) throw new FileNotFoundException("no catalog; run Drowned Star/Levels/Build Greybox first", Catalog);
            Fill(catalog);
        }

        // The ways people of the town stand, without a run of the whole art pipeline (which finds them too).
        private static void AddClips(ClipLibrary library)
        {
            var all = library.Entries.Where(e => !e.set.StartsWith("people_", StringComparison.Ordinal) && !(e.set == ClipLibrary.Drowned && e.name.StartsWith("death", StringComparison.Ordinal))).ToList();
            foreach (string file in Directory.GetFiles("Assets/Art/Animations/Shared", "A_people_*_idle.fbx").OrderBy(f => f, StringComparer.Ordinal))
            {
                string id = Path.GetFileNameWithoutExtension(file).Substring(2);
                all.Add(new ClipLibrary.Entry { set = id.Substring(0, "people_1".Length), name = "idle", clip = HeroImport.ClipOf(file.Replace('\\', '/')), speed = 0, loop = true });
            }
            foreach (string file in Directory.GetFiles("Assets/Art/Animations/Shared", "A_drowned_*.fbx").OrderBy(f => f, StringComparer.Ordinal))
                all.Add(new ClipLibrary.Entry { set = ClipLibrary.Drowned, name = Path.GetFileNameWithoutExtension(file).Substring("A_drowned_".Length), clip = HeroImport.ClipOf(file.Replace('\\', '/')), speed = 0, loop = false });
            library.Set(all.OrderBy(e => e.set, StringComparer.Ordinal).ThenBy(e => e.name, StringComparer.Ordinal).ToList(), library.BaseHumanScale);
            EditorUtility.SetDirty(library);
        }

        /// <summary>Points the catalog at the new bodies.</summary>
        public static void Fill(ViewCatalog catalog)
        {
            if (!AssetDatabase.IsValidFolder(Prefabs)) return;
            foreach (string guid in AssetDatabase.FindAssets("t:Prefab", new[] { Prefabs }))
            {
                var body = AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(guid));
                Debug.Log("[People] " + body.name + " is the body of " + catalog.Replace(body.name, body) + " entries");
            }
            EditorUtility.SetDirty(catalog);
            AssetDatabase.SaveAssets();
        }

        // The Hue under the skin: seen in the dark, never a lamp. The game is exposed for a night of a few lux.
        private const float Glow = 30;

        private static string Model(string id) => Folder + "/" + id + "/" + id + ".fbx";

        private static Avatar Import(string id)
        {
            string file = Model(id);
            foreach (string kind in new[] { "BaseColor", "Normal", "MaskMap", "Emissive" })
            {
                string path = Folder + "/" + id + "/T_" + id + "_" + kind + ".png";
                if (kind == "Emissive" && !File.Exists(path)) continue;
                AssetDatabase.ImportAsset(path);
                if (AssetImporter.GetAtPath(path) is not TextureImporter t) throw new FileNotFoundException(path);
                t.textureType = kind == "Normal" ? TextureImporterType.NormalMap : TextureImporterType.Default;
                t.sRGBTexture = kind is "BaseColor" or "Emissive";
                t.wrapMode = TextureWrapMode.Clamp;
                t.anisoLevel = 4;
                t.streamingMipmaps = true;
                t.maxTextureSize = 2048;
                t.textureCompression = TextureImporterCompression.CompressedHQ;
                t.SaveAndReimport();
            }
            ModelImporter m = HeroImport.Importer(file);
            m.animationType = ModelImporterAnimationType.Generic;
            m.avatarSetup = ModelImporterAvatarSetup.NoAvatar;
            m.importAnimation = false;
            m.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
            m.materialLocation = ModelImporterMaterialLocation.InPrefab;
            m.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), "M_" + id), Surface(id));
            m.SaveAndReimport();
            m.animationType = ModelImporterAnimationType.Human;
            m.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            m.humanDescription = HeroImport.Describe(AssetDatabase.LoadAssetAtPath<GameObject>(file));
            m.SaveAndReimport();
            Avatar a = HeroImport.AvatarOf(file);
            if (a == null || !a.isValid || !a.isHuman) throw new InvalidOperationException(id + ": the avatar is not a valid humanoid");
            return a;
        }

        private static Material Surface(string id)
        {
            string path = Folder + "/" + id + "/M_" + id + ".mat", stem = Folder + "/" + id + "/T_" + id + "_";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null)
            {
                mat = new Material(Shader.Find("HDRP/Lit"));
                AssetDatabase.CreateAsset(mat, path);
            }
            mat.SetColor("_BaseColor", Color.white);
            mat.SetTexture("_BaseColorMap", AssetDatabase.LoadAssetAtPath<Texture2D>(stem + "BaseColor.png"));
            mat.SetTexture("_NormalMap", AssetDatabase.LoadAssetAtPath<Texture2D>(stem + "Normal.png"));
            mat.SetTexture("_MaskMap", AssetDatabase.LoadAssetAtPath<Texture2D>(stem + "MaskMap.png"));
            var glow = AssetDatabase.LoadAssetAtPath<Texture2D>(stem + "Emissive.png");
            mat.SetTexture("_EmissiveColorMap", glow);
            mat.SetColor("_EmissiveColor", glow == null ? Color.black : Color.white * Glow);
            mat.SetFloat("_DoubleSidedEnable", 1); // cloth is one sheet; its inside shows at hems and cuffs
            mat.doubleSidedGI = true;
            HDMaterial.ValidateMaterial(mat);
            EditorUtility.SetDirty(mat);
            return mat;
        }

        private static void Prefab(string id, Avatar avatar)
        {
            var body = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Model(id)));
            try
            {
                body.name = id;
                Renderer[] all = body.GetComponentsInChildren<Renderer>(true);
                Renderer[] near = all.Where(r => r.name.EndsWith("_LOD0", StringComparison.Ordinal)).ToArray(), far = all.Where(r => r.name.EndsWith("_LOD1", StringComparison.Ordinal)).ToArray();
                if (near.Length == 0 || far.Length == 0) throw new InvalidOperationException(id + ": no _LOD0 or _LOD1");
                if (!body.TryGetComponent(out LODGroup lods)) lods = body.AddComponent<LODGroup>(); // Unity makes one itself from the names
                lods.SetLODs(new[] { new LOD(0.08f, near), new LOD(0.01f, far) }); // the game's camera shows people a tenth of the picture high
                lods.RecalculateBounds();
                if (!body.TryGetComponent(out Animator animator)) animator = body.AddComponent<Animator>();
                animator.avatar = avatar;
                animator.applyRootMotion = false;
                HeroPrefabBuilder.Sockets(body);
                Directory.CreateDirectory(Prefabs);
                PrefabUtility.SaveAsPrefabAsset(body, Prefabs + "/" + id + ".prefab");
            }
            finally { UnityEngine.Object.DestroyImmediate(body); }
        }
    }
}
