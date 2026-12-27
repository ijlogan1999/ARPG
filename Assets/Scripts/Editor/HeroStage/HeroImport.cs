using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DrownedStar.Game.HeroStage;
using UnityEditor;
using UnityEngine;

namespace DrownedStar.Editor.HeroStage
{
    /// <summary>Import settings for the hero's files. Set here and not in a postprocessor, so the rest of the project is left alone.</summary>
    public static class HeroImport
    {
        // Bones of the skeleton that Unity calls differently: none. A human bone is found by its name without spaces.
        private static readonly string[] Straight = { "UpperArm", "LowerArm", "Hand" };

        /// <summary>Colour, mask, normal and detail maps by the end of their names.</summary>
        public static void TextureSettings(string folder, int size)
        {
            if (!AssetDatabase.IsValidFolder(folder)) return;
            int touched = 0;
            foreach (string guid in AssetDatabase.FindAssets("t:Texture2D", new[] { folder }))
            {
                string path = AssetDatabase.GUIDToAssetPath(guid), name = Path.GetFileNameWithoutExtension(path);
                if (AssetImporter.GetAtPath(path) is not TextureImporter t || name.EndsWith("_Sky")) continue;
                bool normal = name.EndsWith("_Normal"), color = name.EndsWith("_BaseColor") || name.EndsWith("_Emissive") || name.EndsWith("_Shadow"), cards = name.Contains("Hair") && color;
                bool height = name.EndsWith("_Height");
                string before = EditorJsonUtility.ToJson(t);
                t.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
                t.sRGBTexture = color;
                t.mipmapEnabled = true;
                t.streamingMipmaps = false;
                t.anisoLevel = 8;
                t.mipMapBias = name.StartsWith("T_Hair") ? -0.2f : 0; // strands two pixels wide run together to flat strokes otherwise; the camera's temporal smoothing takes the flicker
                t.isReadable = name == "T_Stage_Depth"; // her feet ask it how deep the water is
                t.wrapMode = name.StartsWith("T_Hero") || name.StartsWith("T_Hair") || name.StartsWith("T_Eye") ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
                t.filterMode = FilterMode.Trilinear;
                t.maxTextureSize = size;
                t.alphaSource = TextureImporterAlphaSource.FromInput;
                t.alphaIsTransparency = cards || name is "T_Stage_Marks_BaseColor" or "T_Stage_Net_BaseColor";
                t.mipMapsPreserveCoverage = cards && name.StartsWith("T_Hero"); // blended cards get thick square ends from it
                t.alphaTestReferenceValue = 0.5f;
                t.textureCompression = height || name == "T_Stage_Depth" ? TextureImporterCompression.Uncompressed : TextureImporterCompression.CompressedHQ;
                t.npotScale = TextureImporterNPOTScale.None;
                if (name.EndsWith("_Extra")) t.swizzleR = TextureImporterSwizzle.G; // green: how much light passes through; HDRP reads red
                if (EditorJsonUtility.ToJson(t) == before) continue;
                t.SaveAndReimport();
                touched++;
            }
            Debug.Log("[HeroStage] texture settings changed: " + touched + " in " + folder);
        }

