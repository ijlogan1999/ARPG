using System;
using System.Linq;
using Newtonsoft.Json.Linq;
using UnityEditor;
using UnityEngine;

namespace DrownedStar.Editor.Art
{
    /// <summary>
    /// Import settings for everything under Assets/Art (ART_DIRECTION 4, 8 and 9). Settings come from the manifests, so
    /// a re-exported FBX imports correctly with no manual work.
    /// </summary>
    public sealed class ArtPostprocessor : AssetPostprocessor
    {
        /// <summary>Raise when import rules change, so Unity re-imports the art.</summary>
        public override uint GetVersion() => 5;

        private void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith("Assets/Art/Textures/", StringComparison.Ordinal)) return;
            var t = (TextureImporter)assetImporter;
            bool normal = assetPath.EndsWith("_Normal.png", StringComparison.Ordinal);
            bool linear = assetPath.EndsWith("_MaskMap.png", StringComparison.Ordinal) || assetPath.EndsWith("_Height.png", StringComparison.Ordinal);
            t.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
            if (!normal) t.sRGBTexture = !linear;
            t.wrapMode = TextureWrapMode.Repeat;
            t.anisoLevel = 4;
            t.streamingMipmaps = true;
            t.textureCompression = TextureImporterCompression.CompressedHQ;
        }

        private void OnPreprocessModel()
        {
            if (!assetPath.StartsWith("Assets/Art/", StringComparison.Ordinal)) return;
            if (!ArtManifests.Load().ModelsByFile.TryGetValue(assetPath, out ModelSpec spec))
            {
                context.LogImportWarning("[Art] not in any manifest: " + assetPath);
                return;
            }
            var m = (ModelImporter)assetImporter;
            m.importCameras = false;
            m.importLights = false;
            m.importVisibility = false;
            m.importBlendShapes = true;
            m.isReadable = false;
            m.importTangents = ModelImporterTangents.CalculateMikk;
            m.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
            m.materialLocation = ModelImporterMaterialLocation.InPrefab;
            m.optimizeGameObjects = false; // sockets are looked up by name
            bool animation = spec.Kind == ModelKind.HumanoidAnimation || spec.Kind == ModelKind.GenericAnimation;
            m.importAnimation = animation;
            // Clip files hold only the armature; without this Unity folds that single node into the root and the avatar no longer fits.
            m.preserveHierarchy = animation;

            switch (spec.Kind)
            {
                case ModelKind.Static:
                    m.animationType = ModelImporterAnimationType.None;
                    break;
                case ModelKind.GenericAnimation:
                    m.animationType = ModelImporterAnimationType.Generic;
                    m.avatarSetup = ModelImporterAvatarSetup.NoAvatar; // curves bind by path
                    break;
                case ModelKind.Generic:
                    m.animationType = ModelImporterAnimationType.Generic;
                    m.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
                    break;
                case ModelKind.HumanoidSource:
                    m.animationType = ModelImporterAnimationType.Human;
                    m.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
                    break;
                default:
                    context.DependsOnArtifact(ArtManifests.HumanoidBase);
                    m.animationType = ModelImporterAnimationType.Human;
                    if (spec.Group == "Creatures")
                    {
                        // Creatures share the bone names but not the proportions, so each needs its own avatar.
                        // ArtPipeline writes the bone map: Unity's guess fails on rigs with extra limbs.
                        m.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
                    }
                    else
                    {
                        m.avatarSetup = ModelImporterAvatarSetup.CopyFromOther;
                        m.sourceAvatar = AssetDatabase.LoadAllAssetsAtPath(ArtManifests.HumanoidBase).OfType<Avatar>().FirstOrDefault();
                    }
                    break;
            }
        }

        private void OnPreprocessAnimation()
        {
            if (!assetPath.StartsWith("Assets/Art/", StringComparison.Ordinal)) return;
            if (!ArtManifests.Load().ModelsByFile.TryGetValue(assetPath, out ModelSpec spec) || (spec.Kind != ModelKind.HumanoidAnimation && spec.Kind != ModelKind.GenericAnimation)) return;
            var m = (ModelImporter)assetImporter;
            ModelImporterClipAnimation[] clips = m.defaultClipAnimations;
            double length = (double)spec.Raw["length_s"];
            foreach (ModelImporterClipAnimation c in clips)
            {
                c.name = spec.Id;
                c.loopTime = (bool)spec.Raw["loop"];
                if (spec.Kind == ModelKind.GenericAnimation) continue;
                bool rootMotion = (bool)spec.Raw["root_motion"];
                c.lockRootRotation = c.lockRootHeightY = c.lockRootPositionXZ = !rootMotion;
                c.keepOriginalOrientation = c.keepOriginalPositionY = c.keepOriginalPositionXZ = true;
                c.events = ((JArray)spec.Raw["events"]).Select(e => new AnimationEvent
                {
                    time = (float)((double)e["time"] / length), functionName = (string)e["function"],
                    messageOptions = SendMessageOptions.DontRequireReceiver,
                }).ToArray();
            }
            m.clipAnimations = clips;
        }
    }
}
