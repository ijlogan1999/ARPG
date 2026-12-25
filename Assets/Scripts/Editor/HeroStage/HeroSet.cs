using System.Collections.Generic;
using System.IO;
using System.Linq;
using DrownedStar.Game.HeroStage;
using DrownedStar.Game.World;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;

namespace DrownedStar.Editor.HeroStage
{
    /// <summary>The place: a wet corner behind a cannery at night. Shapes from tools/blender/hero/stage/set.py, stone and iron from CC0 scans.</summary>
    public static class HeroSet
    {
        public static readonly Vector3 Start = new(1.5f, 0, 1.2f);
        public const float StartYaw = 215;
        private const string Textures = HeroStageBuild.SetArt + "/Textures", Materials = HeroStageBuild.SetArt + "/Materials";
        private static readonly string[] Pieces = { "Ground", "Walls", "Things", "Lamp", "Flame", "Far" };
        private static readonly Vector3 Flame = new(-1.05f, 3.24f, 4.38f);
        private const int Unmirrored = 4; // Unity's own layer "Water": ground, water and rain, which the puddles need not mirror

        /// <summary>Texture and model settings of the set.</summary>
        public static void ImportArt()
        {
            HeroStageBuild.Folder(Textures);
            HeroStageBuild.Folder(Materials);
            HeroImport.TextureSettings(Textures, 2048);
            Sky();
            foreach (string piece in Pieces) Shape(HeroStageBuild.SetArt + "/Stage_" + piece + ".fbx");
        }

        /// <summary>The sky as a cube.</summary>
        public const string SkyPath = Textures + "/T_Stage_Sky.exr";

        private static void Sky()
        {
            if (AssetImporter.GetAtPath(SkyPath) is not TextureImporter t) throw new FileNotFoundException("no " + SkyPath + ", run tools/blender/hero/stage/set.py");
            string before = EditorJsonUtility.ToJson(t);
            t.textureType = TextureImporterType.Default;
            t.textureShape = TextureImporterShape.TextureCube;
            t.generateCubemap = TextureImporterGenerateCubemap.Cylindrical;
            t.sRGBTexture = false;
            t.mipmapEnabled = false;
            t.maxTextureSize = 2048;
            t.wrapMode = TextureWrapMode.Clamp;
            t.filterMode = FilterMode.Bilinear;
            t.textureCompression = TextureImporterCompression.CompressedHQ;
            if (EditorJsonUtility.ToJson(t) != before) t.SaveAndReimport();
        }

