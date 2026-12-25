using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;

namespace DrownedStar.Editor.HeroStage
{
    /// <summary>
    /// Materials for the slots of the model, named Sheet_Kind. The sheet gives the textures, the kind says what the stuff is.
    /// materials.json in the hero's folder can change numbers without touching this file.
    /// </summary>
    public static class HeroMaterials
    {
        /// <summary>Numbers of one kind or one slot; NaN means "leave it".</summary>
        [Serializable]
        public sealed class Look
        {
            public string slot;
            public float tile = float.NaN, normal = float.NaN, detailNormal = float.NaN, detailColor = float.NaN, detailSmooth = float.NaN;
            public float smoothMin = float.NaN, smoothMax = float.NaN, sheen = float.NaN, fuzz = float.NaN;
            public float[] tint;
        }

        [Serializable] private sealed class Looks { public Look[] looks; }

        private const string Graphs = "Packages/com.unity.render-pipelines.high-definition/Runtime/RenderPipelineResources/ShaderGraph/";
        private const float Hairs = 0.11f; // metres of one tile of loose hairs: they are half a centimetre long on every cloth. The sample's own size made worms of a finger's breadth of them
        private const float Matte = 1.6f; // HDRP's fabric gives rough cloth only about 0.6 of the light that Lit (and Blender) gives back for the same colour
        private static readonly string[] Cloth = { "Wool", "Twill", "Canvas", "Lining", "Linen", "Tweed", "Knit", "Suede" };

        // Size of one tile of the detail map in metres (as in hero/work/tex/detail.json), strength of its relief, smoothness range, sheen (above 0.1 the folds of dark wet wool begin to show).
        private static readonly Look[] Stuff =
        {
            new() { slot = "Wool", tile = 0.11f, detailNormal = 0.9f, detailColor = 0.7f, detailSmooth = 0.15f, smoothMin = 0, smoothMax = 0.5f, sheen = 0.03f, fuzz = 0.08f },
            new() { slot = "Lining", tile = 0.05f, detailNormal = 0.5f, detailColor = 0.5f, detailSmooth = 0.4f, smoothMin = 0, smoothMax = 1, sheen = 0.09f, fuzz = 0 },
            new() { slot = "Linen", tile = 0.085f, detailNormal = 0.8f, detailColor = 0.7f, detailSmooth = 0.4f, smoothMin = 0, smoothMax = 0.9f, sheen = 0.08f, fuzz = 0.03f },
            new() { slot = "Tweed", tile = 0.048f, detailNormal = 1.0f, detailColor = 0.7f, detailSmooth = 0.4f, smoothMin = 0, smoothMax = 0.75f, sheen = 0.08f, fuzz = 0.10f },
            new() { slot = "Knit", tile = 0.06f, detailNormal = 1.1f, detailColor = 0.8f, detailSmooth = 0.4f, smoothMin = 0, smoothMax = 0.8f, sheen = 0.12f, fuzz = 0.12f },
            new() { slot = "Suede", tile = 0.16f, detailNormal = 0.5f, detailColor = 0.5f, detailSmooth = 0.3f, smoothMin = 0, smoothMax = 0.8f, sheen = 0.06f, fuzz = 0.05f },
            new() { slot = "Leather", tile = 0.28f, detailNormal = 0.5f, detailColor = 0.4f, detailSmooth = 0.4f, smoothMin = 0, smoothMax = 0.68f },
            new() { slot = "Strap", tile = 0.28f, detailNormal = 0.4f, detailColor = 0.4f, detailSmooth = 0.3f, smoothMin = 0, smoothMax = 0.5f }, // flat and dry: smoother, and the light behind her burns white patches where it goes over the shoulder
            new() { slot = "Calf", tile = 0.22f, detailNormal = 0.9f, detailColor = 0.5f, detailSmooth = 0.5f },
            new() { slot = "Twill", tile = 0.13f, detailNormal = 0.5f, detailColor = 0.7f, detailSmooth = 0.4f, smoothMin = 0, smoothMax = 0.8f, sheen = 0.07f, fuzz = 0.04f },
            new() { slot = "Canvas", tile = 0.16f, detailNormal = 1.1f, detailColor = 1.0f, detailSmooth = 0.4f, smoothMin = 0, smoothMax = 0.85f, sheen = 0.06f, fuzz = 0.03f },
            new() { slot = "Eye", tint = new[] { 0.94f, 0.87f, 0.81f } }, // tired: neither white nor blue
            new() { slot = "Skin", tile = 0.032f, detailNormal = 0.75f, detailColor = 0.6f, detailSmooth = 0.5f },
            new() { slot = "Vellum", tile = 0.05f, detailNormal = 0.95f, detailColor = 1.1f, detailSmooth = 0.6f },
        };

