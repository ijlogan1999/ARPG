using System;
using System.Collections.Generic;
using System.IO;
using Newtonsoft.Json.Linq;
using UnityEngine;

namespace DrownedStar.Editor.Art
{
    /// <summary>One material described by an art manifest, normalised across the three manifest formats.</summary>
    public sealed class MaterialSpec
    {
        public string Name, Set;
        public Color BaseColor = Color.white;
        public string BaseMap, NormalMap, MaskMap, EmissiveMap;
        /// <summary>Values for untextured materials, or overrides of the mask map; null = use the mask map.</summary>
        public float? Smoothness, Metallic;
        public Color? Emission;
        public float EmissionEv100;
        public float Alpha = 1;
        /// <summary>Alpha below which a card (twigs, net) has a hole; 0 = solid.</summary>
        public float Cutout;
        public bool Transparent, DoubleSided, Unlit;
    }

    /// <summary>How a model file must be imported.</summary>
    public enum ModelKind { Static, HumanoidSource, Humanoid, Generic, HumanoidAnimation, GenericAnimation }

    /// <summary>One FBX described by an art manifest.</summary>
    public sealed class ModelSpec
    {
        public string Id, File, Group, Class;
        public ModelKind Kind;
        public bool IsBoss;
        public List<string> Materials = new List<string>();
        public JObject Raw;
    }

    /// <summary>Reads the manifests written by tools/blender/** (the source of truth for imports).</summary>
    public sealed class ArtManifests
    {
        public const string CharacterManifest = "Assets/Art/Characters/character_manifest.json";
        public const string CreatureManifest = "Assets/Art/Creatures/creature_manifest.json";
        public const string EnvironmentManifest = "Assets/Art/Environment/kit_manifest.json";
        public const string HumanoidBase = "Assets/Art/Characters/Shared/humanoid_base.fbx";

        /// <summary>Class of small extra models that ship with a creature or are held; they have no LODs or collider.</summary>
        public const string CompanionClass = "companion", WeaponClass = "weapon";

        public readonly Dictionary<string, MaterialSpec> Materials = new Dictionary<string, MaterialSpec>();
        public readonly Dictionary<string, ModelSpec> ModelsByFile = new Dictionary<string, ModelSpec>();

        private static ArtManifests _cached;
        private static DateTime _stamp;

        /// <summary>Loads (or returns the cached copy of) the three manifests.</summary>
        public static ArtManifests Load()
        {
            DateTime stamp = DateTime.MinValue;
            foreach (string f in new[] { CharacterManifest, CreatureManifest, EnvironmentManifest })
            {
                DateTime t = File.GetLastWriteTimeUtc(f);
                if (t > stamp) stamp = t;
            }
            if (_cached != null && stamp == _stamp) return _cached;
            var m = new ArtManifests();
            m.ReadCharacters(JObject.Parse(File.ReadAllText(CharacterManifest)));
            m.ReadCreatures(JObject.Parse(File.ReadAllText(CreatureManifest)));
            m.ReadEnvironment(JObject.Parse(File.ReadAllText(EnvironmentManifest)));
            _cached = m;
            _stamp = stamp;
            return m;
        }

        private void ReadCharacters(JObject root)
        {
            foreach (string list in new[] { "bases", "characters" })
                foreach (JObject c in (JArray)root[list])
                {
                    string file = (string)c["file"];
                    ModelSpec spec = AddModel((string)c["id"], file, "Characters", (string)c["kind"],
                        file == HumanoidBase ? ModelKind.HumanoidSource : ModelKind.Humanoid, c);
                    foreach (JObject mat in (JArray)c["materials"])
                    {
                        AddCharacterMaterial(mat);
                        spec.Materials.Add((string)mat["name"]);
                    }
                }
            foreach (JObject mat in (JArray)root["weapon_materials"]) AddCharacterMaterial(mat);
            foreach (JObject w in (JArray)root["weapons"])
            {
                ModelSpec spec = AddModel((string)w["id"], (string)w["file"], "Weapons", WeaponClass, ModelKind.Static, w);
                foreach (JToken n in (JArray)w["materials"]) spec.Materials.Add((string)n);
            }
            foreach (JObject a in (JArray)root["animations"])
                AddModel((string)a["id"], (string)a["file"], "Animations", "animation", ModelKind.HumanoidAnimation, a);
        }

        private void AddCharacterMaterial(JObject m)
        {
            var tint = (JArray)m["tint_linear"];
            var s = new MaterialSpec
            {
                Name = (string)m["name"], Set = "Characters",
                BaseColor = new Color((float)tint[0], (float)tint[1], (float)tint[2]).gamma,
                BaseMap = (string)m["base_color"], NormalMap = (string)m["normal"], MaskMap = (string)m["mask_map"], EmissiveMap = (string)m["emissive_map"],
                Smoothness = (float?)m["smoothness_override"], Metallic = (float?)m["metallic_override"],
            };
            string emission = (string)m["emission_hex"];
            if (emission != null) { s.Emission = Hex(emission); s.EmissionEv100 = (float?)m["emission_ev100"] ?? 7; }
            Materials[s.Name] = s;
        }

