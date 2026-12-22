# Final report: Project Drowned Star, Act I

## What is there
- **A playable Act I**, from the front door of the Miskatonic Museum to the escape from the Star-Cistern: 9 areas, 10 quests,
  5 bosses, a home base and a town with shops and a shared stash, saving, menus, a map and a goal arrow.
- **An opening from Ian's idea**: a ruined museum, a weapon from a dying watchman, and a glowing stone that turns the building
  back to normal and gives the first magic. Some of its skeletons are alive, and a great one guards the stone.
- **Three classes** that play differently: Occult Scholar (Sanity and Marginalia), Gunfighter (six rounds and reloading) and Zealot
  (fists and Fervour), with 27 Rites, 10 Glyphs and a passive tree.
- **21 kinds of enemies** with magic, rare and unique versions, rat nests that can be closed, and ground hazards.
- **Items**: random magic and rare items, 12 uniques, crafting, shops.
- **A Windows version** that checks itself with a tour through every area.
- **Rules apart from Unity**: all numbers are JSON files in `Assets/Data`, checked by a validator.

## How it was checked
- Automated tests of the rules and of the game in Unity.
- A bot that plays with real key and mouse input. It won 44 of 45 boss fights (3 rounds with each class; magic gear, except in the
  museum):

| Boss | Level | Won | Scholar | Gunfighter | Zealot |
|---|---|---|---|---|---|
| The Unclassified (weapon only) | 2 | 9 of 9 | 63-69 s | 64-68 s | 41-42 s |
| Wreck-Captain | 7 | 9 of 9 | 36-39 s | 31-37 s | 17-24 s |
| Orchard-Father | 9 | 9 of 9 | 113-137 s | 87-102 s | 43-50 s |
| Lantern-Deacon | 11 | 9 of 9 | 151-159 s | 105-119 s | 70-104 s |
| Tide-Bishop | 14 | 8 of 9 | 165-167 s | 170-187 s (1 loss) | 113-120 s |

- Ian played the early areas and changed the game with that: moving between shots, classes that feel different, the arms, the goal
  arrow, fuller areas, fewer rats.

## What stands in for final work
- All models, animations and sounds are made by scripts. There are no recorded voices.
- The text uses Unity's default font.

## What is not known
- Nobody has played the whole act from start to end by hand.
- Nobody has listened to the sounds.
- It was measured on one fast PC only.

The full list is in `KNOWN_ISSUES.md`.

## Suggested next steps
1. A full play-through by a person, then a balance pass from it (the last boss first).
2. A listening pass, then the planned fonts.
3. Better character models and animations. This would change the look the most.
4. After that: Act II, more classes, voices, an endgame.
