using System.Collections.Generic;
using System.IO;
using DrownedStar.Core.Data;
using DrownedStar.Editor.Art;
using DrownedStar.Game;
using DrownedStar.Game.Animation;
using DrownedStar.Game.UI;
using DrownedStar.Game.World;
using Unity.AI.Navigation;
using Unity.Cinemachine;
using Unity.Cinemachine.TargetTracking;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;

namespace DrownedStar.Editor.Levels
{
    /// <summary>Builds the Milestone A grey-box scene and its assets from code, so it can be rebuilt at any time.</summary>
    public static class GreyboxBuilder
    {
        /// <summary>The scene this builder writes.</summary>
        public const string ScenePath = "Assets/Scenes/Greybox.unity";
        private const string Folder = "Assets/Settings/Greybox";
        private const float Half = 24, WallHeight = 3;

        /// <summary>Batch entry point.</summary>
        [MenuItem("Drowned Star/Levels/Build Greybox")]
        public static void Build()
        {
            Directory.CreateDirectory(Folder);
            Directory.CreateDirectory("Assets/Scenes");
            Directory.CreateDirectory("Assets/UI");
            AssetDatabase.Refresh();
            GameDatabase db = GameDatabase.LoadFromDirectory(Application.dataPath + "/Data");

            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            // After NewScene, which unloads assets nothing references yet.
            ViewCatalog views = BuildCatalog(db);
            BuildPanel();
            Lighting();
            Transform level = Level();
            NavMeshSurface surface = level.gameObject.AddComponent<NavMeshSurface>();
            surface.collectObjects = CollectObjects.Children;
            surface.useGeometry = NavMeshCollectGeometry.PhysicsColliders;
            surface.BuildNavMesh();
            Save(surface.navMeshData, Folder + "/Greybox_NavMesh.asset");

            var start = new GameObject("PlayerStart").transform;
            start.position = new Vector3(-16, 0, -16);
            Pack("pk_dockhand_shamble", new Vector3(0, 0, 0));
            Pack("pk_dockhand_spitter", new Vector3(14, 0, 2));
            Pack("pk_gutter_gang", new Vector3(8, 0, 16));

            (Camera camera, CinemachineCamera follow) = Cameras(start.position, db.Constants.Camera);
            // People and things of a haven, so that every screen can be tried here.
            Use(InteractKind.Npc, "npc_ozias_pell", new Vector3(-20, 0, -12), 120);
            Use(InteractKind.Lore, "lore_casebook_excerpt", new Vector3(-12, 0, -20), 0);
            Use(InteractKind.Stash, "", new Vector3(-20, 0, -17), 90);
            GameUi screens = Screens();

            var game = new GameObject("Game").AddComponent<GameBootstrap>();
            var so = new SerializedObject(game);
            so.FindProperty("views").objectReferenceValue = views;
            so.FindProperty("ui").objectReferenceValue = screens;
            so.FindProperty("testLevel").boolValue = true;
            so.FindProperty("mainCamera").objectReferenceValue = camera;
            so.FindProperty("followCamera").objectReferenceValue = follow;
            so.FindProperty("playerStart").objectReferenceValue = start;
            so.ApplyModifiedPropertiesWithoutUndo();

            EditorSceneManager.SaveScene(scene, ScenePath);
            MenuBuilder.Build(CatalogPath);
            // The menu comes first: a build starts there.
            // The menu comes first; the zones that are already listed stay.
            var scenes = new System.Collections.Generic.List<EditorBuildSettingsScene> { new EditorBuildSettingsScene(MenuBuilder.ScenePath, true), new EditorBuildSettingsScene(ScenePath, true) };
            foreach (EditorBuildSettingsScene s in EditorBuildSettings.scenes)
                if (s.path != MenuBuilder.ScenePath && s.path != ScenePath) scenes.Add(s);
            EditorBuildSettings.scenes = scenes.ToArray();
            AssetDatabase.SaveAssets();
            Debug.Log("[Greybox] built " + ScenePath);
        }

        /// <summary>Item classes and Rite props that have a model.</summary>
        internal static readonly (string id, string model)[] Weapons =
        {
            ("revolver", "WP_Revolver_Service"), ("shotgun", "WP_Shotgun_Coach"), ("tommy_gun", "WP_TommyGun_M1928"),
            ("tome", "WP_Tome_Grimoire"), ("brass_knuckles", "WP_BrassKnuckles"), ("sceptre", "WP_Relic_Sceptre"), ("ritual_dagger", "WP_Ritual_Dagger"), ("reliquary", "WP_Relic_Sceptre"),
        };

