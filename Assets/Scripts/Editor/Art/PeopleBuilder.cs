using System;
using System.Collections.Generic;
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
        private static readonly float[] WalkSpeed = { 1.25f, 1.15f, 1.35f, 1.20f, 0.95f, 1.40f }; // as in clips.py

        private static void AddClips(ClipLibrary library)
        {
            var all = library.Entries.Where(e => !ClipLibrary.Holds.Contains(e.set) && !(e.set == ClipLibrary.Shared && (e.name == "death_kneel" || e.name == "death_side" || ClipLibrary.Holds.Any(h => e.name.StartsWith(h + "_", StringComparison.Ordinal)))) && !e.set.StartsWith("people_", StringComparison.Ordinal) && !(e.set == ClipLibrary.Drowned && File.Exists("Assets/Art/Animations/Shared/A_drowned_" + e.name + ".fbx"))).ToList();
            foreach (string file in Directory.GetFiles("Assets/Art/Animations/Shared", "A_people_*.fbx").OrderBy(f => f, StringComparer.Ordinal))
            {
                string id = Path.GetFileNameWithoutExtension(file).Substring(2);
                all.Add(new ClipLibrary.Entry { set = id.Substring(0, "people_1".Length), name = id.Substring("people_1_".Length), clip = HeroImport.ClipOf(file.Replace('\\', '/')), speed = id.EndsWith("_walk", StringComparison.Ordinal) ? WalkSpeed[id[7] - '1'] : 0, loop = true });
            }
            foreach (string file in Directory.GetFiles("Assets/Art/Animations/Shared", "A_drowned_*.fbx").OrderBy(f => f, StringComparer.Ordinal))
                all.Add(new ClipLibrary.Entry { set = ClipLibrary.Drowned, name = Path.GetFileNameWithoutExtension(file).Substring("A_drowned_".Length), clip = HeroImport.ClipOf(file.Replace('\\', '/')), speed = 0, loop = false });
            foreach (string fall in new[] { "death_kneel", "death_side" })
                all.Add(new ClipLibrary.Entry { set = ClipLibrary.Shared, name = fall, clip = HeroImport.ClipOf("Assets/Art/Animations/Shared/A_" + fall + ".fbx"), speed = 0, loop = false });
            foreach (string hold in ClipLibrary.Holds)
            foreach (string file in Directory.GetFiles("Assets/Art/Animations/Shared", "A_" + hold + "_*.fbx").OrderBy(f => f, StringComparer.Ordinal))
                all.Add(new ClipLibrary.Entry { set = hold, name = Path.GetFileNameWithoutExtension(file).Substring(hold.Length + 3), clip = HeroImport.ClipOf(file.Replace('\\', '/')), speed = file.EndsWith("_walk.fbx", StringComparison.Ordinal) ? 1.6f : file.EndsWith("_run.fbx", StringComparison.Ordinal) ? 3.2f : 0, loop = file.EndsWith("_idle.fbx", StringComparison.Ordinal) || file.EndsWith("_walk.fbx", StringComparison.Ordinal) || file.EndsWith("_run.fbx", StringComparison.Ordinal) });
            library.Set(all.OrderBy(e => e.set, StringComparer.Ordinal).ThenBy(e => e.name, StringComparer.Ordinal).ToList(), library.BaseHumanScale);
            EditorUtility.SetDirty(library);
        }

        /// <summary>Points the catalog at the new bodies.</summary>
        public static void Fill(ViewCatalog catalog)
        {
            foreach ((string id, string model) in Levels.GreyboxBuilder.Weapons)
            {
                var weapon = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Weapons/" + model + ".prefab");
                if (weapon != null) catalog.SetProp(id, weapon);
            }
            var pew = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Environment/Church/EN_Church_Pew_4m.prefab");
            if (pew != null) catalog.SetProp("set_pew", pew);
            if (!AssetDatabase.IsValidFolder(Prefabs)) return;
            foreach (string guid in AssetDatabase.FindAssets("t:Prefab", new[] { Prefabs }))
            {
                var body = AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(guid));
                if (body.name == "gunfighter" || body.name == "zealot") { catalog.SetClass(body.name, body); Debug.Log("[People] " + body.name + " is a body for players"); continue; }
                Debug.Log("[People] " + body.name + " is the body of " + (catalog.Own(body) + catalog.Replace(body.name, body) + catalog.AddPhase(body)) + " entries");
            }
            EditorUtility.SetDirty(catalog);
            AssetDatabase.SaveAssets();
        }

        // The Hue under the skin: seen in the dark, never a lamp. The game is exposed for a night of a few lux.
        internal const float Glow = 30;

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
            m.importBlendShapes = true; // "Fallen", see EnemyView.Settle
            m.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
            m.materialLocation = ModelImporterMaterialLocation.InPrefab;
            m.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), "M_" + id), Surface(id));
            m.SaveAndReimport();
            m.animationType = ModelImporterAnimationType.Human;
            m.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            m.humanDescription = HeroImport.Describe(AssetDatabase.LoadAssetAtPath<GameObject>(file), PeopleArmTwist);
            m.SaveAndReimport();
            Avatar a = HeroImport.AvatarOf(file);
            if (a == null || !a.isValid || !a.isHuman) throw new InvalidOperationException(id + ": the avatar is not a valid humanoid");
            return a;
        }

        // These people have no twist bones as the hero has: with all of the roll in the elbow the sleeve wrings and folds through itself there. Half of it goes to the wrist.
        private const float PeopleArmTwist = 0.5f;

        // The fine weave of the hero's cloth over the one sheet: the sheet alone has two pixels to a thread at best. Its blue channel says where cloth is.
        private static void Weave(Material mat, string id)
        {
            string kind = id == "enemy_tidebound_dockhand" ? "Canvas" : "Tweed", note = Folder + "/" + id + "/" + id + "_uv.txt";
            float perMetre = File.Exists(note) ? float.Parse(File.ReadAllText(note), System.Globalization.CultureInfo.InvariantCulture) : 0.4f;
            mat.SetTexture("_DetailMap", AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Characters/occult_scholar_hero/Textures/T_Detail_" + kind + ".png"));
            mat.SetTextureScale("_DetailMap", Vector2.one / (perMetre * 0.065f));
            mat.SetFloat("_DetailNormalScale", 0.8f);
            mat.SetFloat("_DetailAlbedoScale", 1.2f);
            mat.SetFloat("_DetailSmoothnessScale", 0.3f);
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
            Weave(mat, id);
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
                if (Array.IndexOf(ClipLibrary.EnemySets(id, null), ClipLibrary.Pole) >= 0) Shaft(body, (SkinnedMeshRenderer)near[0]);
                Hems(body, id, all);
                Directory.CreateDirectory(Prefabs);
                PrefabUtility.SaveAsPrefabAsset(body, Prefabs + "/" + id + ".prefab");
            }
            finally { UnityEngine.Object.DestroyImmediate(body); }
        }

        /// <summary>Lets coats and skirts swing: tools/blender/people/hem.py has made the bones and noted what each of them follows.</summary>
        private static void Hems(GameObject body, string id, Renderer[] skins)
        {
            string note = Folder + "/" + id + "/" + id + "_hem.txt";
            if (!File.Exists(note)) return;
            Transform[] all = body.GetComponentsInChildren<Transform>(true);
            Transform Bone(string name) => all.First(t => t.name == name);
            var bones = new List<Transform>();
            var follow = new List<Transform>();
            var weights = new List<float>();
            foreach (string[] line in File.ReadAllLines(note).Where(l => l.Length > 0).Select(l => l.Split(' ')))
            {
                bones.Add(Bone(line[0]));
                for (int i = 1; i <= 4; i++)
                {
                    string[] one = i < line.Length ? line[i].Split(':') : new[] { "Hips", "0" };
                    follow.Add(Bone(one[0]));
                    weights.Add(float.Parse(one[1], System.Globalization.CultureInfo.InvariantCulture));
                }
                float sum = weights.Skip(weights.Count - 4).Sum();
                for (int i = weights.Count - 4; i < weights.Count; i++) weights[i] /= sum;
            }
            body.AddComponent<Hem>().Set(Bone("Hips"), skins, bones.ToArray(), follow.ToArray(), weights.ToArray());
            Debug.Log("[PeopleBuilder] " + id + ": " + bones.Count + " bones in the hem");
        }

        /// <summary>Finds the straight shaft in the right hand (the longest line of points that belong to that hand alone) and lets the left hand hold it too.</summary>
        private static void Shaft(GameObject body, SkinnedMeshRenderer skin)
        {
            Transform Bone(string name) => skin.bones.First(b => b.name == name);
            Transform right = Bone("RightHand");
            Mesh mesh = skin.sharedMesh;
            int index = Array.IndexOf(skin.bones, right);
            Vector3[] vertices = mesh.vertices;
            BoneWeight[] weights = mesh.boneWeights;
            Matrix4x4 toHand = mesh.bindposes[index];
            List<Vector3> points = Enumerable.Range(0, vertices.Length).Where(i => weights[i].boneIndex0 == index && weights[i].weight0 > 0.99f).Select(i => toHand.MultiplyPoint3x4(vertices[i])).ToList();
            float metre = 1 / right.lossyScale.x;
            var random = new System.Random(1);
            Vector3 from = Vector3.zero, axis = Vector3.zero;
            int best = 0;
            for (int n = 0; n < 1500; n++)
            {
                Vector3 a = points[random.Next(points.Count)], d = points[random.Next(points.Count)] - a;
                if (d.magnitude < 0.5f * metre) continue;
                d.Normalize();
                int count = points.Count(p => Vector3.Cross(p - a, d).magnitude < 0.03f * metre);
                if (count > best) { best = count; from = a; axis = d; }
            }
            if (best < 20) throw new InvalidOperationException(body.name + ": no shaft in the right hand");
            List<Vector3> on = points.Where(p => Vector3.Cross(p - from, axis).magnitude < 0.03f * metre).ToList();
            Vector3 middle = on.Aggregate(Vector3.zero, (x, y) => x + y) / on.Count;
            float low = on.Min(p => Vector3.Dot(p - middle, axis)) + 0.08f * metre, high = on.Max(p => Vector3.Dot(p - middle, axis)) - 0.08f * metre;
            Transform palm = body.GetComponentsInChildren<Transform>(true).First(t => t.name == "prop_l");
            body.AddComponent<SecondHand>().Set(right, Bone("LeftUpperArm"), Bone("LeftLowerArm"), Bone("LeftHand"), palm, middle + axis * low, middle + axis * high);
            Debug.Log("[PeopleBuilder] " + body.name + ": shaft of " + ((high - low) / metre).ToString("0.00") + " m, " + best + " of " + points.Count + " points");
        }
    }
}