        private static void Shape(string path)
        {
            if (AssetImporter.GetAtPath(path) is not ModelImporter m) throw new FileNotFoundException("no " + path + ", run tools/blender/hero/stage/set.py");
            m.animationType = ModelImporterAnimationType.None;
            m.importAnimation = m.importBlendShapes = m.importCameras = m.importLights = m.importVisibility = false;
            m.importNormals = ModelImporterNormals.Import;
            m.importTangents = ModelImporterTangents.CalculateMikk;
            m.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
            m.materialLocation = ModelImporterMaterialLocation.InPrefab;
            foreach (AssetImporter.SourceAssetIdentifier id in m.GetExternalObjectMap().Keys.ToArray()) m.RemoveRemap(id);
            m.SaveAndReimport();
            foreach (string slot in AssetDatabase.LoadAllAssetsAtPath(path).OfType<Material>().Select(q => q.name).Distinct())
                m.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), slot), Stuff(slot));
            m.SaveAndReimport();
        }

        /// <summary>Builds the set in the open scene.</summary>
        public static void Build()
        {
            var root = new GameObject("Set").transform;
            foreach (string piece in Pieces)
            {
                var g = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(HeroStageBuild.SetArt + "/Stage_" + piece + ".fbx"), root);
                g.name = piece;
                foreach (MeshRenderer r in g.GetComponentsInChildren<MeshRenderer>())
                {
                    // the walls are shells without a back, so both sides hold off the light
                    r.shadowCastingMode = piece is "Ground" or "Flame" or "Lamp" ? ShadowCastingMode.Off : piece is "Walls" or "Far" ? ShadowCastingMode.TwoSided : ShadowCastingMode.On;
                    r.lightProbeUsage = LightProbeUsage.Off;
                    if (piece == "Ground") r.gameObject.layer = Unmirrored;
                }
            }
            Solid(root, "Floor", new Vector3(0, -0.57f, 0), new Vector3(60, 1, 60)).layer = 2;
            Solid(root, "Cannery", new Vector3(-5, 2, 5.6f), new Vector3(40, 6, 1));
            Solid(root, "Yard wall", new Vector3(6, 2, -5), new Vector3(1, 6, 40));
            Solid(root, "End left", new Vector3(-13.5f, 2, 0), new Vector3(1, 6, 40));
            Solid(root, "End near", new Vector3(-5, 2, -12.5f), new Vector3(40, 6, 1));
            // upright blocks instead of the shapes themselves: nothing to climb on or to slip into
            foreach (Block b in JsonUtility.FromJson<Blocks>(File.ReadAllText(HeroStageBuild.SetArt + "/Stage_Solids.json")).solids)
            {
                GameObject g = Solid(root, b.name, new Vector3(b.x, 1.5f, b.z), new Vector3(b.length, 3, b.width), b.round);
                g.transform.rotation = Quaternion.Euler(0, b.yaw, 0);
                g.layer = 2; // Ignore Raycast: the close camera looks over them
            }
            Light lamp = Lights(root);
            Renderer water = Water(root);
            water.gameObject.AddComponent<HeroGround>().Wire(AssetDatabase.LoadAssetAtPath<Texture2D>(Textures + "/T_Stage_Depth.png"));
            Mirrors(root);
            Rain(root, water, lamp);
        }

        [System.Serializable] private sealed class Block { public string name; public float x, z, length, width, yaw; public bool round; }
        [System.Serializable] private sealed class Blocks { public Block[] solids; }

        private static GameObject Solid(Transform root, string name, Vector3 at, Vector3 size, bool round = false)
        {
            var g = new GameObject(name);
            g.transform.SetParent(root, false);
            g.transform.position = at;
            if (!round) { g.AddComponent<BoxCollider>().size = size; return g; }
            CapsuleCollider c = g.AddComponent<CapsuleCollider>();
            c.radius = size.x / 2;
            c.height = size.y + size.x;
            return g;
        }

        // ------------------------------------------------------------------ materials
        private static Material Stuff(string slot)
        {
            string path = Materials + "/M_" + slot + ".mat";
            Material m = slot switch
            {
                "Stage_Ground" => Ground(),
                "Stage_Wall" or "Stage_Wall1" => Wall("Brick", 2.5f),
                "Stage_Fill" => Layers("HDRP/LayeredLit", // bricks as large as those of the wall; its own tints, those of the wall make these pale bricks olive
                    ("BrickFill", 1.1f, new Color(0.78f, 0.81f, 0.80f), 0.05f, 0.75f), ("BrickFill", 1.1f, new Color(0.565f, 0.585f, 0.58f), 0.22f, 0.62f), ("Lime", 2.1f, new Color(0.8f, 0.8f, 0.78f), 0, 0.6f)),
                "Stage_Brick" => Plain("BrickOne", 1.3f, 1, new Color(0.68f, 0.77f, 0.80f)),
                "Stage_Stone" => Plain("Stone", 2),
                "Stage_Iron" or "Stage_LampFrame" => Plain("Iron", 2),
                "Stage_OldIron" => Layers("HDRP/LayeredLit", ("Iron", 1.2f, new Color(0.88f, 0.81f, 0.75f), 0, 0.8f), ("Rust", 1.2f, new Color(0.74f, 0.84f, 0.92f), 0, 0.5f), ("Rust", 1.2f, new Color(0.74f, 0.84f, 0.92f), 0, 0.5f)),
                "Stage_Sign" => Plain("Sign", 1),
                "Stage_Heap" => Boards("Heap", 1, new Color(0.97f, 0.97f, 0.97f), new Color(0.87f, 0.87f, 0.88f), new Color(0.95f, 0.93f, 0.85f)),
                "Stage_Cable" => Smooth(new Color(0.0128f, 0.0122f, 0.0116f), 0.38f),
                "Stage_Porcelain" => Smooth(new Color(0.17f, 0.12f, 0.085f), 0.55f), // brown glaze: white ones were a string of small lamps on the darkest wall
                "Stage_Sail" => Smooth(new Color(0.066f, 0.059f, 0.047f), 0.2f),
                "Stage_Wood" => Plain("Wood", 2),
                "Stage_ShedPaint" => Boards("Paint", 4, new Color(0.89f, 0.89f, 0.88f), new Color(0.74f, 0.74f, 0.74f), new Color(0.67f, 0.64f, 0.59f)),
                "Stage_ShedTar" => Boards("Tar", 4, new Color(0.98f, 0.98f, 0.98f), new Color(0.87f, 0.87f, 0.88f), new Color(0.99f, 0.95f, 0.90f)),
                "Stage_ShedGrey" => Boards("Grey", 4, new Color(0.89f, 0.89f, 0.88f), new Color(0.74f, 0.74f, 0.75f), new Color(0.74f, 0.71f, 0.65f)),
                "Stage_ShedShingle" => Boards("Shingle", 8, new Color(0.85f, 0.85f, 0.84f), new Color(0.71f, 0.72f, 0.72f), new Color(0.68f, 0.67f, 0.61f)),
                "Stage_RoofShingle" => Boards("Shingle", 8, new Color(0.72f, 0.72f, 0.72f), new Color(0.62f, 0.62f, 0.63f), new Color(0.63f, 0.64f, 0.57f), 0.05f, 0.75f),
                "Stage_RoofPaper" => Boards("TarPaper", 4, new Color(0.95f, 0.95f, 0.95f), new Color(0.82f, 0.82f, 0.83f), new Color(0.88f, 0.87f, 0.80f), 0.05f, 0.55f), // glossier, and every lap is a white stripe
                "Stage_Footing" => Boards("Stone", 2, new Color(0.93f, 0.93f, 0.93f), new Color(0.77f, 0.77f, 0.77f), new Color(0.78f, 0.76f, 0.69f), 0, 0.8f),
                "Stage_TrimSlate" => Plain("Paint", 4, 0.7f, new Color(0.74f, 0.77f, 0.75f)),
                "Stage_TrimBrown" => Plain("Paint", 4, 0.7f, new Color(0.71f, 0.67f, 0.62f)),
                "Stage_TrimBone" => Plain("Paint", 4, 0.7f, new Color(0.91f, 0.90f, 0.88f)),
                "Stage_ShedIron" => Plain("Rust", 1.6f, 0.8f, new Color(0.74f, 1, 1)),
                "Stage_Pane" => Plain("Pane", 1),
                "Stage_ShedRope" => Smooth(new Color(0.045f, 0.036f, 0.026f), 0.3f),
                "Stage_Marks" => Cover("Marks"),
                "Stage_Net" => Cover("Net"),
                "Stage_Glass" => Smooth(new Color(0.012f, 0.014f, 0.016f), 0.93f),
                "Stage_Black" => Smooth(new Color(0.002f, 0.002f, 0.002f), 0.3f),
                "Stage_Rope" => Smooth(new Color(0.09f, 0.066f, 0.040f), 0.35f),
                "Stage_Mantle" => Glow(new Color(1, 0.62f, 0.26f), 900),
                "Stage_LampGlass" => Pane(),
                _ => Smooth(Color.grey, 0.4f)
            };
            m.name = "M_" + slot;
            Material kept = HeroStageBuild.Keep(m, path);
            HDMaterial.ValidateMaterial(kept);
            EditorUtility.SetDirty(kept);
            return kept;
        }

        private static Texture Map(string name) => AssetDatabase.LoadAssetAtPath<Texture2D>(Textures + "/T_Stage_" + name + ".png");

        private static string Relief(string set) => (set is "BrickOne" or "Lime" ? "Stone" : set) + "_Normal"; // the same scan

        private static Material Plain(string set, float size, float most = 1, Color? tint = null)
        {
            var m = new Material(Shader.Find("HDRP/Lit"));
            m.SetColor("_BaseColor", tint ?? Color.white);
            m.SetTexture("_BaseColorMap", Map(set + "_BaseColor"));
            m.SetTexture("_NormalMap", Map(Relief(set)));
            m.SetTexture("_MaskMap", Map(set + "_MaskMap"));
            m.SetTextureScale("_BaseColorMap", Vector2.one / size);
            m.SetFloat("_Metallic", 1);
            m.SetFloat("_SmoothnessRemapMin", 0);
            m.SetFloat("_SmoothnessRemapMax", most);
            m.SetFloat("_EnableGeometricSpecularAA", 1);
            return m;
        }

        private static Material Smooth(Color c, float smooth)
        {
            var m = new Material(Shader.Find("HDRP/Lit"));
            m.SetColor("_BaseColor", c.gamma);
            m.SetFloat("_Smoothness", smooth);
            return m;
        }

        private static Material Glow(Color c, float nits)
        {
            var m = new Material(Shader.Find("HDRP/Lit"));
            m.SetColor("_BaseColor", Color.black);
            m.SetFloat("_UseEmissiveIntensity", 0);
            m.SetColor("_EmissiveColor", c * nits);
            m.SetFloat("_AlbedoAffectEmissive", 0);
            return m;
        }

        private static Material Pane()
        {
            Material m = Smooth(new Color(0.10f, 0.085f, 0.06f, 1), 0.88f);
            HDMaterial.SetSurfaceType(m, true);
            Color c = m.GetColor("_BaseColor");
            c.a = 0.16f;
            m.SetColor("_BaseColor", c);
            m.SetColor("_EmissiveColor", new Color(1, 0.55f, 0.2f) * 7);
            m.SetFloat("_DoubleSidedEnable", 1);
            m.SetFloat("_EnableFogOnTransparent", 1);
            return m;
        }

        // Layers: what is there, the same thing wet (vertex red), and what the water left behind (vertex green).
        private static Material Layers(string shader, params (string set, float size, Color tint, float min, float max)[] layers)
        {
            var m = new Material(Shader.Find(shader));
            m.SetFloat("_LayerCount", layers.Length);
            m.SetFloat("_VertexColorMode", 2);
            m.SetTexture("_LayerMaskMap", Map("Patches_Mask"));
            m.SetTextureScale("_LayerMaskMap", Vector2.one / 3.1f);
            for (int i = 0; i < layers.Length; i++)
            {
                (string set, float size, Color tint, float min, float max) = layers[i];
                m.SetTexture("_BaseColorMap" + i, Map(set + "_BaseColor"));
                m.SetTexture("_NormalMap" + i, Map(Relief(set)));
                m.SetTexture("_MaskMap" + i, Map(set + "_MaskMap"));
                m.SetTextureScale("_BaseColorMap" + i, Vector2.one / size);
                m.SetColor("_BaseColor" + i, tint);
                m.SetFloat("_Metallic" + i, 1);
                m.SetFloat("_SmoothnessRemapMin" + i, min);
                m.SetFloat("_SmoothnessRemapMax" + i, max);
                m.SetFloat("_NormalScale" + i, 1);
            }
            m.SetFloat("_EnableGeometricSpecularAA", 1);
            return m;
        }

        // Dry, wet (darker and smoother), and lime. Less red than the scans, and more so than by eye in daylight: under a cold sky red brick turns mauve, and the world is slate and tobacco (ART_BIBLE).
        private static Material Wall(string set, float size) => Layers("HDRP/LayeredLit",
            (set, size, new Color(0.76f, 0.90f, 0.86f), 0.05f, 0.75f),
            (set, size, new Color(0.55f, 0.645f, 0.625f), 0.22f, 0.62f), // wet brick shines broadly, it does not mirror the lamp
            ("Lime", 2.1f, new Color(0.8f, 0.8f, 0.78f), 0, 0.6f));

        // Boards and shingles: dry, wet (vertex red) and with mud on them (vertex green). The same boards three times, so the grain stays.
        private static Material Boards(string set, float size, Color dry, Color wet, Color mud, float min = 0, float max = 0.62f) => Layers("HDRP/LayeredLit",
            (set, size, dry, min, max), (set, size, wet, 0.18f, 0.80f), (set, size, mud, 0, 0.45f));

        // Painted letters and hanging nets: thin things with holes, drawn over what is behind them.
        private static Material Cover(string set)
        {
            var m = new Material(Shader.Find("HDRP/Lit"));
            HDMaterial.SetSurfaceType(m, true);
            m.SetTexture("_BaseColorMap", Map(set + "_BaseColor"));
            m.SetFloat("_Smoothness", 0.3f);
            m.SetFloat("_EnableFogOnTransparent", 1);
            m.SetFloat("_TransparentZWrite", 0);
            m.SetFloat("_EnableBlendModePreserveSpecularLighting", 0);
            m.SetShaderPassEnabled("ShadowCaster", false);
            return m;
        }

        // Cobbles that stand out of the silt; both are raised by tessellation, the higher one is seen.
        private static Material Ground()
        {
            Material m = Layers("HDRP/LayeredLitTessellation",
                ("Cobble", 2, new Color(0.80f, 0.80f, 0.80f), 0.20f, 0.98f),
                ("Cobble", 2, new Color(0.52f, 0.53f, 0.55f), 0.45f, 1),
                ("Silt", 1.3f, Color.white, 0.05f, 0.40f)); // dull: under a puddle the lamp glittered in its ripples like on foil
            m.SetFloat("_UseHeightBasedBlend", 1);
            m.SetFloat("_HeightTransition", 0.008f); // metres: dirt ends where a stone rises out of it
            m.SetFloat("_DisplacementMode", 3);
            m.SetFloat("_DisplacementLockTilingScale", 0);
            (string set, float high, float middle)[] relief = { ("Cobble", 0.030f, 0.5f), ("Cobble", 0.030f, 0.5f), ("Silt", 0.014f, 1.1f) };
            for (int i = 0; i < relief.Length; i++)
            {
                (string set, float high, float middle) = relief[i];
                m.SetTexture("_HeightMap" + i, Map(set + "_Height"));
                m.SetFloat("_HeightMapParametrization" + i, 1);
                m.SetFloat("_HeightTessAmplitude" + i, high * 100);
                m.SetFloat("_HeightTessCenter" + i, middle);
                m.SetFloat("_HeightAmplitude" + i, high);
                m.SetFloat("_HeightCenter" + i, middle);
            }
            m.SetFloat("_TessellationMode", 0);
            m.SetFloat("_TessellationFactor", 14);
            m.SetFloat("_TessellationFactorMinDistance", 24);
            m.SetFloat("_TessellationFactorMaxDistance", 60);
            m.SetFloat("_TessellationFactorTriangleSize", 9);
            m.SetFloat("_TessellationBackFaceCullEpsilon", -0.25f);
            return m;
        }

        // ------------------------------------------------------------------ light
        private static Light Lights(Transform root)
        {
            var night = new GameObject("Night from above").transform;
            night.SetParent(root, false);
            night.rotation = Quaternion.Euler(50, 278, 0);
            Light m = night.gameObject.AddComponent<Light>();
            m.type = LightType.Directional;
            HDAdditionalLightData md = night.gameObject.AddComponent<HDAdditionalLightData>();
            m.lightUnit = LightUnit.Lux;
            m.intensity = 13;
            m.useColorTemperature = true;
            m.colorTemperature = 5600;
            m.color = new Color(0.87f, 0.87f, 0.87f); // no more blue than that: under a slate light old linen turns olive
            md.angularDiameter = 2.5f;
            md.volumetricDimmer = 1.5f;
            md.EnableShadows(true);
            md.SetShadowResolutionOverride(true);
            md.SetShadowResolution(512); // overcast: a coarse map gives soft edges

            var lamp = new GameObject("Gas lamp").transform;
            lamp.SetParent(root, false);
            lamp.position = Flame;
            Light l = lamp.gameObject.AddComponent<Light>();
            l.type = LightType.Point;
            HDAdditionalLightData ld = lamp.gameObject.AddComponent<HDAdditionalLightData>();
            l.lightUnit = LightUnit.Lumen;
            l.intensity = LightUnitUtils.ConvertIntensity(l, 6000, LightUnit.Lumen, LightUnitUtils.GetNativeLightUnit(LightType.Point));
            l.range = 18;
            l.useColorTemperature = true;
            l.colorTemperature = 4200; // a gas mantle; tobacco, not orange (ART_BIBLE). Yellower, and the black coat is chocolate on this side and navy on the other
            ld.shapeRadius = 0.07f;
            ld.volumetricDimmer = 1.2f;
            ld.useContactShadow.useOverride = true;
            ld.useContactShadow.@override = true;
            ld.EnableShadows(true);
            ld.shadowNearPlane = 0.05f;
            ld.SetShadowResolutionOverride(true);
            ld.SetShadowResolution(1024); // HeroRim takes a finer one while the camera is close to her
            ld.SetCookie(Shade());
            lamp.gameObject.AddComponent<LampFlicker>().Configure(0.04f);
            Bounce(root, "Light off the wall", new Vector3(Flame.x, 2.1f, Flame.z + 1.4f), 1300);
            Bounce(root, "Light off the stones", new Vector3(Flame.x - 2.6f, -1.1f, Flame.z - 2.1f), 1700);
            Bounce(root, "Light off the stones, right", new Vector3(Flame.x + 2.6f, -1.1f, Flame.z - 2.1f), 1700);
            Bounce(root, "Light off the stones, near", new Vector3(Flame.x, -0.5f, Flame.z), 6000, 3.2f); // the lit stones right under the lamp, only for who stands there: from so steep above, the hollow of the cheek was a black patch (D696)
            return l;
        }

        // What the lit wall and the lit wet ground give back into the yard. Without them a face beside the lamp has black holes for cheeks, and whoever stands before the lit wall looks cut out.
        // They stand behind the bricks and below the stones, so these stay as they are.
        private static void Bounce(Transform root, string name, Vector3 at, float lumen, float range = 9)
        {
            Transform wall = new GameObject(name).transform;
            wall.SetParent(root, false);
            wall.position = at;
            Light l = wall.gameObject.AddComponent<Light>();
            l.type = LightType.Point;
            HDAdditionalLightData d = wall.gameObject.AddComponent<HDAdditionalLightData>();
            l.lightUnit = LightUnit.Lumen;
            l.intensity = LightUnitUtils.ConvertIntensity(l, lumen, LightUnit.Lumen, LightUnitUtils.GetNativeLightUnit(LightType.Point));
            l.range = range;
            l.useColorTemperature = true;
            l.colorTemperature = 3700;
            l.color = new Color(1, 0.93f, 0.87f);
            d.affectSpecular = false;
            d.volumetricDimmer = 0;
            d.EnableShadows(false);
        }

        // What roof, floor and bars of the lantern hold back. A mantle is wide and near to them, so all edges are soft; a shadow map would draw them hard.
        private static Cubemap Shade()
        {
            const int n = 64;
            var c = new Cubemap(n, TextureFormat.RGBA32, true) { name = "LampShade" };
            foreach (CubemapFace face in new[] { CubemapFace.PositiveX, CubemapFace.NegativeX, CubemapFace.PositiveY, CubemapFace.NegativeY, CubemapFace.PositiveZ, CubemapFace.NegativeZ })
            {
                var px = new Color[n * n];
                for (int i = 0; i < px.Length; i++)
                {
                    float a = 2 * (i % n + 0.5f) / n - 1, b = 1 - 2 * (i / n + 0.5f) / n;
                    Vector3 d = (face switch
                    {
                        CubemapFace.PositiveX => new Vector3(1, b, -a), CubemapFace.NegativeX => new Vector3(-1, b, a),
                        CubemapFace.PositiveY => new Vector3(a, 1, -b), CubemapFace.NegativeY => new Vector3(a, -1, b),
                        CubemapFace.PositiveZ => new Vector3(a, b, 1), _ => new Vector3(-a, b, -1)
                    }).normalized;
                    float up = Mathf.Asin(d.y) * Mathf.Rad2Deg, round = Mathf.Repeat(Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg, 90) - 45;
                    float roof = 1 - 0.94f * Mathf.SmoothStep(0, 1, Mathf.InverseLerp(4, 52, up)), floor = 1 - 0.5f * Mathf.SmoothStep(0, 1, Mathf.InverseLerp(-62, -84, up));
                    float bar = 1 - 0.22f * Mathf.Exp(-round * round / 40) * Mathf.Cos(up * Mathf.Deg2Rad), tin = 1 - 0.62f * Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0.05f, 0.75f, d.z)), v = roof * floor * bar * tin; // the side to the wall is tin: it spares the bricks, and whoever stands before them is no longer cut out of a glowing wall
                    px[i] = new Color(v, v, v, v);
                }
                c.SetPixels(px, face);
            }
            c.Apply(true);
            return HeroStageBuild.Keep(c, HeroStageBuild.SetArt + "/LampShade.asset");
        }

        // ------------------------------------------------------------------ water
        private static Renderer Water(Transform root)
        {
            const string meshPath = HeroStageBuild.SetArt + "/Water.asset", path = Materials + "/M_Stage_Water.mat";
            const float half = 20;
            var mesh = new Mesh { name = "Water", vertices = new[] { new Vector3(-half, 0, -half), new Vector3(-half, 0, half), new Vector3(half, 0, half), new Vector3(half, 0, -half) }, uv = new[] { new Vector2(-half, -half), new Vector2(-half, half), new Vector2(half, half), new Vector2(half, -half) }, triangles = new[] { 0, 1, 2, 0, 2, 3 } };
            mesh.RecalculateNormals();
            mesh.tangents = Enumerable.Repeat(new Vector4(1, 0, 0, 1), 4).ToArray();
            mesh = HeroStageBuild.Keep(mesh, meshPath);
            var m = new Material(Shader.Find("HDRP/Lit")) { name = "M_Stage_Water" };
            HDMaterial.SetSurfaceType(m, true);
            m.SetFloat("_MaterialID", (float)MaterialId.LitSpecular);
            m.SetColor("_SpecularColor", new Color(0.085f, 0.085f, 0.085f).gamma);
            m.SetFloat("_EnergyConservingSpecularColor", 1);
            m.SetFloat("_BlendMode", 0);
            m.SetFloat("_EnableBlendModePreserveSpecularLighting", 1); // one sees the stones through it, and it mirrors all the same
            m.SetFloat("_AlphaCutoffEnable", 1); // no water, no shine: its edge are the stones that rise out of it
            m.SetFloat("_AlphaCutoff", 0.14f);
            m.SetFloat("_EnableFogOnTransparent", 1);
            m.SetFloat("_TransparentZWrite", 0);
            m.SetTexture("_BaseColorMap", Map("Puddle_BaseColor"));
            m.SetTextureScale("_BaseColorMap", Vector2.one / 40);
            m.SetTextureOffset("_BaseColorMap", Vector2.one * 0.5f);
            m.SetFloat("_Smoothness", 0.93f); // rain and wind never let it lie as still as glass
            m.SetTexture("_NormalMap", Map("Silt_Normal"));
            m.SetFloat("_NormalScale", 0);
            m.SetTexture("_DetailMap", Map("Patches_Mask")); // the rings of the rain take its place at play time
            m.SetFloat("_LinkDetailsWithBase", 0);
            m.SetTextureScale("_DetailMap", Vector2.one / 2.4f);
            m.SetFloat("_DetailAlbedoScale", 0);
            m.SetFloat("_DetailSmoothnessScale", 0);
            m.SetFloat("_DetailNormalScale", 0.16f); // more, and the lamp breaks into a thousand sparks like on crumpled foil
            m = HeroStageBuild.Keep(m, path);
            HDMaterial.ValidateMaterial(m);
            var g = new GameObject("Puddles") { layer = Unmirrored };
            g.transform.SetParent(root, false);
            g.transform.position = new Vector3(0, -0.007f, 0);
            g.AddComponent<MeshFilter>().sharedMesh = mesh;
            MeshRenderer r = g.AddComponent<MeshRenderer>();
            r.sharedMaterial = m;
            r.shadowCastingMode = ShadowCastingMode.Off;
            return r;
        }

        // The puddles see the yard upside down; wet stone and iron see it once, at the start.
        private static void Mirrors(Transform root)
        {
            var g = new GameObject("Mirror of the puddles");
            g.transform.SetParent(root, false);
            g.transform.position = new Vector3(0, -0.007f, 0);
            PlanarReflectionProbe p = g.AddComponent<PlanarReflectionProbe>();
            p.influenceVolume.shape = InfluenceShape.Box;
            p.influenceVolume.boxSize = new Vector3(44, 0.006f, 44); // the water only: a stone that stands out of it is no mirror
            p.settingsRaw.proxySettings.useInfluenceVolumeAsProxyVolume = false;
            p.mode = ProbeSettings.Mode.Realtime;
            p.realtimeMode = ProbeSettings.RealtimeMode.EveryFrame;
            p.settingsRaw.resolutionScalable = new ProbeSettings.PlanarReflectionAtlasResolutionScalableSettingValue { useOverride = false, level = 1 };
            p.settingsRaw.roughReflections = true; // without it every window lay in the puddles as if cut with a knife
            p.multiplier = 0.5f; // the reflections of the yard are raised for the wet stones; in the water the sky must not be brighter than the sky
            p.settingsRaw.cameraSettings.culling.useOcclusionCulling = false;
            p.settingsRaw.cameraSettings.culling.cullingMask = ~(1 << Unmirrored);
            p.settingsRaw.cameraSettings.customRenderingSettings = true;
            // in a puddle a coarser hero is enough
            p.frameSettingsOverrideMask.mask[(uint)FrameSettingsField.LODBiasMode] = p.frameSettingsOverrideMask.mask[(uint)FrameSettingsField.LODBias] = true;
            p.frameSettings.lodBiasMode = LODBiasMode.OverrideQualitySettings;
            p.frameSettings.lodBias = 0.45f;
            foreach (FrameSettingsField f in new[] { FrameSettingsField.Volumetrics, FrameSettingsField.SSAO, FrameSettingsField.ContactShadows, FrameSettingsField.Decals, FrameSettingsField.TransparentPrepass, FrameSettingsField.TransparentPostpass,
                         FrameSettingsField.AtmosphericScattering }) // its mist would be blue even under the lamp, and lie on the water like a film
            {
                p.frameSettingsOverrideMask.mask[(uint)f] = true;
                p.frameSettings.SetEnabled(f, false);
            }

            var c = new GameObject("Mirror of the yard");
            c.transform.SetParent(root, false);
            c.transform.position = new Vector3(-1, 1.7f, 0.5f);
            c.AddComponent<ReflectionProbe>();
            HDAdditionalReflectionData d = c.AddComponent<HDAdditionalReflectionData>();
            d.influenceVolume.shape = InfluenceShape.Box;
            d.influenceVolume.boxSize = new Vector3(13.2f, 7, 9.4f);
            d.influenceVolume.boxBlendDistancePositive = d.influenceVolume.boxBlendDistanceNegative = Vector3.one * 1.2f;
            d.mode = ProbeSettings.Mode.Realtime;
            d.realtimeMode = ProbeSettings.RealtimeMode.OnEnable;
        }

        // ------------------------------------------------------------------ rain
        private static void Rain(Transform root, Renderer water, Light lamp)
        {
            const int count = 16000;
            var rng = new System.Random(5);
            var v = new List<Vector3>(); var c = new List<Vector2>(); var k = new List<Vector2>(); var t = new List<int>();
            for (int i = 0; i < count; i++)
            {
                var at = new Vector3((float)rng.NextDouble(), (float)rng.NextDouble(), (float)rng.NextDouble());
                var kind = new Vector2((float)rng.NextDouble(), (float)rng.NextDouble());
                for (int q = 0; q < 4; q++) { v.Add(at); c.Add(new Vector2(q % 2 == 0 ? -1 : 1, q / 2)); k.Add(kind); }
                t.AddRange(new[] { i * 4, i * 4 + 2, i * 4 + 1, i * 4 + 1, i * 4 + 2, i * 4 + 3 });
            }
            var mesh = new Mesh { name = "Rain", indexFormat = IndexFormat.UInt32 };
            mesh.SetVertices(v); mesh.SetUVs(0, c); mesh.SetUVs(1, k); mesh.SetTriangles(t, 0);
            mesh.bounds = new Bounds(Vector3.zero, Vector3.one * 200);
            mesh = HeroStageBuild.Keep(mesh, HeroStageBuild.SetArt + "/Rain.asset");
            Material fall = HeroStageBuild.Keep(new Material(Shader.Find("DrownedStar/Hero Rain")) { name = "M_Stage_Rain" }, Materials + "/M_Stage_Rain.mat");
            Material rings = HeroStageBuild.Keep(new Material(Shader.Find("Hidden/DrownedStar/Hero Rings")) { name = "M_Stage_Rings" }, Materials + "/M_Stage_Rings.mat");
            var g = new GameObject("Rain") { layer = Unmirrored };
            g.transform.SetParent(root, false);
            g.AddComponent<MeshFilter>().sharedMesh = mesh;
            MeshRenderer r = g.AddComponent<MeshRenderer>();
            r.sharedMaterial = fall;
            r.shadowCastingMode = ShadowCastingMode.Off;
            g.AddComponent<HeroWeather>().Wire(rings, water, r, null, lamp);
        }

        /// <summary>Tells the rain where the hero is, once she is in the scene.</summary>
        public static void Follow(Transform hero) => Object.FindFirstObjectByType<HeroWeather>().Follow(hero);
    }
}