        private static Dictionary<string, Look> _own;

        /// <summary>Remakes every material that exists, so that new textures and numbers arrive in them.</summary>
        public static void Build()
        {
            _own = null;
            if (!AssetDatabase.IsValidFolder(HeroStageBuild.Materials)) return;
            For(AssetDatabase.FindAssets("t:Material", new[] { HeroStageBuild.Materials }).Select(g => Path.GetFileNameWithoutExtension(AssetDatabase.GUIDToAssetPath(g))[2..]).ToArray());
        }

        /// <summary>One material asset for each slot.</summary>
        public static Dictionary<string, Material> For(IEnumerable<string> slots)
        {
            HeroStageBuild.Folder(HeroStageBuild.Materials);
            HeroStageBuild.Folder(HeroStageBuild.Settings);
            var made = new Dictionary<string, Material>();
            foreach (string slot in slots.Distinct())
            {
                string path = HeroStageBuild.Materials + "/M_" + slot + ".mat";
                Material m = Make(slot);
                m.name = "M_" + slot;
                made[slot] = HeroStageBuild.Keep(m, path);
                HDMaterial.ValidateMaterial(made[slot]);
                Late(slot, made[slot]);
                EditorUtility.SetDirty(made[slot]);
            }
            return made;
        }

        private static Material Make(string slot)
        {
            int cut = slot.LastIndexOf('_');
            string sheet = cut > 0 ? slot[..cut] : slot, kind = cut > 0 ? slot[(cut + 1)..] : "Leather";
            bool inner = kind == "Inner"; // the inner copy of a coat's cloth: the same cloth, drawn from the inside only
            if (inner) { kind = sheet == "Tweed" ? "Tweed" : "Wool"; slot = sheet + "_" + kind; }
            Look l = Of(slot, kind);
            if (Cloth.Contains(kind))
            {
                Material cloth = Fabric(sheet, kind, l);
                if (!inner && (kind == "Wool" || kind == "Tweed")) DoubleSided(cloth); // cut open and swinging: whoever looks into such cloth sees its other side, not the street behind it
                return cloth;
            }
            return kind switch
            {
                "Hair" => Hair(sheet),
                "Hue" => Hue(sheet, "DrownedStar/Hero Hue"),
                "Glow" => Hue(sheet, "DrownedStar/Hero Glow"),
                "Cornea" => Clear(0.985f, 0.02f, 0.026f), // more, and a lit wall lies on the iris like a veil; the glint is a light of its own (HeroSpark)
                "Tear" => Clear(0.78f, 0.04f, 0.045f),
                "Eye" => Eye(sheet),
                "Shadow" => Shade(sheet),
                "Skin" => Flesh(sheet, l, 0.75f, 6, false),
                "Vellum" => Shining(Flesh(sheet, l, 1, 2.2f, true), sheet),
                _ => Lit(sheet, kind, l)
            };
        }

        // What only works on a material that is already a file, or after HDRP has set its keywords.
        private static void Late(string slot, Material m)
        {
            if (slot.EndsWith("_Cornea")) m.renderQueue += 1;
            if (slot.EndsWith("_Skin")) HDMaterial.SetDiffusionProfile(m, Profile("HeroSkin", new Color(0.62f, 0.20f, 0.11f), 1.0f, new Color(0.85f, 0.35f, 0.22f)));
            if (m.HasProperty("_Diffusion_Profile")) HDMaterial.SetDiffusionProfileShaderGraph(m, Profile("HeroCloth", new Color(0.30f, 0.27f, 0.24f), 0.6f, new Color(0.9f, 0.8f, 0.7f)), "_Diffusion_Profile");
            if (slot.EndsWith("_Vellum")) HDMaterial.SetDiffusionProfile(m, Profile("HeroVellum", new Color(0.72f, 0.42f, 0.20f), 1.6f, new Color(1, 0.62f, 0.32f)));
        }

