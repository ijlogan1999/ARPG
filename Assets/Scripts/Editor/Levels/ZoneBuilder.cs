using System.Collections.Generic;
using System.IO;
using System.Linq;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.World;
using DrownedStar.Editor.Art;
using DrownedStar.Game;
using DrownedStar.Game.UI;
using DrownedStar.Game.Vfx;
using DrownedStar.Game.World;
using Unity.AI.Navigation;
using Unity.Cinemachine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;
using UnityEngine.SceneManagement;

namespace DrownedStar.Editor.Levels
{
    /// <summary>
    /// Builds one scene per zone from its map in zones.json: land, props, set pieces, light and NavMesh. Monsters, people,
    /// chests and exits are not in the scene: <see cref="ZoneRuntime"/> places them from the same data.
    /// </summary>
    public static class ZoneBuilder
    {
        private const string Folder = "Assets/Settings/Zones";
        private const int WaterLayer = 4; // Unity's "Water": stops feet, not sight or bullets
        private const float WallHeight = 5;

        /// <summary>Batch entry point: every zone that has a look.</summary>
        [MenuItem("Drowned Star/Levels/Build Zones")]
        public static void BuildAll()
        {
            GameDatabase db = GameDatabase.LoadFromDirectory(Application.dataPath + "/Data");
            string only = System.Environment.GetEnvironmentVariable("ZONES"); // a comma list builds just those
            foreach (ZoneDef z in db.Zones)
                if (ZoneLook.For(z.Id) != null && (string.IsNullOrEmpty(only) || only.Split(',').Contains(z.Id))) Build(db, z);
            var scenes = new List<EditorBuildSettingsScene>(EditorBuildSettings.scenes);
            foreach (ZoneDef z in db.Zones)
                if (File.Exists(ZoneRuntime.ScenePath(z.Id)) && scenes.All(s => s.path != ZoneRuntime.ScenePath(z.Id)))
                    scenes.Add(new EditorBuildSettingsScene(ZoneRuntime.ScenePath(z.Id), true));
            EditorBuildSettings.scenes = scenes.ToArray();
            AssetDatabase.SaveAssets();
        }

        private static void Build(GameDatabase db, ZoneDef zone)
        {
            ZoneLook look = ZoneLook.For(zone.Id);
            string folder = Folder + "/" + zone.Id;
            AssetDatabase.DeleteAsset(folder);
            Directory.CreateDirectory(folder);
            Directory.CreateDirectory(Path.GetDirectoryName(ZoneRuntime.ScenePath(zone.Id)));
            AssetDatabase.Refresh();
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var views = AssetDatabase.LoadAssetAtPath<ViewCatalog>(GreyboxBuilder.CatalogPath);

            var level = new GameObject("Level").transform;
            for (int i = 0; i < zone.Submaps.Count; i++)
            {
                int submap = i;
                var map = new ZoneMap(db, zone, i);
                var terrain = new ZoneTerrain(map, i > 0 && look.Below != null ? look.Below : look.Ground, folder, (c, r) => ZoneWalls.IsWall(look, map, submap, c, r));
                terrain.Build(level);
                Blockers(level, map);
                ZoneWalls.Build(look, map, i, new SetDresser(level), level);
                Props(level, map, look, terrain, (c, r) => ZoneWalls.IsWall(look, map, submap, c, r));
                Markers(level, map);
                Puddles(level, map, i > 0 ? look.PuddlesBelow : look.Puddles);
            }
            if (look.Rain > 0) new GameObject("Rain").AddComponent<Rain>().Configure(EffectSetBuilder.Create().Add, look.Rain);
            look.SetPieces?.Invoke(new SetDresser(level));

            NavMeshSurface surface = level.gameObject.AddComponent<NavMeshSurface>();
            surface.collectObjects = CollectObjects.Children;
            surface.useGeometry = NavMeshCollectGeometry.PhysicsColliders;
            surface.BuildNavMesh();
            AssetDatabase.CreateAsset(surface.navMeshData, folder + "/NavMesh.asset");

            Light(look, folder);
            ZoneEntrance first = zone.Entrances[0];
            var start = new GameObject("PlayerStart").transform;
            Position3 at = ZoneMap.Place(zone, first.Submap, first.PosM);
            start.position = new Vector3((float)at.X, 0, (float)at.Z);
            (Camera camera, CinemachineCamera follow) = GreyboxBuilder.Cameras(start.position, db.Constants.Camera);
            GameUi screens = GreyboxBuilder.Screens();

            var game = new GameObject("Game").AddComponent<GameBootstrap>();
            var so = new SerializedObject(game);
            so.FindProperty("views").objectReferenceValue = views;
            so.FindProperty("ui").objectReferenceValue = screens;
            so.FindProperty("zoneId").stringValue = zone.Id;
            so.FindProperty("startLevel").intValue = Mathf.Max(1, zone.LevelRange.MinInt); // the town has no monsters and no level
            so.FindProperty("mainCamera").objectReferenceValue = camera;
            so.FindProperty("followCamera").objectReferenceValue = follow;
            so.FindProperty("playerStart").objectReferenceValue = start;
            so.ApplyModifiedPropertiesWithoutUndo();
            EditorSceneManager.SaveScene(scene, ZoneRuntime.ScenePath(zone.Id));
            Debug.Log("[Zones] built " + zone.Id + " renderers=" + Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None).Length
                + " colliders=" + Object.FindObjectsByType<Collider>(FindObjectsSortMode.None).Length);
        }

