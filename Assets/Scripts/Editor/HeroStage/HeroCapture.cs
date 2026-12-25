using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DrownedStar.Game.HeroStage;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;
using UnityEngine.UIElements;
using MouseButton = UnityEngine.InputSystem.LowLevel.MouseButton;
using Stage = DrownedStar.Game.HeroStage.HeroStage;

namespace DrownedStar.Editor.HeroStage
{
    /// <summary>
    /// Pictures of the stage from the command line, in play mode, so that everything runs as it does for a player:
    /// Unity -batchmode -projectPath ... -executeMethod DrownedStar.Editor.HeroStage.HeroCapture.Run -shots C:/.../shots.json     (no -quit, it ends by itself)
    /// The file lists stills, turntables and played scenes; see tools/blender/hero/stage/README.md.
    /// </summary>
    [InitializeOnLoad]
    public static class HeroCapture
    {
        private const string Key = "HeroStage.Shots";

        /// <summary>One picture, turntable or played scene.</summary>
        [Serializable]
        public sealed class Shot
        {
            public string name = "shot";
            /// <summary>still, turn, play, or time (a played scene that is measured, not saved).</summary>
            public string kind = "still";
            /// <summary>full, none, or item ids with commas.</summary>
            public string gear = "full";
            public string clip = "idle";
            public float time;
            /// <summary>game (the camera of the game) or orbit; for a played scene beside: goes with her and keeps the direction it has at the start.</summary>
            public string camera = "orbit";
            public float yaw = 24, pitch = 8, distance = 3.2f, fov = 32;
            /// <summary>Bone the orbit camera looks at, or a height in metres.</summary>
            public string target = "1.0";
            public float side, up;
            public float heroYaw = float.NaN, x = float.NaN, z = float.NaN;
            /// <summary>turn: she turns on the spot and the camera stays, instead of the camera going round her.</summary>
            public bool spin;
            /// <summary>0..1: how far she looks into the camera.</summary>
            public float look;
            /// <summary>0 (open) to 1 (shut) holds the lids; below 0 they move by themselves.</summary>
            public float lids = -1;
            /// <summary>Lays the key list over the picture.</summary>
            public bool list;
            /// <summary>
            /// Numbers for this picture only. Materials: "M_Coat_Wool _SmoothnessMax 0.9" or with four numbers for a colour; film: "@WhiteBalance temperature -20";
            /// light: "!Gas lamp kelvin 3000" (kelvin, times, range or a colour with three numbers); the light at her back: "~away 3 2.2"; hanging things: "#wind 0 0 0", "#legs 0", "#links 0"; "#print" writes where every joint hangs into the log.
            /// </summary>
            public string[] tweak = Array.Empty<string>();
            /// <summary>time: without the mirror of the puddles, to see what it costs.</summary>
            public bool noMirror;
            public int frames = 1, settle = 24, width, height, lod = -1;
            /// <summary>play: seconds per frame of the player (1/60 if empty) and what is pressed when.</summary>
            public float step, seconds = 8;
            public int every = 1;
            public Press[] keys = Array.Empty<Press>();
        }

        /// <summary>A key or button held from one second to another. Keys by their name in the Input System (w, leftShift, space, 1, c), or mouse, right, wheel, aim, drag.</summary>
        [Serializable] public sealed class Press { public string key; public float at, until; public float x, y; }

        [Serializable] private sealed class Job { public string output; public int width = 1600, height = 900; public string format = "png"; public Shot[] shots = Array.Empty<Shot>(); }

        static HeroCapture()
        {
            if (SessionState.GetString(Key, "").Length > 0) EditorApplication.playModeStateChanged += s => { if (s == PlayModeStateChange.EnteredPlayMode) new Runner(SessionState.GetString(Key, "")).Begin(); };
        }

        /// <summary>Command line entry.</summary>
        public static void Run()
        {
            string[] a = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(a, "-shots");
            if (i < 0 || i + 1 >= a.Length || !File.Exists(a[i + 1])) { Debug.LogError("[HeroStage] -shots <file.json> is missing"); EditorApplication.Exit(2); return; }
            SessionState.SetString(Key, a[i + 1]);
            ShaderUtil.allowAsyncCompilation = false;
            EditorSceneManager.OpenScene(HeroStageBuild.ScenePath);
            EditorApplication.EnterPlaymode();
        }