        private void ReadCreatures(JObject root)
        {
            foreach (JObject c in (JArray)root["creatures"])
                foreach (JObject v in (JArray)c["variants"])
                {
                    string file = (string)v["file"];
                    bool humanoid = ((string)v["rig"]).StartsWith("humanoid", StringComparison.Ordinal);
                    ModelSpec spec = AddModel(Path.GetFileNameWithoutExtension(file), file, "Creatures", (string)v["variant"],
                        humanoid ? ModelKind.Humanoid : ModelKind.Generic, v);
                    spec.IsBoss = spec.Id.StartsWith("enemy_boss", StringComparison.Ordinal);
                    foreach (JToken n in (JArray)v["materials"]) spec.Materials.Add((string)n);
                    if (v["clips"] is JArray clips)
                        foreach (JObject clip in clips) AddModel((string)clip["id"], (string)clip["file"], "Animations", spec.Id, ModelKind.GenericAnimation, clip);
                    if (!(v["props"] is JArray props)) continue;
                    foreach (JObject prop in props)
                    {
                        string propFile = (string)prop["file"];
                        bool rigged = ((string)prop["rig"]).StartsWith("custom", StringComparison.Ordinal);
                        ModelSpec ps = AddModel(Path.GetFileNameWithoutExtension(propFile), propFile, "Creatures", CompanionClass,
                            rigged ? ModelKind.Generic : ModelKind.Static, prop);
                        foreach (JToken n in (JArray)prop["materials"]) ps.Materials.Add((string)n);
                    }
                }
            foreach (JProperty p in ((JObject)root["materials"]).Properties())
            {
                var m = (JObject)p.Value;
                string notes = (string)m["hdrp"] ?? "";
                var s = new MaterialSpec
                {
                    Name = (string)m["name"], Set = "Creatures", BaseColor = Hex((string)m["tint"]),
                    BaseMap = (string)m["textures"]?["BaseColor"], NormalMap = (string)m["textures"]?["Normal"],
                    MaskMap = (string)m["textures"]?["MaskMap"], EmissiveMap = (string)m["textures"]?["Emissive"],
                    Smoothness = (float?)m["smoothness"], Alpha = (float?)m["alpha"] ?? 1,
                    Transparent = (string)m["surface"] == "transparent",
                    DoubleSided = notes.Contains("double-sided"), Unlit = notes.StartsWith("Unlit", StringComparison.Ordinal),
                };
                if (m["emissive"] is JObject e)
                {
                    s.Emission = Hex((string)e["color"]);
                    // ART 1.2: "low" emitters sit just under the 7-9 EV band used by the Hue.
                    s.EmissionEv100 = (string)e["note"] == "low" ? 6 : 8;
                }
                Materials[s.Name] = s;
            }
        }

        private void ReadEnvironment(JObject root)
        {
            foreach (JProperty p in ((JObject)root["materials"]).Properties())
            {
                var m = (JObject)p.Value;
                string baseMap = (string)m["textures"]?["BaseColor"];
                Color albedo = Hex((string)m["albedo_srgb"]);
                float? alpha = (float?)m["transparent_alpha"];
                var s = new MaterialSpec
                {
                    Name = p.Name, Set = "Environment", BaseColor = baseMap != null ? Color.white : albedo, BaseMap = baseMap,
                    NormalMap = (string)m["textures"]?["Normal"], MaskMap = (string)m["textures"]?["MaskMap"],
                    Transparent = alpha.HasValue, Alpha = alpha ?? 1,
                    Cutout = (float?)m["cutout"] ?? 0, DoubleSided = m["cutout"] != null,
                };
                if (s.MaskMap == null) { s.Smoothness = 1 - (float)m["roughness"]; s.Metallic = (float)m["metallic"]; }
                if ((bool?)m["emissive"] == true) { s.Emission = albedo; s.EmissionEv100 = p.Name == "M_hue_emissive" ? 8 : 7; }
                Materials[s.Name] = s;
            }
            foreach (JObject piece in (JArray)root["pieces"])
            {
                ModelSpec spec = AddModel((string)piece["id"], (string)piece["file"], "Environment/" + (string)piece["family"],
                    (string)piece["class"], ModelKind.Static, piece);
                foreach (JToken n in (JArray)piece["materials"]) spec.Materials.Add((string)n);
            }
        }

        private ModelSpec AddModel(string id, string file, string group, string cls, ModelKind kind, JObject raw)
        {
            var s = new ModelSpec { Id = id, File = file, Group = group, Class = cls, Kind = kind, Raw = raw };
            ModelsByFile[file] = s;
            return s;
        }

        private static Color Hex(string hex)
        {
            if (!ColorUtility.TryParseHtmlString(hex, out Color c)) throw new FormatException("bad colour '" + hex + "' in art manifest");
            return c;
        }
    }
}
