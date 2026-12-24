using System.Collections.Generic;
using System.IO;
using System.Linq;
using DrownedStar.Game.HeroStage;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;
using Stage = DrownedStar.Game.HeroStage.HeroStage;

namespace DrownedStar.Editor.HeroStage
{
    /// <summary>Puts hero, camera, light, air and set together and saves the scene. The scene is never edited by hand.</summary>
    public static class HeroSceneBuilder
    {
        /// <summary>Builds and saves the scene.</summary>
        public static void Build()
        {
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            RenderSettings.fog = false;
            Volume();
            HeroSet.Build();
            HeroCamera eye = Camera();
            Hero(eye);
            HeroStageBuild.Folder(Path.GetDirectoryName(HeroStageBuild.ScenePath).Replace('\\', '/'));
            if (!EditorSceneManager.SaveScene(scene, HeroStageBuild.ScenePath)) throw new IOException("scene not saved");
        }

        private static void Hero(HeroCamera eye)
        {
            var root = new GameObject("Hero");
            CharacterController c = root.AddComponent<CharacterController>();
            c.height = 1.8f; c.radius = 0.28f; c.center = new Vector3(0, 0.92f, 0); c.stepOffset = 0; c.skinWidth = 0.02f; c.minMoveDistance = 0;
            Stage stage = root.AddComponent<Stage>();
            root.AddComponent<HeroMover>();
            root.AddComponent<UIDocument>().panelSettings = Panel();
            root.AddComponent<HeroKeys>();
            root.transform.SetPositionAndRotation(HeroSet.Start, Quaternion.Euler(0, HeroSet.StartYaw, 0));
            GameObject asset = AssetDatabase.LoadAssetAtPath<GameObject>(HeroStageBuild.Model);
            var body = (GameObject)PrefabUtility.InstantiatePrefab(asset, root.transform);
            body.name = "Body";
            Animator animator = body.GetComponent<Animator>();
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            TextAsset json = AssetDatabase.LoadAssetAtPath<TextAsset>(HeroStageBuild.Json), clipsJson = AssetDatabase.LoadAssetAtPath<TextAsset>(HeroStageBuild.ClipsJson);
            HeroFile file = HeroFile.Read(json.text);
            Meshes(root, body, file);
            foreach (HeroLamp k in file.lamps) Glow(body, k);
            Rim(root.transform, eye);
            HeroClipSlot[] clips = HeroClips.Read(clipsJson.text).clips.Select(k => new HeroClipSlot { id = k.id, clip = HeroImport.ClipOf(HeroStageBuild.Hero + "/Anim_" + k.id + ".fbx") }).Where(k => k.clip != null).ToArray();
            stage.Wire(json, clipsJson, clips, animator, eye);
            HeroSet.Follow(root.transform);
            EditorUtility.SetDirty(stage);
        }

        // Text on the screen; its own panel, nothing shared with the menus of the game.
        private static PanelSettings Panel()
        {
            string theme = HeroStageBuild.Settings + "/HeroStage.tss";
            if (!File.Exists(theme)) { File.WriteAllText(theme, "@import url(\"unity-theme://default\");\n"); AssetDatabase.ImportAsset(theme); }
            PanelSettings p = ScriptableObject.CreateInstance<PanelSettings>();
            p.name = "HeroStagePanel";
            p.themeStyleSheet = AssetDatabase.LoadAssetAtPath<ThemeStyleSheet>(theme);
            p.scaleMode = PanelScaleMode.ScaleWithScreenSize;
            p.referenceResolution = new Vector2Int(1920, 1080);
            p.match = 1;
            return HeroStageBuild.Keep(p, HeroStageBuild.Settings + "/HeroStagePanel.asset");
        }

        // The light at her back. ART_DIRECTION 3 has 60 lm of 2200 K; that turned hair and coat brown, so it is cold here and lies mostly on the ground.
        private static void Rim(Transform hero, HeroCamera eye)
        {
            var g = new GameObject("Hero rim");
            Light l = g.AddComponent<Light>();
            l.type = LightType.Point;
            HDAdditionalLightData d = g.AddComponent<HDAdditionalLightData>();
            l.lightUnit = LightUnit.Lumen;
            l.intensity = LightUnitUtils.ConvertIntensity(l, 820, LightUnit.Lumen, LightUnitUtils.GetNativeLightUnit(LightType.Point));
            l.range = 5.5f;
            l.useColorTemperature = true;
            l.colorTemperature = 6800;
            d.shapeRadius = 0.12f; // a wide one lies as a white blotch in the puddles
            d.volumetricDimmer = 0;
            d.EnableShadows(false);
            HeroRim r = g.AddComponent<HeroRim>();
            r.Wire(hero, eye.GetComponent<Camera>());
            r.Follow();
        }

