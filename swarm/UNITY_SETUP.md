# Unity setup — Project Drowned Star

Target: **Unity 6.3 LTS (6000.3.x)** with **HDRP** (D90). Done once on Ian's PC (see HUMAN_TODO §1), then by agents in batch mode.

## 1. Create / open the project
- Open the repo root (the folder that contains `Assets/`) as a Unity project from Unity Hub. Use the **HDRP** template only if starting from an empty folder; with this repo, open it and add packages below.
- Keep the clone folder name **not** `DrownedStar` (e.g. `C:\Dev\arpg`): Unity writes `<folder>.sln` at the root and must not overwrite our `DrownedStar.sln`.
- Commit the `.meta` files Unity generates for every asset and folder (they hold GUIDs). Never commit `Library/`, `Temp/`, `Logs/`, `UserSettings/` (already in `.gitignore`).
- Project Settings → Player → Other: **Api Compatibility Level = .NET Standard 2.1**, **Scripting Backend = IL2CPP** for the Windows build, Active Input Handling = **Input System Package (New)**.
- Project Settings → Editor: Asset Serialization = **Force Text**, Version Control = **Visible Meta Files**.

## 2. Packages (Window → Package Manager → Unity Registry, or `Packages/manifest.json`)
Install the version Package Manager marks as released/recommended for 6000.3; the ids are what matters.

| Package | Id | Why |
|---|---|---|
| High Definition RP | `com.unity.render-pipelines.high-definition` | Realistic lighting (D90). Run the HDRP Wizard → Fix All afterwards. |
| Input System | `com.unity.inputsystem` | WASD + mouse, rebinding; keybinds.json uses Input System control paths. |
| Cinemachine | `com.unity.cinemachine` | Isometric follow camera (MECHANICS 7). Cinemachine 3.x API. |
| AI Navigation | `com.unity.ai.navigation` | NavMesh surfaces/agents for enemies. |
| Visual Effect Graph | `com.unity.visualeffectgraph` | Spell/impact/Eldritch VFX. |
| Shader Graph | `com.unity.shadergraph` | The Hue shader, water, distortion. (Comes with HDRP; listed for clarity.) |
| Animation Rigging | `com.unity.animation.rigging` | Aim and foot IK. |
| Newtonsoft Json | `com.unity.nuget.newtonsoft-json` | **Required by `DrownedStar.Core`** (data loader, saves). Provides `Newtonsoft.Json.dll` (13.x), which the Core asmdef references via `precompiledReferences`. Add by name: Package Manager → + → *Add package by name…* → `com.unity.nuget.newtonsoft-json`. |
| Test Framework | `com.unity.test-framework` | EditMode/PlayMode tests (QA). |
| UI Toolkit | built in | UXML/USS UI (D80). Nothing to install. |

## 3. Assemblies
- `Assets/Scripts/Core/DrownedStar.Core.asmdef` — engine-free game rules. `noEngineReferences: true`, `overrideReferences: true`, `precompiledReferences: ["Newtonsoft.Json.dll"]`, auto-referenced. If Unity reports *"Newtonsoft.Json.dll could not be found"*, the Newtonsoft package is missing.
- `Assets/Scripts/Game/` (to be created by the Unity-side Tech Lead pass) — `DrownedStar.Game.asmdef` referencing `DrownedStar.Core`, Unity.InputSystem, Unity.Cinemachine, Unity.AI.Navigation, HDRP runtime. MonoBehaviour adapters only (see docs/ARCHITECTURE.md).
- `Assets/Scripts/Editor/` — `DrownedStar.Editor.asmdef` (Editor platform only): data import menu, batch-mode build and scene scripts.
- `Assets/Tests/EditMode`, `Assets/Tests/PlayMode` — Unity test assemblies. Pure Core tests stay in `tests/` (xUnit, `dotnet test`) and run in the cloud.
- `Assets/link.xml` preserves `DrownedStar.Core` from IL2CPP stripping (Newtonsoft uses reflection).

## 4. Data at runtime
- `GameDatabase.LoadFromDirectory(Application.dataPath + "/Data")` works in the Editor.
- For players builds, either copy `Assets/Data` to `StreamingAssets/Data` in a build pre-process step and use `LoadFromDirectory(Application.streamingAssetsPath + "/Data")`, or feed `TextAsset.text` values into `GameDatabase.LoadFromSources(...)` with paths like `rites.json` and `dialogue/intro_arrival.json`. Do not ship `_schemas/`.
- A `DataLoadException` lists every problem; log `ex.Message` with `Debug.LogError` and stop boot.

## 5. Build output path
`build/` (lower case) holds the cloud csproj, and Windows treats `Build/` and `build/` as the same folder. The master prompt's `Build/ProjectDrownedStar.exe` therefore lands next to `build/DrownedStar.Core.csproj`. `.gitignore` ignores everything in that folder except the csproj, so this works; Build & Release may prefer `Builds/Windows/ProjectDrownedStar.exe` to keep them apart.

## 6. Batch mode (for agents)
```
"C:\Program Files\Unity\Hub\Editor\6000.3.x\Editor\Unity.exe" -batchmode -nographics -projectPath C:\Dev\arpg -executeMethod <Class.Method> -quit -logFile C:\Dev\arpg\Logs\batch.log
"…\Unity.exe" -batchmode -projectPath C:\Dev\arpg -runTests -testPlatform EditMode -testResults C:\Dev\arpg\Logs\editmode.xml
```
Read the log after every run; a compile error in any asmdef fails the whole import.
