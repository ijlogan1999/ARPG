# Decisions log

One line per non-obvious choice, with the reason. Newest at the bottom.

## Process
- D01 Merged roles for the design wave into 7 agents (Lore; Mechanics; Classes+Constellation; Skills; Items; Enemies+Levels; Art+UI+Audio). Fewer hand-offs, same coverage.
- D02 Wrote design/CANON.md before the design wave to fix zone ids, boss, class ids and terms so parallel agents agree.
- D03 Cloud container has no Unity and download.blender.org is blocked. Engine-free systems are built as a plain C# library (`Core/`, netstandard2.1, C# 9) with xUnit tests runnable in the cloud; Unity work moves to Ian's Windows PC. Unity consumes the same source via an asmdef.
- D04 Git repo: github.com/ijlogan1999/arpg, branch main.

## Controls
- D10 WASD moves, so skill keys are LMB, RMB, Q, E, R, F (6 Rite slots). Class signature action moves to T. All rebindable. (Prompt said Q/W/E/R; W conflicts with WASD.)
- D11 Gamepad support deferred (nice-to-have per prompt).

## Mechanics
- D20 No player accuracy; player hits always land. Enemy attacks roll against player Evasion with an anti-streak counter.
- D21 Ward (energy-shield layer) kept for INT gear; Items has Ward bases.
- D22 No stamina; dodge uses a 0.5 s cooldown.
- D23 Act I death costs 0% XP (tutorial act); table 0/5/10% per act for later.
- D24 Block exists (shields and passives), cap 50%.
- D25 Sanity tonic is "Laudanum" (period-accurate; Items' Laudanum base).
- D26 Breakdown kept at 3 s with no control, but enemies deal 50% less damage to the player during it, so it is a scare rather than a death sentence.
- D27 Unseen enemies don't fade while in combat with the player; they fade only after 5 s out of combat with sanity above their threshold. Prevents losing loot mid-kill.
- D28 Attribute growth per level is +3 primary / +1 others (Classes owns it), overriding Mechanics' 2/0.5 suggestion.
- D29 Sanity-state loot rarity bonus accepted: Unsettled +5%, Fractured +15%, Mad +30% item rarity.
- D30 Freeze and shock are player-inflicted only in Act I; enemy-side variants come with later acts. Keeps Act I enemy kit readable.

## Skills
- D40 Rite level equals character level (cap 20), plus gear bonuses; Rites gain no XP. Simpler saves and UI.
- D41 Rites are class-locked; Glyphs are shared. No gear sockets: 6 Rite slots, 3 Glyph sockets each, all open from level 1.
- D42 The hub vendor sells every Rite the player's level allows, so no Rite depends on luck.
- D43 Gun Rites draw from the equipped firearm; the Rite chooses which gun model is shown. No weapon-swap system.

## Items
- D50 82 base types; one ground mesh per item class (~22) to save art time.
- D51 Identification kept in light form: only rares and uniques drop unidentified.
- D52 Currency is dollars ($).
- D53 Rifles accepted (5 chambers, 1.4 s reload). Walking canes one-handed only.
- D54 Unique names: Lore's names and flavor merged onto Items' stat blocks (see Assets/Data/uniques.json).

## Classes
- D60 Weapons limited by attribute requirements, not class. Gun reload/chambers apply to everyone; Inscribed Rounds and dodge-reload are Gunfighter-only.
- D61 Respec free in town for this slice.
- D62 Other classes' start nodes can't be taken or passed through.

## Enemies and levels
- D70 Wreck-Captain elite named Skipper Amos Teague.
- D71 Elites tuned for 45–80 s fights (scripted phases), longer than the generic 20–30 s target.
- D72 Main quests grant 15% of a level's XP, side quests 10%.

## UI
- D80 UI Toolkit (text-based UXML/USS) over uGUI.
- D81 Pause on Pause, Settings, Constellation, Rites, Character, Journal, Lore reader, hub dialogue; not on inventory, stash, vendor or map.

## Engine
- D90 Target Unity 6.3 LTS (supported to Dec 2027; 6.0 LTS support ended Oct 2026) with HDRP. Unity's 2026 render-pipeline strategy puts HDRP in maintenance (no new features) and prioritises URP; HDRP still gives the realistic look the vision requires and is supported through 6.x, so we keep it. Gameplay code stays render-pipeline-agnostic so a URP port stays possible.
- D91 .NET 8 SDK (apt) used in the cloud to compile/test `Core/` as netstandard2.1 / C# 9, matching Unity's language level.

## Data normalisation (from design/DATA_NOTES.md, DN01–DN30)
- D100 See design/DATA_NOTES.md for 30 data-level decisions (unique name mapping, loot-table ownership, tonic slots = 2, Tab = map, etc.). Assets/Data/*.json is the source of truth; tools/data_build/ is the one-time builder kept for reference only.

## Core architecture
- D110 Data model classes are generated from Assets/Data/_schemas by tools/codegen/gen_data_models.py; the C# loader enforces shape, enums, ids and references; validate_data.py stays the full check.
- D111 Core uses double for all numbers; RNG is PCG32 with a forked stream per system.
- D112 Sanity threshold bonuses are conditional modifiers switched by sanity_is_<state> conditions.
- D113 Override modifiers: highest priority wins, tie → smaller value (MECHANICS 1.1), not "last wins".
- D114 Enemy physical resistance maps to physical_damage_reduction_pct. Enemy armour and ailment-threshold multipliers default to 1 until the data gains those fields.
- D115 Player base Life comes from classes.json (per class), not constants.player_base.
- D116 Windows build output goes to Builds/Windows/ (not Build/, which collides with build/ on Windows).