        // The floor of the holes in the arm, and the light that is laid over the finished picture there. The painted sheet says where it shines.
        private static Material Hue(string sheet, string shader)
        {
            var m = new Material(Shader.Find(shader));
            m.SetTexture("_Mask", Map(sheet, "Emissive"));
            return m;
        }

        // And what of that light reaches the walls of the holes and the undersides of the tendons: a weak violet, painted in its own colour. Weight 0: as bright by day as by night, like the floor.
        private static Material Shining(Material m, string sheet)
        {
            Texture e = Map(sheet, "Emissive");
            if (e == null) return m;
            m.SetTexture("_EmissiveColorMap", e);
            m.SetFloat("_UseEmissiveIntensity", 0);
            m.SetColor("_EmissiveColor", Color.white * 0.12f); // the map is coloured; more than a breath of it turns blue in the film look
            m.SetFloat("_EmissiveExposureWeight", 0);
            m.SetFloat("_AlbedoAffectEmissive", 0);
            m.EnableKeyword("_EMISSIVE_COLOR_MAP");
            return m;
        }

        private static Material Lit(string sheet, string kind, Look l)
        {
            Material m = Base(sheet, l);
            if (kind is "Leather" or "Calf" or "Strap") Detail(m, kind == "Strap" ? "Leather" : kind, l);
            if (kind is "Paper") DoubleSided(m); // a page is one sheet; everything thicker has an inner side of its own
            if (kind is "Horn") m.SetFloat("_CoatMask", 0.25f);
            return m;
        }

        private static Material Base(string sheet, Look l)
        {
            var m = new Material(Shader.Find("HDRP/Lit"));
            Texture c = Map(sheet, "BaseColor"), n = Map(sheet, "Normal"), k = Map(sheet, "MaskMap");
            m.SetTexture("_BaseColorMap", c);
            m.SetTexture("_NormalMap", n);
            m.SetTexture("_MaskMap", k);
            m.SetFloat("_Metallic", k != null ? 1 : 0);
            m.SetFloat("_Smoothness", 0.4f);
            m.SetFloat("_SmoothnessRemapMin", Or(l.smoothMin, 0));
            m.SetFloat("_SmoothnessRemapMax", Or(l.smoothMax, 1));
            m.SetFloat("_NormalScale", Or(l.normal, 1));
            m.SetColor("_BaseColor", Tint(l));
            m.SetFloat("_EnableGeometricSpecularAA", 1);
            m.SetFloat("_SpecularAAScreenSpaceVariance", 0.12f);
            m.SetFloat("_SpecularAAThreshold", 0.2f);
            return m;
        }

        private static void Detail(Material m, string kind, Look l)
        {
            Texture d = Load("T_Detail_" + kind);
            if (d == null) return;
            m.SetTexture("_DetailMap", d);
            m.SetTextureScale("_DetailMap", Vector2.one / Or(l.tile, 0.08f));
            m.SetFloat("_UVDetail", 1);
            m.SetColor("_UVDetailsMappingMask", new Color(0, 1, 0, 0));
            m.SetFloat("_LinkDetailsWithBase", 0);
            m.SetFloat("_DetailNormalScale", Or(l.detailNormal, 0.7f));
            m.SetFloat("_DetailAlbedoScale", Or(l.detailColor, 0.5f));
            m.SetFloat("_DetailSmoothnessScale", Or(l.detailSmooth, 0.5f));
        }