        private static void Glow(GameObject body, HeroLamp k)
        {
            Transform bone = body.GetComponentsInChildren<Transform>().FirstOrDefault(t => t.name == k.bone);
            if (bone == null || !ColorUtility.TryParseHtmlString(k.color, out Color c)) { Debug.LogWarning("[HeroStage] no place or colour for the light of " + k.zone); return; }
            var g = new GameObject(k.zone);
            g.transform.SetParent(bone, false);
            g.transform.localPosition = new Vector3(-k.at[0], k.at[1], k.at[2]);
            Light l = g.AddComponent<Light>();
            l.type = LightType.Point;
            HDAdditionalLightData d = g.AddComponent<HDAdditionalLightData>();
            l.lightUnit = LightUnit.Lumen;
            l.intensity = LightUnitUtils.ConvertIntensity(l, k.lumen, LightUnit.Lumen, LightUnitUtils.GetNativeLightUnit(LightType.Point));
            l.range = k.range;
            l.useColorTemperature = false;
            l.color = c;
            d.shapeRadius = 0.02f;
            d.affectSpecular = true;
            d.volumetricDimmer = 0;
            d.EnableShadows(false);
        }

        // Renderers by level, bounds wide enough for every pose, shadows from all.
        private static void Meshes(GameObject root, GameObject body, HeroFile file)
        {
            var levels = new SortedDictionary<int, List<Renderer>>();
            Transform hips = body.GetComponentsInChildren<Transform>().First(t => t.name == "Hips");
            Material glow = HeroMaterials.For(new[] { "Arm_Glow" })["Arm_Glow"];
            foreach (SkinnedMeshRenderer r in body.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                int cut = r.name.LastIndexOf("_LOD"), level = cut > 0 ? int.Parse(r.name[(cut + 4)..]) : 0;
                if (!levels.TryGetValue(level, out List<Renderer> list)) levels[level] = list = new List<Renderer>();
                list.Add(r);
                r.rootBone = hips;
                Material[] worn = r.sharedMaterials;
                if (worn.Length > 0 && worn[^1] != null && worn[^1].name.EndsWith("_Hue")) r.sharedMaterials = worn.Append(glow).ToArray(); // one more than the mesh has parts: the last part, the floor of the holes, is drawn once more, as light over the finished picture
                r.localBounds = new Bounds(Vector3.zero, Vector3.one * 2.6f);
                r.updateWhenOffscreen = false;
                r.skinnedMotionVectors = true;
                r.quality = SkinQuality.Bone4;
                r.allowOcclusionWhenDynamic = false;
                r.lightProbeUsage = LightProbeUsage.Off;
                bool glass = r.sharedMaterials.All(m => m != null && (m.name.EndsWith("_Cornea") || m.name.EndsWith("_Tear")));
                r.shadowCastingMode = glass ? ShadowCastingMode.Off : ShadowCastingMode.On;
                // baked clothes would show skin through them if a layer vanished one level earlier: all zones change together
                foreach (Material m in r.sharedMaterials) if (m == null) Debug.LogWarning("[HeroStage] no material in " + r.name);
            }
            LODGroup g = root.AddComponent<LODGroup>();
            g.fadeMode = LODFadeMode.None;
            g.SetLODs(levels.Select((l, i) => new LOD(file.lods[Mathf.Min(i, file.lods.Length - 1)] * (i < file.lods.Length ? 1 : 0.5f), l.Value.ToArray())).ToArray());
            g.localReferencePoint = new Vector3(0, 0.95f, 0);
            g.size = 1.95f;
        }

        private static HeroCamera Camera()
        {
            var g = new GameObject("Camera") { tag = "MainCamera" };
            Camera c = g.AddComponent<Camera>();
            c.farClipPlane = 120;
            c.allowHDR = true;
            g.AddComponent<AudioListener>();
            HDAdditionalCameraData d = g.AddComponent<HDAdditionalCameraData>();
            d.clearColorMode = HDAdditionalCameraData.ClearColorMode.Sky;
            d.antialiasing = HDAdditionalCameraData.AntialiasingMode.TemporalAntialiasing;
            d.TAAQuality = HDAdditionalCameraData.TAAQualityLevel.High;
            d.taaSharpenStrength = 0.4f;
            d.dithering = true;
            return g.AddComponent<HeroCamera>();
        }