        // ------------------------------------------------------------------ what stops feet

        // One box per run of impassable cells in a row. The volume keeps the NavMesh off the land under it.
        private static void Blockers(Transform level, ZoneMap map)
        {
            var root = new GameObject("Blockers " + map.Id).transform;
            root.SetParent(level);
            for (int r = -1; r <= map.Height; r++)
                for (int c = -1; c <= map.Width; c++)
                {
                    char symbol = map[c, r];
                    if (ZoneMap.IsWalkable(symbol)) continue;
                    bool deep = symbol == '~';
                    int end = c;
                    while (end + 1 <= map.Width && !ZoneMap.IsWalkable(map[end + 1, r]) && map[end + 1, r] == '~' == deep) end++;
                    Position3 a = map.Center(c, r), b = map.Center(end, r);
                    var go = new GameObject(deep ? "Deep water" : "Blocked") { layer = deep ? WaterLayer : 0 };
                    go.transform.SetParent(root);
                    go.transform.position = new Vector3((float)(a.X + b.X) / 2, WallHeight / 2 - 0.5f, (float)a.Z);
                    var size = new Vector3((end - c + 1) * map.CellSize, WallHeight, map.CellSize);
                    go.AddComponent<BoxCollider>().size = size;
                    var volume = go.AddComponent<NavMeshModifierVolume>();
                    volume.size = size + new Vector3(0, 20, 0);
                    volume.center = Vector3.zero;
                    volume.area = 1; // Not Walkable
                    c = end;
                }
        }

        // ------------------------------------------------------------------ props

        private static void Props(Transform level, ZoneMap map, ZoneLook look, ZoneTerrain terrain, System.Func<int, int, bool> isWall)
        {
            var dresser = new SetDresser(level);
            var rng = new System.Random(map.Id.Aggregate(17, (h, ch) => h * 31 + ch));
            string Pick(string[] from) => from[rng.Next(from.Length)];
            for (int r = 0; r < map.Height; r++)
                for (int c = 0; c < map.Width; c++)
                {
                    Position3 p = map.Center(c, r);
                    float x = (float)p.X, z = (float)p.Z, yaw = rng.Next(360);
                    if (look.FloorCell != null && map.IsWalkable(c, r)) look.FloorCell(dresser, map, c, r, rng);
                    switch (map[c, r])
                    {
                        case 'T': dresser.PutTree(Pick(look.Trees), x + Jitter(rng), terrain.HeightAt(x, z) - 0.1f, z + Jitter(rng), yaw, 0.9f + (float)rng.NextDouble() * 0.5f); break;
                        case 'o': if (look.CoverCell != null) look.CoverCell(dresser, map, c, r); else dresser.Put(Pick(look.Cover), x, 0, z, rng.Next(4) * 90 + rng.Next(-8, 8), 1.25f, false); break;
                        case '=': dresser.Put("Rail/EN_Rail_Track_Straight_4m", x, -0.12f, z, 90, 1, false); break;
                        case '#':
                            // Loose rocks along the foot of the cliffs.
                            if (look.Rocks.Length > 0 && !isWall(c, r) && NextToWalkable(map, c, r) && rng.NextDouble() < 0.35)
                                dresser.Put(Pick(look.Rocks), x + Jitter(rng), terrain.HeightAt(x, z) - 0.4f, z + Jitter(rng), yaw, 0.6f + (float)rng.NextDouble() * 0.5f, false);
                            break;
                    }
                }
        }