        /// <summary>The model: humanoid avatar from its own bones, materials by slot name.</summary>
        public static void ModelSettings()
        {
            ModelImporter m = Importer(HeroStageBuild.Model);
            m.animationType = ModelImporterAnimationType.Generic;
            m.avatarSetup = ModelImporterAvatarSetup.NoAvatar;
            m.importAnimation = false;
            m.importBlendShapes = true;
            m.importBlendShapeNormals = ModelImporterNormals.Import; // calculated ones differ from the baked normals all over the face
            m.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
            m.materialLocation = ModelImporterMaterialLocation.InPrefab;
            foreach (AssetImporter.SourceAssetIdentifier id in m.GetExternalObjectMap().Keys.ToArray()) m.RemoveRemap(id);
            m.SaveAndReimport();
            string[] slots = AssetDatabase.LoadAllAssetsAtPath(HeroStageBuild.Model).OfType<Material>().Select(q => q.name).Distinct().ToArray();
            Dictionary<string, Material> made = HeroMaterials.For(slots);
            foreach (KeyValuePair<string, Material> k in made) m.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), k.Key), k.Value);
            m.animationType = ModelImporterAnimationType.Human;
            m.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            m.humanDescription = Describe(AssetDatabase.LoadAssetAtPath<GameObject>(HeroStageBuild.Model));
            m.SaveAndReimport();
            Avatar a = AvatarOf(HeroStageBuild.Model);
            if (a == null || !a.isValid || !a.isHuman) throw new Exception("the avatar is not a valid humanoid");
            Debug.Log("[HeroStage] avatar valid, " + m.humanDescription.human.Length + " human bones, " + slots.Length + " materials: " + string.Join(", ", slots));
        }

        /// <summary>All Anim_*.fbx with the settings of clips.json.</summary>
        public static void ClipSettings()
        {
            HeroClips info = HeroClips.Read(File.ReadAllText(HeroStageBuild.ClipsJson));
            Avatar avatar = AvatarOf(HeroStageBuild.Model);
            foreach (HeroClip c in info.clips)
            {
                string path = HeroStageBuild.Hero + "/Anim_" + c.id + ".fbx";
                if (!File.Exists(path)) { Debug.LogWarning("[HeroStage] no file for the clip " + c.id); continue; }
                ModelImporter m = Importer(path);
                m.animationType = ModelImporterAnimationType.Human;
                m.avatarSetup = ModelImporterAvatarSetup.CopyFromOther;
                m.sourceAvatar = avatar;
                m.importAnimation = true;
                m.importBlendShapes = false;
                m.materialImportMode = ModelImporterMaterialImportMode.None;
                m.animationCompression = ModelImporterAnimationCompression.Off;
                m.resampleCurves = true;
                m.SaveAndReimport();
                ModelImporterClipAnimation[] all = m.defaultClipAnimations;
                if (all.Length == 0) { Debug.LogError("[HeroStage] " + path + " holds no clip"); continue; }
                ModelImporterClipAnimation k = all[0];
                k.name = c.id;
                k.loopTime = c.loop;
                k.loopPose = false;
                k.lockRootRotation = k.lockRootHeightY = k.lockRootPositionXZ = true;
                k.keepOriginalOrientation = k.keepOriginalPositionY = k.keepOriginalPositionXZ = true;
                m.clipAnimations = new[] { k };
                m.SaveAndReimport();
                AnimationClip clip = ClipOf(path);
                Debug.Log("[HeroStage] clip " + c.id + " " + (clip != null ? clip.length.ToString("0.000") + " s, humanoid " + clip.isHumanMotion : "MISSING"));
            }
        }

        /// <summary>The clip inside a file, or null.</summary>
        public static AnimationClip ClipOf(string path) => AssetDatabase.LoadAllAssetsAtPath(path).OfType<AnimationClip>().FirstOrDefault(c => !c.name.StartsWith("__preview"));

        /// <summary>The avatar inside a file, or null.</summary>
        public static Avatar AvatarOf(string path) => AssetDatabase.LoadAllAssetsAtPath(path).OfType<Avatar>().FirstOrDefault();

        internal static ModelImporter Importer(string path)
        {
            AssetDatabase.ImportAsset(path);
            if (AssetImporter.GetAtPath(path) is not ModelImporter m) throw new FileNotFoundException(path);
            m.globalScale = 1;
            m.useFileScale = true;
            m.preserveHierarchy = true;
            m.optimizeGameObjects = false;
            m.optimizeBones = false;
            m.importCameras = m.importLights = m.importVisibility = m.importConstraints = false;
            m.importNormals = ModelImporterNormals.Import;
            m.importTangents = ModelImporterTangents.CalculateMikk;
            m.meshCompression = ModelImporterMeshCompression.Off;
            m.isReadable = false;
            m.skinWeights = ModelImporterSkinWeights.Standard;
            m.indexFormat = ModelImporterIndexFormat.Auto;
            m.generateSecondaryUV = false;
            return m;
        }

        // Bones by name, and a T-pose made from the rest pose: arms level with the elbow hinge upright, palms down, legs as they stand.
        internal static HumanDescription Describe(GameObject model, float armTwist = ArmTwist)
        {
            GameObject g = UnityEngine.Object.Instantiate(model);
            try
            {
                Transform[] all = g.GetComponentsInChildren<Transform>();
                var by = new Dictionary<string, Transform>();
                foreach (Transform t in all) by.TryAdd(t.name, t);
                foreach (string side in new[] { "Left", "Right" })
                {
                    Vector3 outward = side == "Left" ? Vector3.left : Vector3.right;
                    foreach (string part in Straight)
                    {
                        if (!by.TryGetValue(side + part, out Transform b)) continue;
                        b.rotation = Quaternion.FromToRotation(b.up, outward) * b.rotation;
                        Vector3 hinge = part == "Hand" ? Vector3.forward : Vector3.up;
                        if (Vector3.Dot(b.right, hinge) < 0) hinge = -hinge;
                        b.rotation = Quaternion.AngleAxis(Vector3.SignedAngle(b.right, hinge, outward), outward) * b.rotation;
                    }
                    if (StraightFingers) Fingers(by, side, outward);
                    foreach (string part in new[] { "UpperLeg", "LowerLeg" })
                    {
                        if (!by.TryGetValue(side + part, out Transform b)) continue;
                        Quaternion foot = by[side + "Foot"].rotation;
                        b.rotation = Quaternion.FromToRotation(b.up, Vector3.down) * b.rotation;
                        by[side + "Foot"].rotation = foot;
                    }
                }
                HumanBone[] human = HumanTrait.BoneName.Where(n => by.ContainsKey(n.Replace(" ", "")))
                    .Select(n => new HumanBone { humanName = n, boneName = n.Replace(" ", ""), limit = new HumanLimit { useDefaultValues = true } }).ToArray();
                string[] missing = HumanTrait.BoneName.Where((n, i) => HumanTrait.RequiredBone(i) && !by.ContainsKey(n.Replace(" ", ""))).ToArray();
                if (missing.Length > 0) throw new Exception("bones missing in the model: " + string.Join(", ", missing));
                all[0].name = model.name;
                Transform[] bones = all.Where(t => t.GetComponent<Renderer>() == null).ToArray();
                return new HumanDescription
                {
                    human = human,
                    skeleton = bones.Select(t => new SkeletonBone { name = t.name, position = t.localPosition, rotation = t.localRotation, scale = t.localScale }).ToArray(),
                    upperArmTwist = armTwist, lowerArmTwist = armTwist, upperLegTwist = 0.5f, lowerLegTwist = 0.5f, armStretch = 0.05f, legStretch = 0.05f, feetSpacing = 0, hasTranslationDoF = false
                };
            }
            finally { UnityEngine.Object.DestroyImmediate(g); }
        }

        // Fingers straight out with their hinges level, thumbs half forward: only then do Unity's few finger muscles turn about the right axes.
        private static void Fingers(Dictionary<string, Transform> by, string side, Vector3 outward)
        {
            foreach (string finger in new[] { "Thumb", "Index", "Middle", "Ring", "Little" })
                foreach (string part in new[] { "Proximal", "Intermediate", "Distal" })
                {
                    if (!by.TryGetValue(side + finger + part, out Transform b)) continue;
                    bool thumb = finger == "Thumb";
                    Vector3 way = thumb ? (outward + Vector3.forward).normalized : outward;
                    b.rotation = Quaternion.FromToRotation(b.up, way) * b.rotation;
                    if (thumb) continue;
                    Vector3 hinge = Vector3.Dot(b.right, Vector3.forward) < 0 ? Vector3.back : Vector3.forward;
                    b.rotation = Quaternion.AngleAxis(Vector3.SignedAngle(b.right, hinge, way), way) * b.rotation;
                }
        }

        /// <summary>For comparing both ways with HeroCheck.</summary>
        public static bool StraightFingers = Environment.GetEnvironmentVariable("HERO_FINGERS") != "0";

        // The roll of the arms stays in the bone that has it; HeroTwist spreads it over the twist bones.
        private const float ArmTwist = 0;
    }

    /// <summary>
    /// The normals of a corrective shape X arrive as a shape X__n, a centimetre for one (tools/blender/hero/stage/export_model.py). Here the two become one.
    /// Touches the hero's model only.
    /// </summary>
    public sealed class HeroShapeImport : AssetPostprocessor
    {
        private void OnPostprocessModel(GameObject model)
        {
            if (assetPath != HeroStageBuild.Model) return;
            int made = 0;
            foreach (SkinnedMeshRenderer r in model.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                Mesh m = r.sharedMesh;
                if (m == null || m.blendShapeCount == 0) continue;
                int n = m.vertexCount, all = m.blendShapeCount;
                var shapes = new List<(string name, Vector3[] place, Vector3[] normal)>();
                for (int k = 0; k < all; k++)
                {
                    string name = m.GetBlendShapeName(k);
                    if (name.EndsWith("__n")) continue;
                    Vector3[] place = new Vector3[n], normal = new Vector3[n], unused = new Vector3[n];
                    m.GetBlendShapeFrameVertices(k, 0, place, normal, unused);
                    int with = m.GetBlendShapeIndex(name + "__n");
                    if (with >= 0)
                    {
                        m.GetBlendShapeFrameVertices(with, 0, normal, new Vector3[n], unused);
                        for (int i = 0; i < n; i++) normal[i] *= 100;
                        made++;
                    }
                    shapes.Add((name, place, normal));
                }
                if (shapes.Count == all) continue;
                m.ClearBlendShapes();
                foreach ((string name, Vector3[] place, Vector3[] normal) in shapes) m.AddBlendShapeFrame(name, 100, place, normal, null);
                for (int k = 0; k < shapes.Count; k++) r.SetBlendShapeWeight(k, 0);
            }
            if (made > 0) Debug.Log("[HeroStage] " + made + " corrective shapes with normals of their own");
        }
    }
}