        internal static ViewCatalog BuildCatalog(GameDatabase db)
        {
            var classes = new List<ViewCatalog.Entry>();
            foreach (ClassDef c in db.ClassesData.Classes) classes.Add(Entry(c.Id, "Characters"));
            var enemies = new List<ViewCatalog.Entry>();
            foreach (EnemyDef e in db.EnemiesData.Enemies) enemies.Add(Entry(e.Id, "Creatures"));

            // Item classes and Rite props that have a model.
            var props = new List<ViewCatalog.Entry>();
            foreach ((string id, string model) in Weapons)
                props.Add(new ViewCatalog.Entry { id = id, prefab = Entry(model, "Weapons").prefab });

            // Things a zone is furnished with at run time.
            foreach ((string id, string model) in new[] { ("set_waypoint", "Props/PR_WaypointObelisk"), ("set_chest", "Props/PR_Chest_Strongbox"),
                ("set_haven", "Props/PR_HavenLamp_Post"), ("set_lantern", "Props/PR_Lantern_Kerosene"),
                ("set_crate", "Props/PR_Crate_Small"), ("set_barrel", "Props/PR_Barrel"), ("set_pew", "Church/EN_Church_Pew_4m"),
                ("set_ooze", "Museum/PR_Museum_Ooze"), ("set_artifact", "Museum/PR_Museum_Artifact") })
                props.Add(new ViewCatalog.Entry { id = id, prefab = Entry(model, "Environment").prefab });
            props.Add(new ViewCatalog.Entry { id = "set_rat_crack", prefab = Entry("enemy_wall_rats_crack_spawner", "Creatures").prefab });

            var catalog = ScriptableObject.CreateInstance<ViewCatalog>();
            var library = AssetDatabase.LoadAssetAtPath<ClipLibrary>(ArtPipeline.ClipLibraryPath);
            if (library == null) throw new FileNotFoundException("no clip library; run ArtPipeline.BuildAll first", ArtPipeline.ClipLibraryPath);
            // Named people without a model of their own borrow a townsfolk body. Whitcombe is only a voice, Crane is the boss.
            var borrowed = new Dictionary<string, string>
            {
                ["npc_hollis_marsh"] = "npc_townsfolk_male", ["npc_tom_greeley"] = "npc_townsfolk_male", ["npc_abijah_lowe"] = "npc_townsfolk_male",
                ["npc_eben_coffin"] = "npc_townsfolk_male", ["npc_miriam_coffin"] = "npc_townsfolk_female", ["npc_ada_thessaly"] = "npc_townsfolk_female",
                ["npc_amos_tilley"] = "npc_townsfolk_male", ["npc_silas_penhallow"] = "npc_townsfolk_male",
                ["npc_constance_wainwright"] = "npc_townsfolk_female", ["npc_winifred_oakes"] = "npc_townsfolk_female",
            };
            var npcs = new List<ViewCatalog.Entry>();
            foreach (NpcDef n in db.NpcsData.Npcs)
            {
                var body = AssetDatabase.LoadAssetAtPath<GameObject>(ArtPipeline.PrefabFolder + "/Characters/" + n.Id + ".prefab");
                if (body == null && borrowed.TryGetValue(n.Id, out string other)) body = AssetDatabase.LoadAssetAtPath<GameObject>(ArtPipeline.PrefabFolder + "/Characters/" + other + ".prefab");
                if (body != null) npcs.Add(new ViewCatalog.Entry { id = n.Id, prefab = body });
            }
            foreach (string id in new[] { "npc_townsfolk_male", "npc_townsfolk_female" }) npcs.Add(Entry(id, "Characters")); // visitors without a name
            catalog.Set(classes, enemies, props, npcs, library);
            catalog.Effects = EffectSetBuilder.Create();
            catalog.Sounds = Save(SoundBankBuilder.Create(db), "Assets/Settings/SoundBank.asset");
            ViewCatalog saved = Save(catalog, CatalogPath);
            if (File.Exists(HeroStage.HeroPrefabBuilder.PrefabPath)) HeroStage.HeroPrefabBuilder.Build();
            PeopleBuilder.Fill(saved);
            return saved;
        }

        internal static ViewCatalog.Entry Entry(string id, string group)
        {
            string path = ArtPipeline.PrefabFolder + "/" + group + "/" + id + ".prefab";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (prefab == null) throw new FileNotFoundException("no prefab for " + id + "; run ArtPipeline.BuildAll first", path);
            return new ViewCatalog.Entry { id = id, prefab = prefab };
        }