        private sealed class Runner
        {
            private readonly string _file;
            private Job _job;
            private Stage _stage;
            private Camera _lens;
            private IEnumerator<bool> _work;
            private int _last = -1;
            private Keyboard _keys;
            private Mouse _mouse;
            private RenderTexture _list;
            private Texture2D _listRead;
            private PanelSettings _panel;
            private readonly System.Diagnostics.Stopwatch _clock = System.Diagnostics.Stopwatch.StartNew();

            public Runner(string file) => _file = file;

            public void Begin()
            {
                ShaderUtil.allowAsyncCompilation = false;
                Application.runInBackground = true;
                Time.captureFramerate = 60;
                _job = JsonUtility.FromJson<Job>(File.ReadAllText(_file));
                Directory.CreateDirectory(_job.output);
                EditorApplication.update += Next;
            }

            // One step of the work for each frame of the player.
            private void Next()
            {
                if (Time.frameCount == _last) return;
                _last = Time.frameCount;
                try
                {
                    if (_work == null)
                    {
                        _stage = UnityEngine.Object.FindFirstObjectByType<Stage>();
                        if (_stage == null || _stage.Clips == null) return;
                        _lens = _stage.Eye.Lens;
                        _work = Work().GetEnumerator();
                    }
                    if (_work.MoveNext()) return;
                    Finish(0);
                }
                catch (Exception e) { Debug.LogError("[HeroStage] capture failed: " + e); Finish(4); }
            }

            private void Finish(int code)
            {
                EditorApplication.update -= Next;
                SessionState.EraseString(Key);
                Debug.Log("[HeroStage] capture ended with " + code + " after " + (_clock.ElapsedMilliseconds / 1000f).ToString("0.0") + " s");
                EditorApplication.Exit(code);
            }

            private IEnumerable<bool> Work()
            {
                _stage.Manual = true;
                for (int i = 0; i < 4; i++) { _lens.Render(); yield return true; } // the mirrors fill
                foreach (Shot s in _job.shots)
                {
                    int w = s.width > 0 ? s.width : _job.width, h = s.height > 0 ? s.height : _job.height;
                    var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { name = "Shot" };
                    var read = new Texture2D(w, h, TextureFormat.RGB24, false);
                    _lens.targetTexture = rt;
                    _lens.aspect = (float)w / h;
                    if (s.gear == "full") _stage.Gear.Dress(); else _stage.Gear.Wear(s.gear is "none" or "" ? Array.Empty<string>() : s.gear.Split(','));
                    LODGroup lods = _stage.GetComponent<LODGroup>();
                    lods.ForceLOD(s.lod);
                    Vector3 at = _stage.transform.position;
                    if (!float.IsNaN(s.x)) at.x = s.x;
                    if (!float.IsNaN(s.z)) at.z = s.z;
                    if (_stage.Eye.Close) _stage.Eye.Toggle(0); // the scene before may have ended in the close view
                    _stage.Place(at, float.IsNaN(s.heroYaw) ? _stage.transform.eulerAngles.y : s.heroYaw);
                    _stage.Face.Lid = s.lids;
                    List(s.list, w, h);
                    IEnumerable<bool> work = s.kind is "play" or "time" ? Play(s, rt, read) : Hold(s, rt, read);
                    var back = new List<Action>();
                    foreach (string line in s.tweak) Tweak(line, back);
                    foreach (bool _ in work) yield return true;
                    foreach (Action undo in back) undo();
                    lods.ForceLOD(-1);
                    _lens.targetTexture = null;
                    UnityEngine.Object.Destroy(rt);
                    UnityEngine.Object.Destroy(read);
                    Debug.Log("[HeroStage] shot " + s.name + " done at " + (_clock.ElapsedMilliseconds / 1000f).ToString("0.0") + " s; zones: " + string.Join(",", _stage.Gear.Visible));
                }
            }