        // Standing water: only a decal, feet and shots do not know of it.
        private static void Puddles(Transform level, ZoneMap map, float share)
        {
            if (share <= 0) return;
            var root = new GameObject("Puddles " + map.Id).transform;
            root.SetParent(level);
            var rng = new System.Random(map.Id.Aggregate(91, (h, ch) => h * 31 + ch));
            Material[] kinds = { EffectSetBuilder.Puddle(0), EffectSetBuilder.Puddle(1), EffectSetBuilder.Puddle(2) };
            for (int r = 0; r < map.Height; r++)
                for (int c = 0; c < map.Width; c++)
                {
                    if (!map.IsWalkable(c, r) || map[c, r] == ',' || rng.NextDouble() >= share) continue;
                    Position3 p = map.Center(c, r);
                    float size = 1.6f + (float)rng.NextDouble() * 2.6f;
                    var d = new GameObject("Puddle").AddComponent<DecalProjector>();
                    d.transform.SetParent(root);
                    d.transform.SetPositionAndRotation(new Vector3((float)p.X + Jitter(rng), 0.2f, (float)p.Z + Jitter(rng)), Quaternion.Euler(90, rng.Next(360), 0));
                    d.size = new Vector3(size, size * (0.6f + (float)rng.NextDouble() * 0.4f), 0.8f);
                    d.pivot = Vector3.zero;
                    d.material = kinds[rng.Next(3)];
                    d.drawDistance = 60;
                    d.fadeScale = 0.8f;
                }
        }

        private static float Jitter(System.Random rng) => (float)rng.NextDouble() * 1.6f - 0.8f;

        private static bool NextToWalkable(ZoneMap map, int c, int r) =>
            map.IsWalkable(c + 1, r) || map.IsWalkable(c - 1, r) || map.IsWalkable(c, r + 1) || map.IsWalkable(c, r - 1);

        // ------------------------------------------------------------------ what the AI looks for

        private static void Markers(Transform level, ZoneMap map)
        {
            var root = new GameObject("AI " + map.Id).transform;
            root.SetParent(level);
            for (int r = 0; r < map.Height; r++)
                for (int c = 0; c < map.Width; c++)
                {
                    Position3 p = map.Center(c, r);
                    var at = new Vector3((float)p.X, 0, (float)p.Z);
                    if (map[c, r] == 'o')
                        foreach (Vector3 side in new[] { Vector3.forward, Vector3.back, Vector3.left, Vector3.right })
                            if (map.IsWalkable(c + (int)side.x, r - (int)side.z)) GreyboxBuilder.Marker(root, AiMarkerKind.Cover, at + side * 2.6f, 1);
                    if (!map.IsWalkable(c, r)) continue;
                    // Water: every other cell with a radius that reaches the ones between.
                    if (map[c, r] == ',' && (c + r) % 2 == 0) GreyboxBuilder.Marker(root, AiMarkerKind.Water, at, map.CellSize * 0.72f);
                    bool wallX = !map.IsWalkable(c - 1, r) || !map.IsWalkable(c + 1, r), wallZ = !map.IsWalkable(c, r - 1) || !map.IsWalkable(c, r + 1);
                    if (wallX && wallZ) GreyboxBuilder.Marker(root, AiMarkerKind.Corner, at, 1);
                    else if ((wallX || wallZ) && (c + r) % 3 == 0) GreyboxBuilder.Marker(root, AiMarkerKind.WallAnchor, at, 1);
                }
        }

