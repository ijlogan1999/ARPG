# Environment

## Cloud container (where the swarm runs)
- OS: Linux (Ubuntu 24.04), 4 cores, 15 GB RAM, no GPU.
- git 2.x, git-lfs (installed), Python 3.13, .NET SDK 8.0.134 (`/usr/bin/dotnet`, from apt).
- Unity: **not available** (no Linux editor licence/activation possible headless; Unity download hosts not allowed).
- Blender: **5.3.1 as a Python module** (`/opt/bpyenv/bin/python`, `import bpy`) from PyPI. download.blender.org is blocked, but bpy runs headless: modelling, rigging, animation, FBX export, Cycles CPU renders. Re-create with `python3 -m venv /opt/bpyenv && /opt/bpyenv/bin/pip install bpy`.
- Network: GitHub, NuGet, PyPI reachable; Poly Haven / ambientCG not yet tested.

## Ian's PC (CustomPC, Windows) — target for all Unity/Blender work
- To be filled in by the first Remote Control session (see HUMAN_TODO.md): Unity Hub path, editor path (`C:\Program Files\Unity\Hub\Editor\6000.3.x\Editor\Unity.exe`), Blender path, git/git-lfs versions.