            private static void Tweak(string line, List<Action> back)
            {
                if (line[0] is '@' or '!' or '~' or '#') { Set(line, back); return; }
                string[] w = line.Split(' ', StringSplitOptions.RemoveEmptyEntries);
                float[] v = w.Skip(2).Select(q => float.Parse(q, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
                Material[] all = UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include, FindObjectsSortMode.None).SelectMany(r => r.sharedMaterials).Where(m => m != null && m.name.Replace(" (Instance)", "") == w[0]).Distinct().ToArray();
                if (all.Length == 0) Debug.LogWarning("[HeroStage] no material " + w[0]);
                foreach (Material m in all)
                {
                    if (!m.HasProperty(w[1])) { Debug.LogWarning("[HeroStage] " + w[0] + " has no " + w[1]); continue; }
                    if (v.Length == 1) { float was = m.GetFloat(w[1]); back.Add(() => m.SetFloat(w[1], was)); m.SetFloat(w[1], v[0]); }
                    else { Vector4 was = m.GetVector(w[1]); back.Add(() => m.SetVector(w[1], was)); m.SetVector(w[1], new Vector4(v[0], v[1], v.Length > 2 ? v[2] : 0, v.Length > 3 ? v[3] : 1)); }
                }
            }

            private static void Set(string line, List<Action> back)
            {
                List<string> w = line[1..].Split(' ', StringSplitOptions.RemoveEmptyEntries).ToList();
                float[] v = w.SkipWhile(q => !float.TryParse(q, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out _)).Select(q => float.Parse(q, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
                w.RemoveRange(w.Count - v.Length, v.Length);
                const System.Reflection.BindingFlags all = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic;
                if (line[0] == '@')
                {
                    VolumeProfile p = UnityEngine.Object.FindFirstObjectByType<Volume>().profile; // a copy that lives as long as the play mode
                    VolumeComponent c = p.components.First(q => q.GetType().Name == w[0]);
                    object field = c.GetType().GetField(w[1], all).GetValue(c);
                    if (field is VolumeParameter<float> f) { float was = f.value; f.Override(v[0]); back.Add(() => f.value = was); }
                    else if (field is VolumeParameter<Color> k) { Color was = k.value; k.Override(new Color(v[0], v[1], v[2])); back.Add(() => k.value = was); }
                    else if (field is VolumeParameter<TonemappingMode> t) { TonemappingMode was = t.value; t.Override((TonemappingMode)(int)v[0]); back.Add(() => t.value = was); }
                    return;
                }
                if (line[0] == '#' && w[0] == "mirror") // height of the slab of air in which things mirror, rough 0 or 1, times as bright
                {
                    PlanarReflectionProbe q = UnityEngine.Object.FindFirstObjectByType<PlanarReflectionProbe>();
                    (Vector3 box, bool rough, float times) = (q.influenceVolume.boxSize, q.settingsRaw.roughReflections, q.multiplier);
                    back.Add(() => { q.influenceVolume.boxSize = box; q.settingsRaw.roughReflections = rough; q.multiplier = times; });
                    q.influenceVolume.boxSize = new Vector3(box.x, v[0], box.z);
                    q.settingsRaw.roughReflections = v[1] > 0;
                    q.multiplier = v[2];
                    return;
                }
                if (line[0] == '#')
                {
                    object springs = typeof(Stage).GetField("_springs", all).GetValue(UnityEngine.Object.FindFirstObjectByType<Stage>());
                    if (w[0] == "print") { back.Add(() => Debug.Log("[HeroStage] hanging\n" + ((HeroSprings)springs).Report(UnityEngine.Object.FindFirstObjectByType<Stage>().transform))); return; }
                    if (w[0] == "wind") ((HeroSprings)springs).Wind = new Vector3(v[0], v[1], v[2]);
                    else if (w[0] == "links") ((System.Collections.IList)springs.GetType().GetField("_links", all).GetValue(springs)).Clear();
                    else foreach (object c in (System.Collections.IEnumerable)springs.GetType().GetField("_chains", all).GetValue(springs))
                        foreach (object j in (Array)c.GetType().GetField("Joints").GetValue(c))
                            foreach (string f in w[0] == "legs" ? new[] { "Clear", "Keep", "KeepMid" } : new[] { "Keep", "KeepMid" }) Array.Clear((float[])j.GetType().GetField(f).GetValue(j), 0, 5);
                    return; // stays for the pictures after it
                }
                if (line[0] == '~')
                {
                    MonoBehaviour rim = new MonoBehaviour[] { UnityEngine.Object.FindFirstObjectByType<HeroRim>(), UnityEngine.Object.FindFirstObjectByType<HeroFar>(), UnityEngine.Object.FindFirstObjectByType<HeroIris>(), UnityEngine.Object.FindFirstObjectByType<HeroWeather>() }.First(q => q.GetType().GetField(w[0], all) != null);
                    System.Reflection.FieldInfo f = rim.GetType().GetField(w[0], all);
                    object was = f.GetValue(rim);
                    f.SetValue(rim, v.Length == 3 ? new Vector3(v[0], v[1], v[2]) : v.Length == 2 ? new Vector2(v[0], v[1]) : v[0]);
                    back.Add(() => f.SetValue(rim, was));
                    return;
                }
                string name = string.Join(" ", w.Take(w.Count - 1));
                foreach (Light l in UnityEngine.Object.FindObjectsByType<Light>(FindObjectsInactive.Include, FindObjectsSortMode.None).Where(q => q.name == name))
                {
                    (float intensity, float kelvin, float range, Color color, bool heat) = (l.intensity, l.colorTemperature, l.range, l.color, l.useColorTemperature);
                    back.Add(() => (l.intensity, l.colorTemperature, l.range, l.color, l.useColorTemperature) = (intensity, kelvin, range, color, heat));
                    if (w[^1] == "kelvin") l.colorTemperature = v[0];
                    else if (w[^1] == "times") l.intensity *= v[0];
                    else if (w[^1] == "range") l.range = v[0];
                    else l.color = new Color(v[0], v[1], v[2]);
                }
            }

            // The key list is drawn by the interface, not by the camera: it gets a picture of its own that Save lays over.
            private void List(bool on, int w, int h)
            {
                UIDocument d = _stage.GetComponent<UIDocument>();
                if (_panel == null) d.panelSettings = _panel = UnityEngine.Object.Instantiate(d.panelSettings);
                if (_list != null) { _panel.targetTexture = null; UnityEngine.Object.Destroy(_list); UnityEngine.Object.Destroy(_listRead); _list = null; }
                if (!on) return;
                _list = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { name = "Key list" };
                _listRead = new Texture2D(w, h, TextureFormat.RGBA32, false);
                _panel.clearColor = true;
                _panel.colorClearValue = Color.clear;
                _panel.targetTexture = _list;
                _stage.GetComponent<HeroKeys>().Show();
            }

            // Stills and turntables: the clip is held, the hanging things settle, the picture settles too.
            private IEnumerable<bool> Hold(Shot s, RenderTexture rt, Texture2D read)
            {
                int total = s.kind == "turn" ? Mathf.Max(2, s.frames) : 1;
                HeroShade shade = UnityEngine.Object.FindFirstObjectByType<HeroShade>();
                for (int i = 0; i < s.settle; i++)
                {
                    Aim(s, 0);
                    _stage.Pose(s.clip, s.time, _lens.transform.position, s.look);
                    yield return true;
                }
                // A turntable stands still for a moment at every angle, or the ground behind her smears.
                int stand = total == 1 ? 1 : total >= 60 ? 4 : s.spin ? 48 : 12;
                if (total > 1) Time.captureDeltaTime = 1f / 24 / stand;
                float heading = _stage.transform.eulerAngles.y;
                for (int f = 0; f < total; f++)
                {
                    for (int k = 0; k < stand; k++)
                    {
                        if (s.spin) _stage.transform.rotation = Quaternion.Euler(0, heading - 360f * (f - 1 + (k + 1f) / stand) / total, 0);
                        if (s.spin) Aim(s, 0, heading); else Aim(s, 360f * f / total);
                        _stage.Pose(s.clip, s.time, _lens.transform.position, s.look);
                        if (total == 1 && shade != null) shade.Still();
                        yield return true; // the player has drawn it; a second picture in the same frame would comb the edges of a skinned body
                    }
                    Save(rt, read, total == 1 ? s.name : s.name + "/" + f.ToString("0000"));
                }
                Time.captureDeltaTime = 1f / 60;
            }

            private void Aim(Shot s, float round, float heading = float.NaN)
            {
                if (s.camera == "game") { _lens.fieldOfView = 30; _stage.Eye.enabled = true; _stage.Eye.Begin(_stage.transform.position); if (s.distance > 10) _lens.transform.position = _stage.transform.position + Vector3.up - _lens.transform.forward * s.distance; return; }
                Vector3 to = float.TryParse(s.target, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out float high)
                    ? _stage.transform.position + Vector3.up * high : _stage.Bone(s.target).position;
                // yaw 0 looks into her face; positive turns the camera to her left side
                Quaternion q = Quaternion.Euler(s.pitch, (float.IsNaN(heading) ? _stage.transform.eulerAngles.y : heading) + 180 - s.yaw - round, 0);
                to += q * new Vector3(s.side, s.up, 0);
                _lens.transform.SetPositionAndRotation(to - q * Vector3.forward * s.distance, q);
                _lens.fieldOfView = s.fov;
                _lens.nearClipPlane = 0.03f;
            }

            // A scene played by hand: virtual keyboard and mouse, the stage runs as for a player.
            private IEnumerable<bool> Play(Shot s, RenderTexture rt, Texture2D read)
            {
                InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
                InputSystem.settings.editorInputBehaviorInPlayMode = InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
                _keys ??= InputSystem.AddDevice<Keyboard>("Test keyboard");
                _mouse ??= InputSystem.AddDevice<Mouse>("Test mouse");
                float step = s.step > 0 ? s.step : 1f / 60;
                Time.captureDeltaTime = step;
                _stage.Manual = false;
                Vector2 aim = new(0.5f, 0.5f);
                string[] watched = { "LeftToes", "RightToes", "LeftFoot", "RightFoot", "Coat_B_4", "Coat_L_4", "Folio_2", "LeftLowerLeg", "RightLowerLeg", "LeftUpperLeg", "RightUpperLeg", "Hips" };
                var log = new List<string> { "frame;time;x;z;yaw;speed;action;phase;gear;list;grabbed;heldL;heldR;borneL;borneR;" + string.Join(";", watched.Select(b => b + "_x;" + b + "_y;" + b + "_z")) };
                int seen = 0, saved = 0;
                bool timed = s.kind == "time";
                var took = new List<double>();
                var one = new Texture2D(1, 1, TextureFormat.RGB24, false);
                PlanarReflectionProbe mirror = UnityEngine.Object.FindFirstObjectByType<PlanarReflectionProbe>();
                // The player renders the camera itself, once for each frame, as in the game. A second picture in the same frame,
                // or none from the player, spoils the motion vectors of a skinned body.
                if (timed) mirror.enabled = !s.noMirror;
                Action whole = s.camera == "beside" ? Beside(s) : null;
                var watch = System.Diagnostics.Stopwatch.StartNew();
                for (int f = 0; f * step < s.seconds; f++)
                {
                    float t = f * step;
                    Press[] now = s.keys.Where(k => t >= k.at && t < Mathf.Max(k.until, k.at + step * 0.99f)).ToArray();
                    var state = new KeyboardState();
                    MouseState m = default;
                    foreach (Press k in now)
                    {
                        if (k.key == "aim") aim = new Vector2(k.x, k.y);
                        else if (k.key == "drag") m.delta = new Vector2(k.x, k.y);
                        else if (k.key == "wheel") m.scroll = new Vector2(0, k.y);
                        else if (k.key == "mouse") m = m.WithButton(MouseButton.Left);
                        else if (k.key == "right") m = m.WithButton(MouseButton.Right);
                        else if (_keys.TryGetChildControl(k.key) is UnityEngine.InputSystem.Controls.KeyControl c) state.Press(c.keyCode);
                        else Debug.LogWarning("[HeroStage] no key " + k.key);
                    }
                    m.position = new Vector2(aim.x * Screen.width, aim.y * Screen.height);
                    InputSystem.QueueStateEvent(_keys, state);
                    InputSystem.QueueStateEvent(_mouse, m);
                    yield return true;
                    Vector3 p = _stage.transform.position;
                    log.Add(string.Join(";", f, t.ToString("0.000"), p.x.ToString("0.000"), p.z.ToString("0.000"), _stage.transform.eulerAngles.y.ToString("0.0"), _stage.Mover.Speed.ToString("0.00"), _stage.Clips.Action ?? "-", _stage.Clips.Phase.ToString("0.00"), string.Join(",", _stage.Gear.Worn.Values), _stage.ShowKeys ? 1 : 0, _stage.Grabbed ? 1 : 0, _stage.Feet.Held.x.ToString("0.000"), _stage.Feet.Held.y.ToString("0.000"), _stage.Feet.Borne.x.ToString("0.00"), _stage.Feet.Borne.y.ToString("0.00"), string.Join(";", watched.Select(b => _stage.Bone(b)).Select(b => b == null ? "0;0;0" : b.position.x.ToString("0.0000") + ";" + b.position.y.ToString("0.0000") + ";" + b.position.z.ToString("0.0000")))));
                    for (; seen < _stage.Log.Count; seen++) log.Add("event;" + t.ToString("0.000") + ";" + _stage.Log[seen]);
                    if (timed)
                    {
                        // a whole turn of the player, processor and graphics card one after the other: the picture is done when a point of it can be read
                        RenderTexture.active = rt;
                        one.ReadPixels(new Rect(0, 0, 1, 1), 0, 0, false);
                        RenderTexture.active = null;
                        if (f > 60) took.Add(watch.Elapsed.TotalMilliseconds);
                        watch.Restart();
                        continue;
                    }
                    if (f % Mathf.Max(1, s.every) == 0) Save(rt, read, s.name + "/" + (saved++).ToString("0000"));
                }
                UnityEngine.Object.Destroy(one);
                whole?.Invoke();
                if (timed)
                {
                    mirror.enabled = true;
                    took.Sort();
                    _stage.Manual = true;
                    var own = System.Diagnostics.Stopwatch.StartNew();
                    for (int i = 0; i < 300; i++) _stage.Tick(default, 1f / 60);
                    string line = s.name + ": " + rt.width + "x" + rt.height + ", " + took.Count + " pictures, middle " + took[took.Count / 2].ToString("0.00") + " ms, best tenth " + took[took.Count / 10].ToString("0.00") + ", worst tenth " + took[took.Count * 9 / 10].ToString("0.00") + "; her scripts " + (own.Elapsed.TotalMilliseconds / 300).ToString("0.000") + " ms a frame; " + SystemInfo.graphicsDeviceName;
                    Debug.Log("[HeroStage] time " + line);
                    File.AppendAllText(_job.output + "/time.txt", line + "\n");
                }
                InputSystem.QueueStateEvent(_keys, new KeyboardState());
                yield return true;
                _stage.Manual = true;
                Time.captureDeltaTime = 1f / 60;
                File.WriteAllLines(_job.output + "/" + s.name + ".csv", log);
            }

            // Lends the picture another camera place while it is drawn; the stage itself keeps the one of the game, by which the keys go.
            private Action Beside(Shot s)
            {
                float heading = _stage.transform.eulerAngles.y;
                HeroRim rim = UnityEngine.Object.FindFirstObjectByType<HeroRim>();
                HeroFar far = UnityEngine.Object.FindFirstObjectByType<HeroFar>();
                HeroIris iris = UnityEngine.Object.FindFirstObjectByType<HeroIris>();
                Vector3 at = default;
                Quaternion turn = default;
                float fov = 0, near = 0;
                void Before(ScriptableRenderContext _, List<Camera> all)
                {
                    if (!all.Contains(_lens)) return;
                    (at, turn, fov, near) = (_lens.transform.position, _lens.transform.rotation, _lens.fieldOfView, _lens.nearClipPlane);
                    Aim(s, 0, heading);
                    if (rim != null) rim.Follow();
                    if (far != null) far.Follow();
                    if (iris != null) iris.Follow();
                }
                void After(ScriptableRenderContext _, List<Camera> all)
                {
                    if (!all.Contains(_lens)) return;
                    _lens.transform.SetPositionAndRotation(at, turn);
                    (_lens.fieldOfView, _lens.nearClipPlane) = (fov, near);
                }
                RenderPipelineManager.beginContextRendering += Before;
                RenderPipelineManager.endContextRendering += After;
                return () => { RenderPipelineManager.beginContextRendering -= Before; RenderPipelineManager.endContextRendering -= After; };
            }

            private void Over(Texture2D read)
            {
                RenderTexture old = RenderTexture.active;
                RenderTexture.active = _list;
                _listRead.ReadPixels(new Rect(0, 0, _list.width, _list.height), 0, 0, false);
                RenderTexture.active = old;
                Color32[] a = read.GetPixels32(), b = _listRead.GetPixels32();
                for (int i = 0; i < a.Length; i++)
                {
                    int rest = 255 - b[i].a;
                    a[i] = new Color32((byte)Mathf.Min(255, b[i].r + a[i].r * rest / 255), (byte)Mathf.Min(255, b[i].g + a[i].g * rest / 255), (byte)Mathf.Min(255, b[i].b + a[i].b * rest / 255), 255);
                }
                read.SetPixels32(a);
            }

            private void Save(RenderTexture rt, Texture2D read, string name)
            {
                RenderTexture old = RenderTexture.active;
                RenderTexture.active = rt;
                read.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0, false);
                RenderTexture.active = old;
                if (_list != null) Over(read);
                bool jpg = _job.format == "jpg";
                string path = _job.output + "/" + name + (jpg ? ".jpg" : ".png");
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                File.WriteAllBytes(path, jpg ? read.EncodeToJPG(93) : read.EncodeToPNG());
            }
        }
    }
}
