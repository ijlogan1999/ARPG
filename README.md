# Project Drowned Star

A single-player isometric action RPG set on the New England coast in 1928. This is a playable version of Act I with three
classes: the Occult Scholar, the Gunfighter and the Zealot. The name is a working title.

## Play

**Windows version:** start `Builds/Windows/ProjectDrownedStar.exe`. The first start takes about ten seconds. The folder is made
on your own PC and is not part of the repository (see "Make the Windows version").

**In Unity:** open the project with Unity 6000.3.29f1, open `Assets/Scenes/MainMenu` and press Play.

## Controls

All of these can be changed in Settings, except Ctrl + H.

| Key | What it does |
|---|---|
| W A S D or arrow keys | Move |
| Mouse | Aim |
| Mouse wheel | Zoom |
| Space | Dodge roll |
| Left click, right click, Q, E, R, F | The six skills ("Rites") |
| T | Class action |
| 1, 2 | Drink a tonic |
| G | Talk, open, pick up |
| Left Alt (hold) | Show item names |
| I | Inventory |
| C | Character sheet |
| K | Rites |
| P | Constellation (passive points) |
| J | Journal |
| Tab or M | Map |
| + and - | Minimap zoom |
| L | Combat log |
| F12 | Save a screenshot |
| Ctrl + H | Hide or show the display |
| Esc | Pause, back |

The game saves by itself. Characters and settings are in
`%USERPROFILE%\AppData\LocalLow\Drowned Star\Project Drowned Star\Saves`,
screenshots in the `Screenshots` folder beside it.

**The start:** a new game begins in the Miskatonic Museum. You have no weapon at first and no magic until you touch the glowing
stone in the research room. After that the museum is your home base, with a shop, a stash and a waystone.

**Tips:** shoot or punch a rat nest twice to close it; the rats still inside stay there. A coloured edge marks a dangerous
monster: blue is magic, gold is rare, green is unique.

## Known problems

See [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

## Work on it

| Folder | Contents |
|---|---|
| `Assets/Data` | All rules and numbers (JSON) |
| `Assets/Scripts/Core` | Game rules without Unity |
| `Assets/Scripts/Game` | The Unity part |
| `tools` | Data checks, Blender and sound generators |
| `design` | Design documents |
| `swarm` | Status and decisions |

Check the data and the rules:

```
python tools/validate_data.py
dotnet test DrownedStar.sln
```

### Make the Windows version

In Unity choose **Drowned Star > Build > Windows**. The result is in `Builds/Windows`.

To let a finished build check itself, start it with `-tour <folder>`. It visits every area, writes errors and frame rates to
`tour.txt` with pictures, and closes. It does not touch your saves.