        // Wool, linen, tweed, knit, suede: HDRP's own fabric graph, with the soft sheen of fibres at the edge.
        private static Material Fabric(string sheet, string kind, Look l)
        {
            Shader s = AssetDatabase.LoadAssetAtPath<Shader>(Graphs + "Fabric CottonWool.ShaderGraph");
            if (s == null) { Material lit = Base(sheet, l); Detail(lit, kind, l); return lit; }
            var m = new Material(s);
            m.SetTexture("_BaseColorMap", Map(sheet, "BaseColor"));
            m.SetTexture("_NormalMap", Map(sheet, "Normal"));
            m.SetTexture("_MaskMap", Map(sheet, "MaskMap"));
            m.SetColor("_BaseColor", (Tint(l).linear * Matte).gamma);
            m.SetFloat("_NormalMapStrength", Or(l.normal, 1));
            m.SetFloat("_SmoothnessMin", Or(l.smoothMin, 0));
            m.SetFloat("_SmoothnessMax", Or(l.smoothMax, 0.8f));
            float sheen = Or(l.sheen, 0.04f);
            m.SetColor("_SpecularColor", (kind == "Wool" ? new Color(sheen, sheen * 0.98f, sheen * 0.95f) : new Color(sheen, sheen, sheen * 1.05f)).gamma); // black dye over olive: moonlight must not make a navy coat of it
            Texture d = Load("T_Detail_" + kind);
            m.SetFloat("_useThreadMap", d != null ? 1 : 0);
            if (d != null) m.SetTexture("_ThreadMap", d);
            float tile = 1 / Or(l.tile, 0.08f);
            m.SetVector("_uvThreadST", new Vector4(tile, tile, 0, 0));
            m.SetFloat("_ThreadNormalStrength", Or(l.detailNormal, 0.8f));
            m.SetFloat("_ThreadSmoothnessScale", Or(l.detailSmooth, 0.3f));
            m.SetFloat("_ThreadAOStrength01", 0.35f);
            m.SetFloat("_FuzzStrength", Or(l.fuzz, 0.1f));
            m.SetFloat("_FuzzMapUVScale", Or(l.tile, 0.08f) / Hairs);
            Enum(m, "_BASE_UV_CHANNEL", "UV0");
            Enum(m, "_THREADS_UV_CHANNEL", "UV1");
            // drawn from the front only: the cloth has an inner side of its own, and in a tight fold the two would show through each other
            return m;
        }

        private static void Enum(Material m, string name, string value)
        {
            foreach (string v in new[] { "UV0", "UV1", "UV2", "UV3" }) m.DisableKeyword(name + "_" + v);
            m.EnableKeyword(name + "_" + value);
            if (m.HasProperty(name)) m.SetFloat(name, value[2] - '0');
        }

        // Skin and the vellum forearm: light goes in and comes out beside it; the thin forearm also lets light through.
        private static Material Flesh(string sheet, Look l, float mask, float thickness, bool thin)
        {
            Material m = Base(sheet, l);
            m.SetFloat("_MaterialID", (float)MaterialId.LitSSS);
            m.SetFloat("_SubsurfaceMask", mask);
            m.SetFloat("_TransmissionEnable", 1);
            Detail(m, thin ? "Vellum" : "Skin", l); // pores, where the mask lets them
            Texture through = Map(sheet, "Extra");
            m.SetFloat("_SupportDecals", 0); // rain on skin would be oil
            if (!thin) m.SetFloat("_SmoothnessRemapMax", 0.72f); // seen from the side against the lamp a fat forehead burned out to a white plate
            m.SetTexture("_TransmissionMaskMap", through);
            m.SetFloat("_TransmissionMask", through != null ? 1 : thin ? 0.8f : 0.35f);
            m.SetFloat("_Thickness", 1);
            m.SetVector("_ThicknessRemap", new Vector4(0, thickness, 0, 0));
            return m;
        }

        private static Material Eye(string sheet)
        {
            var m = new Material(Shader.Find("HDRP/Lit"));
            m.SetTexture("_BaseColorMap", Own(sheet, "Eye", "BaseColor") ?? Map(sheet, "BaseColor"));
            m.SetTexture("_NormalMap", Own(sheet, "Eye", "Normal"));
            m.SetTexture("_MaskMap", Own(sheet, "Eye", "MaskMap"));
            m.SetFloat("_Smoothness", 0.55f); // no scatter: that of skin takes the red out of a grey-green iris and leaves turquoise
            m.SetColor("_BaseColor", Tint(Of(sheet + "_Eye", "Eye")));
            return m;
        }

