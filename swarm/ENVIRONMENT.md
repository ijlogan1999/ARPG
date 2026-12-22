# Environment

## Cloud container (where the swarm runs)
- OS: Linux (Ubuntu 24.04), 4 cores, 15 GB RAM, no GPU.
- git 2.x, git-lfs (installed), Python 3.13, .NET SDK 8.0.134 (`/usr/bin/dotnet`, from apt).
- Unity: **not available** (no Linux editor licence/activation possible headless; Unity download hosts not allowed).
- Blender: **5.3.1 as a Python module** (`/opt/bpyenv/bin/python`, `import bpy`) from PyPI. download.blender.org is blocked, but bpy runs headless: modelling, rigging, animation, FBX export, Cycles CPU renders. Re-create with `python3 -m venv /opt/bpyenv && /opt/bpyenv/bin/pip install bpy`.
- Network: GitHub, NuGet, PyPI reachable; Poly Haven / ambientCG not yet tested.

## Ian's PC (CustomPC, Windows) — target for all Unity/Blender work
- Repo: `C:\Users\ijlog\Documents\ARPG` (outside OneDrive).
- Unity **6000.3.29f1**: `C:\Program Files\Unity\Hub\Editor\6000.3.29f1\Editor\Unity.exe`. Batch mode works with the existing licence.
- Blender **5.3.1**: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (runs headless). Blender 4.5 is also installed, but starting it from the shell gives "Permission denied"; use 5.3.
- .NET SDK 9.0.321 and 11.0.101; git-lfs 3.6.1.
- Batch entry points (always with `-batchmode -projectPath <repo> -logFile Logs/<name>.log`; only one Unity may have the project open):
  - `-executeMethod DrownedStar.Editor.ProjectSetup.Apply -quit`: project, HDRP and input settings
  - `-executeMethod DrownedStar.Editor.Art.ArtPipeline.BuildAll -quit`: materials, avatars, LODs, prefabs from the manifests
  - `-executeMethod DrownedStar.Editor.Art.ArtPreview.Render -quit`: preview PNGs in `Logs/previews` (not with `-nographics`)
  - `-executeMethod DrownedStar.Editor.Levels.GreyboxBuilder.Build -quit`: grey-box scene
  - `-runTests -testPlatform EditMode|PlayMode -testResults Logs/<name>.xml` (no `-quit`)
- The log always contains three `[Licensing::…]` error lines, also in successful runs.