        // Air, exposure and film. All numbers physical; the exposure is fixed, so a picture never drifts.
        private static void Volume()
        {
            string path = HeroStageBuild.Settings + "/HeroStageVolume.asset";
            HeroStageBuild.Folder(HeroStageBuild.Settings);
            AssetDatabase.DeleteAsset(path);
            VolumeProfile p = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(p, path);
            Exposure e = p.Add<Exposure>(true);
            e.mode.value = ExposureMode.Fixed;
            e.fixedExposure.value = 1.85f;
            e.compensation.value = 0;
            VisualEnvironment v = p.Add<VisualEnvironment>(true);
            v.skyType.value = (int)SkyType.HDRI;
            v.skyAmbientMode.value = SkyAmbientMode.Dynamic;
            HDRISky s = p.Add<HDRISky>(true);
            s.hdriSky.value = AssetDatabase.LoadAssetAtPath<Cubemap>(HeroSet.SkyPath);
            s.skyIntensityMode.value = SkyIntensityMode.Exposure; // the picture is already in nits
            s.exposure.value = 0;
            s.multiplier.value = 1;
            s.updateMode.value = EnvironmentUpdateMode.OnChanged;
            Fog f = p.Add<Fog>(true);
            f.enabled.value = true;
            f.enableVolumetricFog.value = true;
            f.meanFreePath.value = 27;
            f.baseHeight.value = 0;
            f.maximumHeight.value = 9;
            f.albedo.value = new Color(0.70f, 0.74f, 0.73f);
            f.anisotropy.value = 0.35f;
            f.globalLightProbeDimmer.value = 1;
            f.depthExtent.value = 40;
            f.denoisingMode.value = FogDenoisingMode.Gaussian;
            f.colorMode.value = FogColorMode.SkyColor;
            f.maxFogDistance.value = 120;
            f.tint.value = new Color(0.86f, 0.92f, 0.94f);
            // the sky itself stays night, what it sends down is a little more than that
            IndirectLightingController i = p.Add<IndirectLightingController>(true);
            i.indirectDiffuseLightingMultiplier.value = 3.2f;
            i.reflectionLightingMultiplier.value = 1.6f;
            i.reflectionProbeIntensityMultiplier.value = 1;
            Bloom b = p.Add<Bloom>(true);
            b.quality.value = (int)ScalableSettingLevelParameter.Level.High;
            b.threshold.value = 0;
            b.intensity.value = 0.15f;
            b.scatter.value = 0.65f;
            // the film is balanced for the lamplit yard, not for daylight: lamps stay warm without turning wool and leather red
            WhiteBalance w = p.Add<WhiteBalance>(true);
            w.temperature.value = -10;
            w.tint.value = 2;
            ColorAdjustments k = p.Add<ColorAdjustments>(); // ACES drives lamplight on dark cloth towards red
            k.saturation.Override(-14);
            Tonemapping t = p.Add<Tonemapping>(true);
            t.mode.value = TonemappingMode.ACES;
            Vignette g = p.Add<Vignette>(true);
            g.intensity.value = 0.25f;
            g.smoothness.value = 0.45f;
            FilmGrain n = p.Add<FilmGrain>(true);
            n.type.value = FilmGrainLookup.Thin2;
            n.intensity.value = 0.15f;
            ScreenSpaceAmbientOcclusion o = p.Add<ScreenSpaceAmbientOcclusion>(true);
            o.quality.value = (int)ScalableSettingLevelParameter.Level.High;
            o.intensity.value = 1.1f;
            o.radius.value = 0.6f;
            o.directLightingStrength.value = 0.1f;
            HDShadowSettings h = p.Add<HDShadowSettings>(true);
            h.maxShadowDistance.value = 45;
            h.cascadeShadowSplitCount.value = 2;
            h.cascadeShadowSplit0.value = 0.55f;
            ContactShadows cs = p.Add<ContactShadows>(true);
            cs.enable.value = true;
            cs.length.value = 0.08f;
            cs.opacity.value = 0.85f;
            DiffusionProfileList l = p.Add<DiffusionProfileList>(true);
            l.diffusionProfiles.value = new[] { "HeroSkin", "HeroVellum", "HeroCloth" }.Select(q => AssetDatabase.LoadAssetAtPath<DiffusionProfileSettings>(HeroStageBuild.Settings + "/" + q + ".asset")).Where(q => q != null).ToArray();
            foreach (VolumeComponent q in p.components) if (!AssetDatabase.Contains(q)) AssetDatabase.AddObjectToAsset(q, p);
            EditorUtility.SetDirty(p);
            AssetDatabase.SaveAssets();
            var holder = new GameObject("Air");
            Volume vol = holder.AddComponent<Volume>();
            vol.isGlobal = true;
            vol.priority = 10;
            vol.sharedProfile = p;
        }
    }
}