        /// <summary>Adds the UI and the event system that feeds mouse and keyboard to it.</summary>
        internal static GameUi Screens()
        {
            var document = new GameObject("UI").AddComponent<UIDocument>();
            document.panelSettings = AssetDatabase.LoadAssetAtPath<PanelSettings>(PanelPath);
            new GameObject("EventSystem", typeof(EventSystem), typeof(InputSystemUIInputModule));
            return document.gameObject.AddComponent<GameUi>();
        }

        private static void Use(InteractKind kind, string id, Vector3 at, float yaw)
        {
            var i = new GameObject(kind + " " + id).AddComponent<Interactable>();
            i.transform.SetPositionAndRotation(at, Quaternion.Euler(0, yaw, 0));
            i.Configure(kind, id);
            if (kind == InteractKind.Npc) return;
            Vector3 size = kind == InteractKind.Stash ? new Vector3(1.4f, 0.8f, 0.8f) : new Vector3(0.4f, 0.05f, 0.3f);
            Box(i.transform, "Body", at + Vector3.up * size.y / 2, size, Lit(kind == InteractKind.Stash ? "M_GreyboxChest" : "M_GreyboxPaper", kind == InteractKind.Stash ? new Color(0.35f, 0.2f, 0.1f) : new Color(0.8f, 0.75f, 0.6f)));
        }

        internal const string CatalogPath = "Assets/Settings/ViewCatalog.asset";
        private const string PanelPath = "Assets/UI/HudPanel.asset";

        internal static void BuildPanel()
        {
            const string theme = "Assets/UI/DrownedStar.tss";
            if (!File.Exists(theme))
            {
                File.WriteAllText(theme, "@import url(\"unity-theme://default\");\n");
                AssetDatabase.ImportAsset(theme);
            }
            var panel = ScriptableObject.CreateInstance<PanelSettings>();
            panel.themeStyleSheet = AssetDatabase.LoadAssetAtPath<ThemeStyleSheet>(theme);
            panel.scaleMode = PanelScaleMode.ScaleWithScreenSize;
            panel.referenceResolution = new Vector2Int(1920, 1080);
            Save(panel, PanelPath);
        }

        // Overwrites in place, so references and guids survive a rebuild.
        internal static T Save<T>(T asset, string path) where T : Object
        {
            var existing = AssetDatabase.LoadAssetAtPath<T>(path);
            if (existing == null || asset is NavMeshData)
            {
                if (existing != null) AssetDatabase.DeleteAsset(path);
                AssetDatabase.CreateAsset(asset, path);
                return asset;
            }
            string name = existing.name;
            EditorUtility.CopySerialized(asset, existing);
            existing.name = name;
            EditorUtility.SetDirty(existing);
            return existing;
        }

        private static void Lighting()
        {
            const string path = Folder + "/Greybox_Volume.asset";
            AssetDatabase.DeleteAsset(path);
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, path);
            Exposure exposure = profile.Add<Exposure>(true);
            exposure.mode.value = ExposureMode.Fixed;
            exposure.fixedExposure.value = 8.8f;
            VisualEnvironment env = profile.Add<VisualEnvironment>(true);
            env.skyType.value = (int)SkyType.Gradient;
            GradientSky sky = profile.Add<GradientSky>(true);
            sky.top.value = new Color(0.25f, 0.33f, 0.4f);
            sky.middle.value = new Color(0.35f, 0.42f, 0.44f);
            sky.bottom.value = new Color(0.12f, 0.14f, 0.15f);
            sky.skyIntensityMode.value = SkyIntensityMode.Exposure;
            sky.exposure.value = 9.5f;
            foreach (VolumeComponent c in profile.components) AssetDatabase.AddObjectToAsset(c, profile);
            EditorUtility.SetDirty(profile);
            var volume = new GameObject("Volume").AddComponent<Volume>();
            volume.isGlobal = true;
            volume.sharedProfile = profile;

            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.gameObject.AddComponent<HDAdditionalLightData>();
            sun.lightUnit = LightUnit.Lux;
            sun.intensity = 5000;
            sun.color = new Color(1f, 0.88f, 0.72f);
            sun.shadows = LightShadows.Soft;
            sun.transform.rotation = Quaternion.Euler(48, 20, 0);
        }