        // ------------------------------------------------------------------ light

        // ART_DIRECTION 2: fixed exposure, one sun or moon, volumetric fog.
        private static void Light(ZoneLook look, string folder)
        {
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, folder + "/Volume.asset");
            Exposure exposure = profile.Add<Exposure>(true);
            exposure.mode.value = ExposureMode.Fixed;
            exposure.fixedExposure.value = look.Exposure;
            VisualEnvironment env = profile.Add<VisualEnvironment>(true);
            env.skyType.value = (int)SkyType.Gradient;
            GradientSky sky = profile.Add<GradientSky>(true);
            sky.top.value = look.SkyTop;
            sky.middle.value = look.SkyMiddle;
            sky.bottom.value = look.SkyBottom;
            sky.skyIntensityMode.value = SkyIntensityMode.Exposure;
            sky.exposure.value = look.SkyExposure;
            Fog fog = profile.Add<Fog>(false);
            fog.enabled.Override(true);
            fog.meanFreePath.Override(look.FogDistance);
            fog.baseHeight.Override(0);
            fog.maximumHeight.Override(look.FogHeight);
            fog.albedo.Override(look.FogColor);
            fog.enableVolumetricFog.Override(true);
            fog.depthExtent.Override(80);
            Bloom bloom = profile.Add<Bloom>(false);
            bloom.intensity.Override(0.15f);
            bloom.scatter.Override(0.65f);
            Vignette vignette = profile.Add<Vignette>(false);
            vignette.intensity.Override(0.25f);
            Tonemapping tone = profile.Add<Tonemapping>(false);
            tone.mode.Override(TonemappingMode.ACES);
            HDShadowSettings shadows = profile.Add<HDShadowSettings>(false);
            shadows.maxShadowDistance.Override(60);
            foreach (VolumeComponent c in profile.components) AssetDatabase.AddObjectToAsset(c, profile);
            EditorUtility.SetDirty(profile);
            var volume = new GameObject("Volume").AddComponent<Volume>();
            volume.isGlobal = true;
            volume.sharedProfile = profile;
            if (look.GreyRadius > 0)
            {
                // Colour drains out of the world the closer one comes.
                var grey = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(grey, folder + "/Grey.asset");
                ColorAdjustments colors = grey.Add<ColorAdjustments>(false);
                colors.saturation.Override(-75);
                AssetDatabase.AddObjectToAsset(colors, grey);
                EditorUtility.SetDirty(grey);
                var local = new GameObject("Grey").AddComponent<Volume>();
                local.transform.position = new Vector3(look.GreyAt.x, 0, look.GreyAt.y);
                var sphere = local.gameObject.AddComponent<SphereCollider>();
                sphere.isTrigger = true;
                sphere.radius = look.GreyRadius;
                local.isGlobal = false;
                local.blendDistance = look.GreyBlend;
                local.priority = 1;
                local.sharedProfile = grey;
            }
            if (look.Below != null)
            {
                // Rooms under the ground: hardly any sky.
                var under = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(under, folder + "/Below.asset");
                GradientSky dim = under.Add<GradientSky>(false);
                dim.exposure.Override(look.SkyExposure - look.BelowDarker);
                Fog mist = under.Add<Fog>(false);
                mist.meanFreePath.Override(look.FogDistance * 0.7f);
                foreach (VolumeComponent c in under.components) AssetDatabase.AddObjectToAsset(c, under);
                EditorUtility.SetDirty(under);
                var local = new GameObject("Below").AddComponent<Volume>();
                local.transform.position = new Vector3(0, 0, ZoneMap.SubmapSpacing * 1.4f);
                var box = local.gameObject.AddComponent<BoxCollider>();
                box.isTrigger = true;
                box.size = new Vector3(2000, 400, ZoneMap.SubmapSpacing);
                local.isGlobal = false;
                local.priority = 1;
                local.sharedProfile = under;
            }
            if (look.SunLux <= 0) return;

            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.gameObject.AddComponent<HDAdditionalLightData>();
            sun.lightUnit = LightUnit.Lux;
            sun.intensity = look.SunLux;
            sun.useColorTemperature = true;
            sun.colorTemperature = look.SunKelvin;
            sun.color = look.SunFilter;
            sun.shadows = LightShadows.Soft;
            sun.gameObject.AddComponent<SubmapLight>().Configure(look.Cave ? 0.5f : 1, look.BelowSun);
            // The azimuth says where the light comes from.
            sun.transform.rotation = Quaternion.Euler(look.SunElevation, look.SunAzimuth - 180, 0);
        }
    }

    /// <summary>Puts kit pieces and lamps into a scene that is being built.</summary>
    public sealed class SetDresser
    {
        private readonly Transform _root;

        /// <summary>Adds everything under a new object of <paramref name="level"/>.</summary>
        public SetDresser(Transform level)
        {
            _root = new GameObject("Set").transform;
            _root.SetParent(level);
        }

        /// <summary>Places a kit piece ("Family/Id"). Without a collider it is only for the eye; the map already blocks its cells.</summary>
        public GameObject Put(string piece, float x, float y, float z, float yaw = 0, float scale = 1, bool collide = true)
        {
            string path = ArtPipeline.PrefabFolder + "/Environment/" + piece + ".prefab";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (prefab == null) throw new FileNotFoundException("no kit piece " + piece + "; run ArtPipeline.BuildAll first", path);
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, _root);
            go.transform.SetPositionAndRotation(new Vector3(x, y, z), Quaternion.Euler(0, yaw, 0));
            go.transform.localScale = Vector3.one * scale;
            if (!collide) foreach (Collider c in go.GetComponentsInChildren<Collider>()) c.enabled = false;
            foreach (Transform t in go.GetComponentsInChildren<Transform>()) t.gameObject.isStatic = true;
            return go;
        }

        /// <summary>Like <see cref="Put"/>, for things tall enough to hide the player: they vanish while they do.</summary>
        public GameObject PutTall(string piece, float x, float y, float z, float yaw = 0, bool collide = false)
        {
            GameObject go = Put(piece, x, y, z, yaw, 1, collide);
            go.AddComponent<Occluder>();
            return go;
        }

        /// <summary>A tree: its cell already stops feet, and it vanishes while it hides the player.</summary>
        public void PutTree(string piece, float x, float y, float z, float yaw, float scale) => Put(piece, x, y, z, yaw, scale, false).AddComponent<Occluder>();

        /// <summary>A plain box standing on the floor: furniture the kit does not have.</summary>
        public GameObject Box(string material, float x, float z, float width, float height, float depth, float yaw = 0, float y = 0.03f, bool collide = true)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = "Box";
            go.transform.SetParent(_root);
            go.transform.SetPositionAndRotation(new Vector3(x, y + height / 2, z), Quaternion.Euler(0, yaw, 0));
            go.transform.localScale = new Vector3(width, height, depth);
            go.GetComponent<Renderer>().sharedMaterial = ZoneTerrain.Triplanar(material);
            if (!collide) Object.DestroyImmediate(go.GetComponent<Collider>());
            go.isStatic = true;
            return go;
        }

        /// <summary>Strews things over a rectangle, in small heaps with room to walk between them.</summary>
        public void Clutter(float x0, float z0, float x1, float z1, int heaps, params string[] pieces)
        {
            var rng = new System.Random((int)(x0 * 31 + z0 * 17 + heaps));
            var taken = new System.Collections.Generic.List<Vector2>();
            for (int tries = 0; taken.Count < heaps && tries < heaps * 30; tries++)
            {
                var at = new Vector2(Mathf.Lerp(x0, x1, (float)rng.NextDouble()), Mathf.Lerp(z0, z1, (float)rng.NextDouble()));
                bool near = false;
                foreach (Vector2 t in taken) near |= (t - at).sqrMagnitude < 5 * 5;
                if (near) continue;
                taken.Add(at);
                int n = 1 + rng.Next(3);
                for (int i = 0; i < n; i++)
                {
                    float a = (i / (float)n + (float)rng.NextDouble() * 0.2f) * Mathf.PI * 2, d = i == 0 ? 0 : 1.1f + (float)rng.NextDouble() * 0.4f;
                    Put("Props/" + pieces[rng.Next(pieces.Length)], at.x + Mathf.Cos(a) * d, 0.03f, at.y + Mathf.Sin(a) * d, rng.Next(360), 0.9f + (float)rng.NextDouble() * 0.25f);
                }
            }
        }

        /// <summary>Marks a part of a boss's arena.</summary>
        public ArenaPoint Arena(string kind, float x, float z)
        {
            var p = new GameObject("Arena " + kind).AddComponent<ArenaPoint>();
            p.transform.SetParent(_root);
            p.transform.position = new Vector3(x, 0, z);
            p.Kind = kind;
            return p;
        }

        /// <summary>A round step that bodies walk up onto; its look is a kit piece.</summary>
        public void Step(float x, float z, float radius, float height)
        {
            GameObject go = Cylinder("Step", x, height / 2, z, radius * 2, height, radius * 2);
            go.AddComponent<MeshCollider>().sharedMesh = go.GetComponent<MeshFilter>().sharedMesh;
            Object.DestroyImmediate(go.GetComponent<Renderer>());
        }

        /// <summary>A low platform that bodies walk up onto; its look is a kit piece.</summary>
        public void Platform(float x, float z, float width, float depth, float height)
        {
            var box = new GameObject("Platform").AddComponent<BoxCollider>();
            box.transform.SetParent(_root);
            box.transform.position = new Vector3(x, height / 2, z);
            box.size = new Vector3(width, height, depth);
            box.gameObject.isStatic = true;
        }

        /// <summary>
        /// A creature that will never move, in the pose it has on its museum stand (first frame of its clip "awaken"): the
        /// very same body as the living one, so that nobody can tell them apart. Its middle stops feet.
        /// </summary>
        public GameObject Mounted(string creature, float x, float y, float z, float yaw, Vector3 solid)
        {
            var views = AssetDatabase.LoadAssetAtPath<ViewCatalog>(GreyboxBuilder.CatalogPath);
            if (!views.Clips.TryFind(new[] { creature }, "awaken", out Game.Animation.ClipLibrary.Entry clip)) throw new FileNotFoundException("no clip awaken for " + creature);
            var go = (GameObject)PrefabUtility.InstantiatePrefab(views.EnemyPrefab(creature), _root);
            PrefabUtility.UnpackPrefabInstance(go, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            go.name = "Mounted " + creature;
            clip.clip.SampleAnimation(go, 0);
            foreach (Animator a in go.GetComponentsInChildren<Animator>()) Object.DestroyImmediate(a);
            foreach (Collider c in go.GetComponentsInChildren<Collider>()) Object.DestroyImmediate(c);
            go.transform.SetPositionAndRotation(new Vector3(x, y, z), Quaternion.Euler(0, yaw, 0));
            var box = new GameObject("Solid").AddComponent<BoxCollider>();
            box.transform.SetParent(go.transform, false);
            box.size = solid;
            box.center = new Vector3(0, solid.y / 2, 0);
            return go;
        }

        /// <summary>A sheet of water of a boss's arena, moved by the fight.</summary>
        public void Water(string kind, float x, float z, float width, float depth)
        {
            GameObject go = Cylinder("Sheet", x, 0, z, width, 0.01f, depth);
            go.isStatic = false;
            go.transform.SetParent(Arena(kind, x, z).transform, true);
            var r = go.GetComponent<Renderer>();
            r.sharedMaterial = AssetDatabase.LoadAssetAtPath<Material>("Assets/Settings/Zones/Materials/MT_water_cistern.mat");
            r.shadowCastingMode = ShadowCastingMode.Off;
        }

        private GameObject Cylinder(string name, float x, float y, float z, float width, float height, float depth)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cylinder); // two metres high
            Object.DestroyImmediate(go.GetComponent<Collider>());
            go.name = name;
            go.transform.SetParent(_root);
            go.transform.position = new Vector3(x, y, z);
            go.transform.localScale = new Vector3(width, height / 2, depth);
            go.isStatic = true;
            return go;
        }

        /// <summary>A brazier of a boss's arena, with its fire.</summary>
        public void Brazier(float x, float z)
        {
            ArenaPoint p = Arena("brazier", x, z);
            Put("Props/PR_Brazier", x, 0, z, x * 7, 1.3f).transform.SetParent(p.transform, true);
            Light fire = Point(x, 1.9f, z, 16000, 12, 0.18f, false);
            fire.useColorTemperature = true;
            fire.colorTemperature = 1800;
            fire.transform.SetParent(p.transform, true);
        }

        /// <summary>A counter with an overhanging top.</summary>
        public void Counter(float x, float z, float length, float yaw = 0)
        {
            Box("M_wood_dark", x, z, length, 0.95f, 0.7f, yaw);
            Box("M_wood_floor", x, z, length + 0.15f, 0.07f, 0.85f, yaw, 0.98f, false);
        }

        /// <summary>A table with two benches and a lamp on it.</summary>
        public void Table(float x, float z, float yaw = 0)
        {
            Box("M_wood_dark", x, z, 1.7f, 0.78f, 0.9f, yaw);
            Box("M_linen_cotton", x, z, 1.3f, 0.02f, 0.95f, yaw, 0.81f, false);
            Vector3 side = Quaternion.Euler(0, yaw, 0) * Vector3.forward * 0.95f;
            Box("M_wood_floor", x + side.x, z + side.z, 1.5f, 0.45f, 0.35f, yaw);
            Box("M_wood_floor", x - side.x, z - side.z, 1.5f, 0.45f, 0.35f, yaw);
            Put("Props/PR_Lantern_Kerosene", x, 0.84f, z, yaw + 30, 0.8f, false);
        }

        /// <summary>Shelves full of goods, back to the wall.</summary>
        public void Shelf(float x, float z, float length, float yaw = 0)
        {
            Box("M_wood_dark", x, z, length, 1.7f, 0.45f, yaw);
            Vector3 along = Quaternion.Euler(0, yaw, 0) * Vector3.right;
            string[] goods = { "M_burlap", "M_brass_tarnished", "M_leather_worn", "M_linen_cotton" };
            int n = Mathf.FloorToInt(length / 0.6f);
            for (int i = 0; i < n; i++)
            {
                Vector3 p = along * ((i + 0.5f) * length / n - length / 2);
                Box(goods[(i * 3 + n) % goods.Length], x + p.x, z + p.z, 0.36f, 0.22f + i % 3 * 0.09f, 0.3f, yaw + i * 9, 1.73f, false);
            }
        }

        /// <summary>A lamp of the ART_DIRECTION light table.</summary>
        public Light Lamp(float x, float y, float z, float kelvin, float lumen, float range, float flicker = 0, bool shadows = false)
        {
            Light l = Point(x, y, z, lumen, range, flicker, shadows);
            l.useColorTemperature = true;
            l.colorTemperature = kelvin;
            GreyboxBuilder.Marker(_root, AiMarkerKind.Light, new Vector3(x, 0, z), range);
            return l;
        }

        /// <summary>The Hue: light of a colour no lamp has.</summary>
        public Light Hue(float x, float y, float z, float lumen, float range)
        {
            Light l = Point(x, y, z, lumen, range, 0, false);
            l.color = new Color32(0x7B, 0x3C, 0xFF, 255);
            return l;
        }

        private Light Point(float x, float y, float z, float lumen, float range, float flicker, bool shadows)
        {
            var l = new GameObject("Lamp").AddComponent<Light>();
            l.transform.SetParent(_root);
            l.transform.position = new Vector3(x, y, z);
            l.type = LightType.Point;
            l.gameObject.AddComponent<HDAdditionalLightData>();
            l.lightUnit = LightUnit.Lumen;
            l.intensity = LightUnitUtils.ConvertIntensity(l, lumen, LightUnit.Lumen, LightUnitUtils.GetNativeLightUnit(LightType.Point));
            l.range = range;
            l.shadows = shadows ? LightShadows.Soft : LightShadows.None;
            if (flicker > 0) l.gameObject.AddComponent<LampFlicker>().Configure(flicker);
            return l;
        }
    }
}