        // Soft dark strip that a lid lays on the eye.
        private static Material Shade(string sheet)
        {
            var m = new Material(Shader.Find("HDRP/Lit"));
            HDMaterial.SetSurfaceType(m, true);
            m.SetTexture("_BaseColorMap", Own(sheet, "Eye", "Shadow"));
            m.SetFloat("_Smoothness", 0);
            m.SetFloat("_BlendMode", 0);
            m.SetFloat("_EnableBlendModePreserveSpecularLighting", 0);
            m.SetFloat("_TransparentZWrite", 0);
            return m;
        }

        // Clear water: only its reflections are seen. They are twice as strong as those of water, because the light from the sky is three times as strong on everything matt (see the volume); without that her eyes have no spark.
        private static Material Clear(float smooth, float alpha, float shine)
        {
            var m = new Material(Shader.Find("HDRP/Lit"));
            HDMaterial.SetSurfaceType(m, true);
            m.SetColor("_BaseColor", new Color(0.02f, 0.02f, 0.02f, alpha));
            m.SetFloat("_MaterialID", (float)MaterialId.LitSpecular);
            m.SetColor("_SpecularColor", new Color(shine, shine, shine).gamma);
            m.SetFloat("_Smoothness", smooth);
            m.SetFloat("_BlendMode", 0);
            m.SetFloat("_EnableBlendModePreserveSpecularLighting", 1);
            m.SetFloat("_EnableFogOnTransparent", 1);
            m.SetFloat("_TransparentZWrite", 0);
            return m;
        }

        private static Material Hair(string sheet)
        {
            Texture cards = Own(sheet, "Hair", "BaseColor") ?? Map(sheet, "BaseColor");
            Shader s = AssetDatabase.LoadAssetAtPath<Shader>(Graphs + "Hair.shadergraph");
            if (s == null)
            {
                var lit = new Material(Shader.Find("HDRP/Lit"));
                lit.SetTexture("_BaseColorMap", cards);
                HDMaterial.SetAlphaClipping(lit, true);
                HDMaterial.SetAlphaCutoff(lit, 0.4f);
                DoubleSided(lit);
                return lit;
            }
            var m = new Material(s);
            m.SetTexture("_BaseColorMap", cards);
            m.SetColor("_BaseColor", new Color(0.74f, 0.695f, 0.645f));
            m.SetTexture("_NormalMap", Own(sheet, "Hair", "Normal"));
            m.SetFloat("_NormalScale", 0.55f); // without it the shine lies on the locks as on clay; at full strength every strand is a ridge and the locks are ribbons of plastic
            m.SetTexture("_MaskMap", Own(sheet, "Hair", "AO")); // the graph reads nothing but openness from it
            m.SetFloat("_Alpha", 1);
            m.SetFloat("_AlphaClipThreshold", 0.06f);
            m.SetFloat("_AlphaClipThresholdDepthPrepass", 0.75f);
            m.SetFloat("_AlphaClipThresholdDepthPostpass", 0.45f);
            m.SetFloat("_AlphaThresholdShadow", 0.7f);
            m.SetFloat("_SmoothnessMin", 0.42f);
            m.SetFloat("_SmoothnessMax", 0.68f);
            Texture data = Own(sheet, "Hair", "Data");
            if (data != null) // red runs from the root to the tip: unwashed at the root, dry at the end
            {
                m.SetTexture("_SmoothnessMask", data);
                m.SetVector("_uvSmoothnessST", new Vector4(1, 1, 0, 0));
                m.SetFloat("_SmoothnessMin", 0.58f);
                m.SetFloat("_SmoothnessMax", 0.45f);
            }
            // a soft band of shine; without any, gray hair is clay
            m.SetColor("_SpecularColor", new Color(0.135f, 0.13f, 0.12f)); // a breath warmer than grey: the light of the sky made blue-black hair of it
            m.SetFloat("_Specular", 0.55f);
            m.SetFloat("_SpecularShift", 0.10f);
            m.SetFloat("_SecondarySpecular", 0.30f);
            m.SetFloat("_SecondarySpecularShift", -0.12f);
            m.SetColor("_TransmissionColor", new Color(0.0065f, 0.0053f, 0.0043f)); // tiny, and still seen: with the lamp behind her a tenth of this grey made black hair blond
            m.SetFloat("_TransmissionRim", 0.04f);
            DoubleSided(m);
            return m;
        }