        private static Transform Level()
        {
            var root = new GameObject("Level").transform;
            Material ground = Lit("M_GreyboxGround", new Color(0.2f, 0.21f, 0.2f)), wall = Lit("M_GreyboxWall", new Color(0.3f, 0.28f, 0.25f));
            Box(root, "Ground", new Vector3(0, -0.5f, 0), new Vector3(Half * 2, 1, Half * 2), ground);
            float y = WallHeight / 2;
            Box(root, "Wall N", new Vector3(0, y, Half), new Vector3(Half * 2, WallHeight, 1), wall);
            Box(root, "Wall S", new Vector3(0, y, -Half), new Vector3(Half * 2, WallHeight, 1), wall);
            Box(root, "Wall E", new Vector3(Half, y, 0), new Vector3(1, WallHeight, Half * 2), wall);
            Box(root, "Wall W", new Vector3(-Half, y, 0), new Vector3(1, WallHeight, Half * 2), wall);

            foreach (Vector3 p in new[] { new Vector3(-8, 0, 2), new Vector3(4, 0, -8), new Vector3(8, 0, 8), new Vector3(-6, 0, 14), new Vector3(16, 0, -10) })
            {
                Box(root, "Crates", p + Vector3.up, new Vector3(3, 2, 2), wall);
                Marker(root, AiMarkerKind.Cover, p + new Vector3(0, 0, 1.8f), 1);
                Marker(root, AiMarkerKind.Cover, p + new Vector3(0, 0, -1.8f), 1);
            }
            foreach (int sx in new[] { -1, 1 })
                foreach (int sz in new[] { -1, 1 })
                    Marker(root, AiMarkerKind.Corner, new Vector3(sx * (Half - 2), 0, sz * (Half - 2)), 1);
            return root;
        }

        internal static Material Lit(string name, Color color)
        {
            var m = new Material(Shader.Find("HDRP/Lit"));
            m.SetColor("_BaseColor", color);
            m.SetFloat("_Smoothness", 0.2f);
            HDMaterial.ValidateMaterial(m);
            return Save(m, Folder + "/" + name + ".mat");
        }

        internal static void Box(Transform parent, string name, Vector3 center, Vector3 size, Material material)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent);
            go.transform.position = center;
            go.transform.localScale = size;
            go.GetComponent<Renderer>().sharedMaterial = material;
            go.isStatic = true;
        }

        internal static void Marker(Transform parent, AiMarkerKind kind, Vector3 position, float radius)
        {
            var m = new GameObject("AI " + kind).AddComponent<AiMarker>();
            m.transform.SetParent(parent);
            m.transform.position = position;
            m.Configure(kind, radius);
        }

        private static void Pack(string template, Vector3 position)
        {
            var p = new GameObject("Pack " + template).AddComponent<PackSpawnPoint>();
            p.transform.position = position;
            p.Configure(template, 1);
        }

        // GDD 4.2: every number comes from constants.camera.
        internal static (Camera, CinemachineCamera) Cameras(Vector3 target, ConstantsCamera cfg)
        {
            var camera = new GameObject("Main Camera").AddComponent<Camera>();
            camera.tag = "MainCamera";
            camera.gameObject.AddComponent<HDAdditionalCameraData>();
            camera.gameObject.AddComponent<AudioListener>();
            camera.gameObject.AddComponent<CinemachineBrain>();

            var follow = new GameObject("Follow Camera").AddComponent<CinemachineCamera>();
            follow.transform.rotation = Quaternion.Euler((float)cfg.PitchDeg, (float)cfg.YawDeg, 0);
            LensSettings lens = LensSettings.Default;
            lens.FieldOfView = (float)cfg.FovVerticalDeg;
            lens.NearClipPlane = (float)cfg.NearClip;
            lens.FarClipPlane = (float)cfg.FarClip;
            follow.Lens = lens;
            var body = follow.gameObject.AddComponent<CinemachineFollow>();
            body.FollowOffset = follow.transform.rotation * Vector3.back * (float)cfg.DistanceDefault + Vector3.up;
            TrackerSettings tracker = TrackerSettings.Default;
            tracker.BindingMode = Unity.Cinemachine.TargetTracking.BindingMode.WorldSpace;
            tracker.PositionDamping = Vector3.one * (float)cfg.FollowSmoothTime;
            body.TrackerSettings = tracker;
            follow.transform.position = target + body.FollowOffset;
            camera.transform.SetPositionAndRotation(follow.transform.position, follow.transform.rotation);
            return (camera, follow);
        }
    }
}
