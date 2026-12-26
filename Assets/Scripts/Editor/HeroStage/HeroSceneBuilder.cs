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
            Light arm = null;
            foreach (HeroLamp k in file.lamps) arm = Glow(body, k);
            root.AddComponent<HeroSpell>().Wire(stage, arm, body.GetComponentsInChildren<SkinnedMeshRenderer>(true).Where(r => r.sharedMaterials.Any(m => m != null && m.name.EndsWith("_Glow"))).Append(Glint(body)).ToArray());
            Light gas = Object.FindObjectsByType<Light>(FindObjectsSortMode.None).First(l => l.name == "Gas lamp");
            Rim(root.transform, eye, gas);
            Far(root.transform, body, eye, gas);
            Shade(stage, gas);
            Spark(stage, gas);
            Wet(root.transform);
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
        private static void Rim(Transform hero, HeroCamera eye, Light gas)
        {
            var g = new GameObject("Hero rim");
            Light l = g.AddComponent<Light>();
            l.type = LightType.Spot;
            l.spotAngle = 112; // turned to her by HeroRim: all of her and little else
            l.innerSpotAngle = 90;
            HDAdditionalLightData d = g.AddComponent<HDAdditionalLightData>();
            l.lightUnit = LightUnit.Candela;
            l.intensity = 65;
            l.range = 3.9f; // not much further than to her: it should not run about on the stones
            l.useColorTemperature = true;
            l.colorTemperature = 6800;
            d.shapeRadius = 0.12f; // a wide one lies as a white blotch in the puddles
            d.volumetricDimmer = 0;
            d.EnableShadows(true); // without them it shone into her lids, her nose and the inside of her clothes
            d.shadowNearPlane = 0.2f;
            d.SetShadowResolutionOverride(true);
            d.SetShadowResolution(1024);
            HeroRim r = g.AddComponent<HeroRim>();
            r.Wire(hero, eye.GetComponent<Camera>(), gas);
            r.Follow();
        }

        // Lighter arm, paper and hair where she is small in the picture.
        private static void Far(Transform hero, GameObject body, HeroCamera eye, Light gas)
        {
            string[] kinds = { "Arm_Vellum", "Book_Paper", "Hair_Hair" };
            HeroFar.Part[] parts = body.GetComponentsInChildren<SkinnedMeshRenderer>(true)
                .SelectMany(r => r.sharedMaterials.Select((m, i) => new HeroFar.Part { skin = r, slot = i, kind = m == null ? -1 : System.Array.FindIndex(kinds, k => m.name.EndsWith(k)) }))
                .Where(p => p.kind >= 0 && (p.kind != 1 || p.skin.name.StartsWith("Bound_Covers"))).ToArray();
            var g = new GameObject("Values from far away");
            g.AddComponent<HeroFar>().Wire(hero, eye.GetComponent<Camera>(), parts);
            g.AddComponent<HeroIris>().Wire(hero, eye.GetComponent<Camera>(), gas, Object.FindFirstObjectByType<Volume>());
        }

        // What she takes away from the light on the ground.
        private static void Shade(Stage stage, Light gas)
        {
            GameObject g = GameObject.CreatePrimitive(PrimitiveType.Cube);
            g.name = "Shade of the hero";
            g.layer = 4; // the puddles need not mirror it
            Object.DestroyImmediate(g.GetComponent<Collider>());
            MeshRenderer r = g.GetComponent<MeshRenderer>();
            r.sharedMaterial = HeroStageBuild.Keep(new Material(Shader.Find("DrownedStar/Hero Shade")) { name = "M_Hero_Shade" }, HeroStageBuild.Materials + "/M_Hero_Shade.mat");
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.lightProbeUsage = LightProbeUsage.Off;
            g.AddComponent<HeroShade>().Wire(stage, gas);
        }

        // The glint in her eyes.
        private static void Spark(Stage stage, Light gas)
        {
            var g = new GameObject("Light in her eyes") { layer = 4 };
            g.AddComponent<MeshFilter>();
            MeshRenderer r = g.AddComponent<MeshRenderer>();
            r.sharedMaterial = HeroStageBuild.Keep(new Material(Shader.Find("DrownedStar/Hero Spark")) { name = "M_Hero_Spark" }, HeroStageBuild.Materials + "/M_Hero_Spark.mat");
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.lightProbeUsage = LightProbeUsage.Off;
            g.AddComponent<HeroSpark>().Wire(stage, gas, Object.FindObjectsByType<Light>(FindObjectsSortMode.None).First(l => l.name == "Night from above"));
        }

        // She stands in the rain: hem, boots and the foot of the book are soaked from below, shoulders, covers and book edges from above. Two decals that go with her; a dry place would leave them out.
        private static void Wet(Transform hero)
        {
            Wet(hero, "Wet from below", 0, 0.62f, (h, n) => Mathf.Max(1 - Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0.035f, 0.055f, h + 0.012f * n)), 0.85f * (1 - Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0.17f, 0.46f, h + 0.11f * n)))), 0.52f, 0.74f);
            Wet(hero, "Wet from above", 1.26f, 0.72f, (h, n) => Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0.02f, 0.26f, h + 0.05f * n)), 0.42f, 0.78f);
        }

        private static void Wet(Transform hero, string name, float from, float high, System.Func<float, float, float> wet, float darker, float smooth)
        {
            const int w = 128, h = 256;
            string id = name.Replace(" ", "");
            Texture2D colour = new(w, h, TextureFormat.RGBA32, true, false) { name = id + "_Colour", wrapMode = TextureWrapMode.Clamp }, mask = new(w, h, TextureFormat.RGBA32, true, true) { name = id + "_Mask", wrapMode = TextureWrapMode.Clamp };
            var a = new Color[w * h];
            var b = new Color[w * h];
            for (int i = 0; i < a.Length; i++)
            {
                float u = (i % w + 0.5f) / w, v = (i / w + 0.5f) / h, n = Mathf.PerlinNoise(u * 9, v * 4 + from * 7) + 0.5f * Mathf.PerlinNoise(u * 27, v * 9 + 3) - 0.75f, k = wet(v * high, n);
                a[i] = new Color(0.13f, 0.12f, 0.11f, k * darker);
                b[i] = new Color(0, 1, k, smooth);
            }
            colour.SetPixels(a); colour.Apply(true);
            mask.SetPixels(b); mask.Apply(true);
            var m = new Material(Shader.Find("HDRP/Decal")) { name = "M_Hero_" + id };
            m.SetTexture("_BaseColorMap", HeroStageBuild.Keep(colour, HeroStageBuild.Materials + "/" + id + "_Colour.asset"));
            m.SetTexture("_MaskMap", HeroStageBuild.Keep(mask, HeroStageBuild.Materials + "/" + id + "_Mask.asset"));
            foreach ((string p, float v) in new[] { ("_AffectAlbedo", 1f), ("_AffectNormal", 0f), ("_AffectMetal", 0f), ("_AffectAO", 0f), ("_AffectSmoothness", 1f), ("_AffectEmission", 0f), ("_MaskBlendSrc", 1f), ("_SmoothnessRemapMin", 0f), ("_SmoothnessRemapMax", 1f) }) m.SetFloat(p, v);
            m = HeroStageBuild.Keep(m, HeroStageBuild.Materials + "/M_Hero_" + id + ".mat");
            HDMaterial.ValidateMaterial(m);
            EditorUtility.SetDirty(m);
            var g = new GameObject(name);
            g.transform.SetParent(hero, false);
            g.transform.localPosition = new Vector3(0, from + high / 2, 0);
            DecalProjector d = g.AddComponent<DecalProjector>();
            d.material = m;
            d.size = new Vector3(1.9f, high, 1.9f);
            d.pivot = Vector3.zero;
            d.drawDistance = 60;
        }

        // The far point of each hole in her arm: a square that the shader turns to the camera, fixed to the lower arm.
        private static Renderer Glint(GameObject body)
        {
            SkinnedMeshRenderer arm = body.GetComponentsInChildren<SkinnedMeshRenderer>(true).First(r => r.name == "Body_ArmR_LOD0");
            Mesh all = arm.sharedMesh;
            int part = System.Array.FindIndex(arm.sharedMaterials, m => m != null && m.name.EndsWith("_Hue"));
            Transform bone = arm.bones.First(b => b.name == "RightLowerArm");
            Matrix4x4 into = all.bindposes[System.Array.IndexOf(arm.bones, bone)];
            Vector3[] points = all.vertices;
            var home = new Dictionary<Vector3Int, int>();
            int[] f = all.GetTriangles(part).Select(i => { Vector3Int k = Vector3Int.RoundToInt(points[i] * 20000); if (!home.TryGetValue(k, out int h)) home[k] = h = i; return h; }).ToArray();
            var of = f.Distinct().ToDictionary(i => i, i => i); // what hangs together
            int Root(int i) { while (of[i] != i) i = of[i]; return i; }
            for (int i = 0; i < f.Length; i += 3) { of[Root(f[i + 1])] = Root(f[i]); of[Root(f[i + 2])] = Root(f[i]); }
            var holes = new List<(Vector3 mid, Vector3 up, float sum)>(); // pieces of floor whose middles lie within 22 mm belong to one hole
            var bits = Enumerable.Range(0, f.Length / 3).GroupBy(i => Root(f[3 * i])).Select(g => g.Select(i =>
            {
                Vector3 a = into.MultiplyPoint3x4(points[f[3 * i]]), b = into.MultiplyPoint3x4(points[f[3 * i + 1]]), d = into.MultiplyPoint3x4(points[f[3 * i + 2]]), mid = (a + b + d) / 3, x = Vector3.Cross(b - a, d - a);
                return (mid, up: Vector3.Dot(x, new Vector3(mid.x, 0, mid.z)) < 0 ? -x : x); // some floors have two sides; the bone runs along y, out is away from it
            }).Aggregate((mid: Vector3.zero, up: Vector3.zero, sum: 0f), (q, e) => (q.mid + e.mid * e.up.magnitude, q.up + e.up, q.sum + e.up.magnitude))).OrderByDescending(q => q.sum).ToArray();
            foreach ((Vector3 mids, Vector3 up, float area) in bits)
            {
                Vector3 mid = mids / area;
                int at = holes.FindIndex(h => (h.mid / h.sum - mid).magnitude < 0.022f);
                if (at < 0) { if (area > 1e-4f) holes.Add((mid * area, up, area)); } else holes[at] = (holes[at].mid + mid * area, holes[at].up + up, holes[at].sum + area);
            }
            var v = new List<Vector3>(); var n = new List<Vector3>(); var c = new List<Vector2>(); var z = new List<Vector2>(); var t = new List<int>();
            foreach ((Vector3 mid, Vector3 up, float sum) in holes)
            {
                float wide = Mathf.Sqrt(sum / 2);
                Vector3 at = mid / sum, open = up.normalized;
                Debug.Log($"[HeroStage] hole in the arm at {at.ToString("F4")}, open towards {open.ToString("F2")}, {sum / 2 * 1e6f:F0} square mm");
                for (int q = 0; q < 4; q++) { v.Add(at + open * 0.008f); n.Add(open); c.Add(new Vector2(q % 2 * 2 - 1, q / 2 * 2 - 1)); z.Add(new Vector2(wide, wide)); }
                int k = v.Count - 4;
                t.AddRange(new[] { k, k + 1, k + 2, k + 2, k + 1, k + 3 });
            }
            var mesh = new Mesh { name = "Arm far points" };
            mesh.SetVertices(v); mesh.SetNormals(n); mesh.SetUVs(0, c); mesh.SetUVs(1, z); mesh.SetTriangles(t, 0);
            mesh.bounds = new Bounds(new Vector3(0, 0.15f, 0), Vector3.one * 0.6f);
            var g = new GameObject("Far points of the arm");
            g.transform.SetParent(bone, false);
            g.AddComponent<MeshFilter>().sharedMesh = HeroStageBuild.Keep(mesh, HeroStageBuild.SetArt + "/ArmFar.asset");
            MeshRenderer r = g.AddComponent<MeshRenderer>();
            r.sharedMaterial = HeroStageBuild.Keep(new Material(Shader.Find("DrownedStar/Hero Glint")) { name = "M_Arm_Far" }, HeroStageBuild.Materials + "/M_Arm_Far.mat");
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.lightProbeUsage = LightProbeUsage.Off;
            r.allowOcclusionWhenDynamic = false;
            return r;
        }

        internal static Light Glow(GameObject body, HeroLamp k)
        {
            Transform bone = body.GetComponentsInChildren<Transform>().FirstOrDefault(t => t.name == k.bone);
            if (bone == null || !ColorUtility.TryParseHtmlString(k.color, out Color c)) { Debug.LogWarning("[HeroStage] no place or colour for the light of " + k.zone); return null; }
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
            return l;
        }

        // Renderers by level, bounds wide enough for every pose, shadows from all.
        internal static void Meshes(GameObject root, GameObject body, HeroFile file)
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
            // The importer hangs a group of its own on every model with _LOD names. Two groups for the same meshes, and only the first one counts.
            foreach (LODGroup other in body.GetComponentsInChildren<LODGroup>(true)) Object.DestroyImmediate(other);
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
            s.exposure.value = -1; // stops. Seen past her the sky is no lamp; what it sends down is raised by as much further below
            s.multiplier.value = 1;
            s.updateMode.value = EnvironmentUpdateMode.OnChanged;
            Fog f = p.Add<Fog>(true);
            f.enabled.value = true;
            f.enableVolumetricFog.value = true;
            f.meanFreePath.value = 34;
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
            i.indirectDiffuseLightingMultiplier.value = 6.4f;
            i.reflectionLightingMultiplier.value = 2.3f;
            i.reflectionProbeIntensityMultiplier.value = 1;
            Bloom b = p.Add<Bloom>(true);
            b.quality.value = (int)ScalableSettingLevelParameter.Level.High;
            b.threshold.value = 0;
            b.intensity.value = 0.15f;
            b.scatter.value = 0.65f;
            // the film is balanced for the lamplit yard, not for daylight: lamps stay warm without turning wool and leather red
            WhiteBalance w = p.Add<WhiteBalance>(true);
            w.temperature.value = -10;
            w.tint.value = -1; // more, and cold light on skin and brick turns mauve; less, and the bricks under the lamp turn olive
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
