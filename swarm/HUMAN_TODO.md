# Human TODO (Ian)

Things only you can do. Everything else keeps moving without them.

## 1. Install the toolchain on your Windows PC (needed for every Unity/Blender step)
1. Install **Unity Hub** from https://unity.com/download and sign in (a free Personal licence is fine).
2. In Unity Hub → Installs → Install Editor → pick **Unity 6.3 LTS** (6000.3.x). Tick these modules:
   - **Windows Build Support (IL2CPP)**
   - **Microsoft Visual Studio Community** (if you don't already have VS 2022 with the "Game development with Unity" workload; IL2CPP needs the C++ tools)
3. Install **Blender 4.5 LTS** from https://www.blender.org/download/ (default path is fine).
4. Install **Git for Windows** from https://git-scm.com/download/win (includes Git LFS). Then in a terminal run `git lfs install`.
5. Clone the repo somewhere *outside* OneDrive (OneDrive sync fights Unity's Library folder), for example:
   `git clone https://github.com/ijlogan1999/arpg C:\Dev\arpg`
6. Tell me the folder path in the thread. I'll ask for Remote Control on that folder and take it from there (Unity batch mode, Blender headless, builds).

## 2. Optional: better animations later
Not needed yet. If self-made animations look poor, I'll add exact Mixamo download steps here.