        private static void DoubleSided(Material m)
        {
            m.SetFloat("_DoubleSidedEnable", 1);
            if (m.HasProperty("_DoubleSidedNormalMode")) m.SetFloat("_DoubleSidedNormalMode", 0);
        }

        /// <summary>A diffusion profile of the stage; the scene lists it in its own volume.</summary>
        public static DiffusionProfileSettings Profile(string name, Color distance, float scale, Color through)
        {
            string path = HeroStageBuild.Settings + "/" + name + ".asset";
            DiffusionProfileSettings p = AssetDatabase.LoadAssetAtPath<DiffusionProfileSettings>(path);
            if (p == null)
            {
                p = ScriptableObject.CreateInstance<DiffusionProfileSettings>();
                AssetDatabase.CreateAsset(p, path);
                AssetDatabase.SaveAssets();
                Resources.UnloadAsset(p); // its number is made from the file's GUID when it is loaded again
                p = AssetDatabase.LoadAssetAtPath<DiffusionProfileSettings>(path);
            }
            p.scatteringDistance = distance * scale;
            p.transmissionTint = through;
            p.worldScale = 1;
            p.indexOfRefraction = 1.4f;
            p.lobeMix = 0.35f;
            p.primarySmoothnessMultiplier = 1.25f;
            p.secondarySmoothnessMultiplier = 0.75f;
            var so = new SerializedObject(p);
            // skin keeps the pores sharp: colour is put on after the light has been spread
            so.FindProperty("profile.texturingMode").intValue = 1;
            so.FindProperty("profile.transmissionMode").intValue = 1;
            so.ApplyModifiedPropertiesWithoutUndo();
            if (so.FindProperty("profile.hash").longValue == 0) Debug.LogWarning("[HeroStage] the profile " + name + " has no hash yet");
            EditorUtility.SetDirty(p);
            return p;
        }

        private static Look Of(string slot, string kind)
        {
            if (_own == null)
            {
                string f = HeroStageBuild.Hero + "/materials.json";
                _own = File.Exists(f) ? (JsonUtility.FromJson<Looks>(File.ReadAllText(f)).looks ?? Array.Empty<Look>()).ToDictionary(l => l.slot) : new Dictionary<string, Look>();
            }
            var o = new Look { slot = slot };
            foreach (Look l in new[] { Stuff.FirstOrDefault(s => s.slot == kind), _own.GetValueOrDefault(kind), _own.GetValueOrDefault(slot) })
            {
                if (l == null) continue;
                o.tile = Or(l.tile, o.tile); o.normal = Or(l.normal, o.normal); o.detailNormal = Or(l.detailNormal, o.detailNormal); o.detailColor = Or(l.detailColor, o.detailColor); o.detailSmooth = Or(l.detailSmooth, o.detailSmooth);
                o.smoothMin = Or(l.smoothMin, o.smoothMin); o.smoothMax = Or(l.smoothMax, o.smoothMax); o.sheen = Or(l.sheen, o.sheen); o.fuzz = Or(l.fuzz, o.fuzz);
                if (l.tint is { Length: 3 }) o.tint = l.tint;
            }
            return o;
        }

        private static float Or(float a, float b) => float.IsNaN(a) ? b : a;
        private static Color Tint(Look l) => l.tint is { Length: 3 } ? new Color(l.tint[0], l.tint[1], l.tint[2]) : Color.white;
        private static Texture Map(string sheet, string map) => Load("T_" + sheet + "_" + map) ?? Load("T_Hero_" + sheet + "_" + map);
        // Hair and eyes bring maps of their own (slot Hair_Hair: T_Hair_BaseColor); a slot on the skin sheet looks for them under the name of the part.
        private static Texture Own(string sheet, string part, string map) => (sheet == "Skin" ? null : Map(sheet, map)) ?? Map(part, map);
        private static Texture Load(string name) => AssetDatabase.LoadAssetAtPath<Texture2D>(HeroStageBuild.Textures + "/" + name + ".png");
    }
}
