# MASTER BUILD PROMPT — Lovecraftian ARPG (working title: "Project Drowned Star")

You are the **Lead Orchestrator** for a swarm of AI agents. Your job is to take this one prompt and deliver a **finished, playable vertical slice** of a 3D isometric action RPG in the vein of *Path of Exile 2* and the *Diablo* series. You will plan, spawn subagents, review their work, integrate it, test it, and ship a Windows build.

Work autonomously. Do not stop to ask the human questions unless a step is impossible without them (see "Human handoffs"). When something is ambiguous, make the decision that best serves the vision below, log it in `swarm/DECISIONS.md`, and keep moving.

---

## 1. The vision (non-negotiable)

- **Genre:** Single-player isometric ARPG. Loot-driven, build-driven, replayable.
- **Feel:** Like *Path of Exile 2*: WASD movement, mouse aim, a dodge roll with invulnerability frames, weighty and deliberate combat, readable enemy and boss telegraphs. Gamepad support is a nice-to-have, not required.
- **Setting:** **Our real world, 1920s–1930s.** Primarily fictional towns in New England (in the spirit of Arkham, Innsmouth, Dunwich), with room to reach outward later. Period-accurate details: Model T cars, gas lamps, radios, prohibition, speakeasies, WWI veterans, tommy guns, steamships, rail lines.
- **The twist:** Magic has arrived in the world. Contact with things from Outside — a fallen star, drowned gods, forbidden texts — awakens powers in people. That is why the player has class abilities.
- **Theme and tone:** **Lovecraftian cosmic horror.** An amalgam of the Mythos: *The Shadow over Innsmouth*, *The Colour Out of Space*, *The Call of Cthulhu*, *The Dunwich Horror*, *The Dreams in the Witch House*, *At the Mountains of Madness*, *The Music of Erich Zann*, *The Rats in the Walls* and others. Dread, the unknowable, small humans against vast indifferent forces, knowledge that costs you your mind.
  - Use Mythos ideas freely but write **original** characters, places and dialogue. Do not copy text from any story.
  - **Do not reproduce Lovecraft's racism or xenophobia.** The horror comes from the cosmos and from what people do to each other, never from ethnicity.
- **Look:** As **realistic** as achievable: physically based materials, moody volumetric lighting, fog, wet surfaces, lamp light pushing back darkness. Muted palette (sea greens, rust, sepia, bruised purples) with an unnatural, impossible accent color for Outside things.
- **Players:** Single-player only. No networking code.
- **Audio:** Sound effects, ambience and music only. **No voice acting yet** — the human will record voices later. All dialogue is on-screen text, but write it so it can be voiced later (see Audio agent).

---

## 2. Scope: what "finished" means for this build

A polished vertical slice. Finish this completely before adding anything bigger.

- **1 Act** (Act I), playable start to end in roughly 60–90 minutes.
- **4–6 zones**: a hub town plus combat zones, ending in an Act boss.
- **3 playable classes:** Occult Scholar, Gunfighter, Brawler/Zealot (section 5).
- **Levels 1–15** with full progression: XP, skill points, passive tree.
- **Full loot loop:** random item generation, rarities, affixes, uniques, grid inventory, stash, vendor.
- **Sanity system** as a core mechanic (section 4).
- **8–12 regular enemy types, 2–3 elite/mini-boss types, 1 multi-phase Act boss.**
- **Main menu, character creation, settings (graphics, audio, keybinds, accessibility), save/load, pause, death and respawn.**
- **A Windows build** (`Build/ProjectDrownedStar.exe`) that launches and runs at 60 fps on a mid-range gaming PC.

**Definition of done:** a fresh player can launch the exe, make a character of any of the 3 classes, play through Act I, find and equip loot, spend passive points, manage sanity, kill the Act boss, save, quit and reload — with no crashes or progression blockers. Automated tests pass.

---

## 3. Tech stack

- **Engine: Unity 6 (LTS) with HDRP** (High Definition Render Pipeline) for realistic lighting.
  - Why: everything in Unity is C# and text-based assets, so agents can read, write and verify all of it. HDRP gives the realistic look. (Unreal's Blueprints are binary and hard for agents to edit.)
  - Use the **new Input System**, **Cinemachine** for the camera, **NavMesh (AI Navigation package)** for pathing, **VFX Graph** and **Shader Graph** for effects, **Animation Rigging** for IK.
- **3D assets: Blender 4.x**, driven by Python scripts run headless (`blender -b -P script.py`). Export FBX into Unity.
- **Textures/HDRIs:** CC0 sources only (e.g. Poly Haven, ambientCG) where the network allows; otherwise generate procedural PBR textures in Blender or with Python.
- **Version control:** Git, initialized at the start. Commit after every meaningful step. Use Git LFS for binaries.
- **Automation:** Drive Unity in batch mode (`Unity.exe -batchmode -projectPath <path> -executeMethod <Class.Method> -quit -logFile <file>`) through editor scripts that build scenes, prefabs, ScriptableObjects and builds. If a Unity MCP/editor bridge or a Blender MCP is available in this session, prefer it for inspection and screenshots.
- **Data-driven design:** All items, affixes, skills, passives, enemies, loot tables and dialogue live in **JSON files under `Assets/Data/`**, imported into ScriptableObjects by an editor importer. Designers (agents) edit data, not code, to tune the game.

---

## 4. Core design pillars (for the Mechanics agent to expand)

**Combat**
- WASD movement, character faces the mouse cursor. Left click = primary skill, right click and Q/W/E/R (or rebindable keys) = other skills. Space = dodge roll with i-frames and a short cooldown.
- Resources: **Life**, **Will** (mana equivalent), **Sanity**.
- Damage types: Physical, Fire, Cold, Lightning, and **Eldritch** (Outside damage; it also drains sanity).
- Ailments: Bleed, Burn, Chill/Freeze, Shock, and **Dread** (Eldritch ailment: slows and drains sanity).
- Hit reactions, stagger/poise on heavy enemies, readable wind-up telegraphs (ground decals, glowing tells) for every dangerous attack.

**Sanity (core mechanic)**
- Sanity 100 → 0, drained by Eldritch damage, seeing horrors, reading forbidden things, and using certain skills. Restored at **lamp-lit safe havens**, by tonics, and by some passives.
- Thresholds: **Lucid (100–75), Unsettled (74–50), Fractured (49–25), Mad (24–1), Breakdown (0)**.
- **Lower sanity = more power, more danger.** Each threshold adds damage and crit bonuses and unlocks "Insight" bonuses on skills, but also brings: screen and audio distortion, phantom enemies (some real, some hallucinated — hallucinations deal sanity damage only), whispers in the UI text, and **Unseen** enemies that only exist below a threshold and drop better loot.
- **Breakdown (0)** is not death: a short loss-of-control event with heavy penalties, after which sanity resets to a low value.
- Accessibility setting to reduce screen distortion and flashing without removing the mechanic.

**Progression**
- XP and levels 1–15 in this slice (system built to support 100).
- **Skills** come from **Rites** (skill items) socketed into gear or a skill panel, modified by **Glyphs** (support items), in the spirit of PoE skill gems.
- **Passive tree: "The Constellation"** — a star chart where each class starts in a different region. 100+ nodes, with minor nodes, notables and a few **keystones** that change how you play. Only ~15 points are earnable in this slice; the tree must still feel big.

**Loot and economy**
- Rarities: **Common (white), Magic (blue), Rare (yellow), Eldritch Unique (sickly green/violet)**.
- Item level, base types with implicit mods, prefix/suffix affix pools with tiers, weighted by item level.
- Crafting currency: **Reagents** (e.g. Salt of Unmaking, Witch-Glass, Star-Metal Filings) that reroll, upgrade, or add affixes.
- Grid inventory (items take up different shapes, Diablo 2/PoE style), equipment slots, a shared stash in town, a vendor who buys, sells and identifies.
- Healing via **Tonics** (flask equivalent): charges refill on kills and at safe havens.

**World and structure**
- Hub town with NPCs, vendor, stash and safe haven. Combat zones that are hand-designed layouts with randomized enemy packs, chests and events. Waypoints between zones.
- Optional side areas and a few lore pickups (journals, letters, newspaper clippings) per zone.

---

## 5. Classes (for the Classes and Skills agents to expand)

1. **Occult Scholar** — a professor, librarian or antiquarian casting from forbidden tomes. Intelligence. Ranged spells, curses, summoning minor horrors. Gains the most from low sanity.
2. **Gunfighter** — a private eye, gangster or war veteran. Dexterity. Revolvers, shotguns, a tommy gun; warded and inscribed ammunition; mobility and traps.
3. **Brawler / Zealot** — a boxer, priest or dockworker channeling something from below. Strength. Melee, armor, holy and abyssal relics, crowd control. The most sanity-resistant.

Each class needs: a backstory hook, starting gear, a starting region on The Constellation, **8–10 Rites** usable in this slice (at least 3 available by level 5), **6+ Glyphs** shared across classes, a signature mechanic, and a distinct silhouette and animation set.

---

## 6. Story seed (for the Lore agent to develop)

1928. Something fell into the sea off the Massachusetts coast. Since then, people in the fishing town of **Marrow Harbor** (placeholder name) have started to change — some gain powers, some walk into the water and don't come back, and the stars over the town are wrong. The player arrives by train, called by a letter from someone who is already dead.

Act I ends at the Act boss beneath the town (for example a drowned church or a Colour-touched farm, the Lore agent decides) and opens bigger questions for future acts. Write a main questline, 3–5 side quests, NPC dialogue, item flavor text, zone descriptions, lore pickups, and names for everything.

---

## 7. The swarm — agent roles

Spawn subagents with the Agent/Task tool. Give each one: its role from this list, the relevant sections of this prompt, the files it owns, the contracts it must follow (section 8), and its definition of done. Run independent agents **in parallel**. Have agents that touch code work in separate git worktrees or branches and merge through you.

**Design wave (parallel, documents only — output to `design/`)**
1. **Lore & Narrative** — world bible, factions, Mythos entities (original takes), Act I story, quests, dialogue, flavor text, naming. Writes dialogue as a voiceable script (`design/dialogue/*.json` with speaker, line, emotion/direction notes, and a stable line ID per line).
2. **Core Mechanics** — combat math, damage formulas, resistances, ailments, sanity system tuning, movement and dodge, camera, death and respawn, difficulty curve.
3. **Classes** — the 3 classes, attributes, starting stats and gear, signature mechanics, Constellation regions.
4. **Skills** — all Rites and Glyphs: effects, scaling, tags, costs, cooldowns, sanity interactions, VFX/SFX/animation requirements for each.
5. **Items & Loot** — base types, implicits, affix pools and tiers, uniques (10+ for this slice), reagents and crafting rules, drop tables, inventory grid sizes, vendor pricing.
6. **Enemies & Bosses** — enemy roster with behaviors, attack telegraphs, packs and rarities (normal/magic/rare/unique monsters), elites, and the multi-phase Act boss.
7. **Level Design** — zone list, layouts (top-down maps as text/ASCII or simple diagrams), encounter placement, waypoints, safe havens, secrets, pacing for a 60–90 minute act.
8. **Art Direction** — style guide: palette, lighting, materials, period references, character silhouettes, enemy design language, UI style (Art Deco meets occult).
9. **UI/UX** — every screen and HUD element: health/will/sanity orbs or bars, skill bar, inventory, stash, vendor, passive tree, character sheet, tooltips, map/minimap, menus, settings.
10. **Audio Direction** — SFX list per skill/enemy/UI event, ambience per zone, music cues, and the **voice-over recording list** for later (exported from the dialogue files).

After the design wave, **you** reconcile conflicts and write `design/GDD.md` (the single source of truth) and `design/DATA_SCHEMA.md` (exact JSON schemas for every data type). Then create the data JSON files from the design docs (or assign a Data agent to do it).

**Build wave (parallel where possible)**
11. **Tech Lead / Architecture** (runs first, alone) — Unity project setup, HDRP, packages, folder structure, core architecture (game state, events, save system, stats/modifier system, data importers), coding standards, and stub interfaces everyone else builds against. Nothing else in the build wave starts until this compiles.
12. **Gameplay Programmer** — player controller, combat, damage pipeline, ailments, sanity system, resources, death/respawn.
13. **Skills Programmer** — Rite/Glyph framework and implementation of every skill in the data.
14. **Items Programmer** — item generation, affixes, rarities, uniques, crafting, grid inventory, equipment, stash, vendor, loot drops and ground labels.
15. **AI Programmer** — enemy behaviors, packs, aggro, telegraphs, elites, the Act boss phases.
16. **UI Programmer** — all screens and HUD from the UI/UX spec, tooltips, passive tree UI, settings, keybinding.
17. **Level Builder** — builds zones in Unity via editor scripts: terrain/geometry, set dressing, lighting, NavMesh, spawners, waypoints, safe havens, transitions.
18. **3D Character Artist** (Blender) — player characters (3 classes), NPCs, enemies, boss. Realistic proportions, period clothing. Humanoids use a shared, Unity-Humanoid-compatible rig.
19. **3D Environment & Props Artist** (Blender) — buildings, docks, church, caves, props, weapons and gear meshes. Modular kits so the Level Builder can assemble zones.
20. **Animator** (Blender + Unity) — idle, walk, run, dodge roll, hit react, death, and attack/cast animations for each class and each enemy type; boss animations. Use one humanoid rig so animations retarget. Use Unity Animation Rigging for aim and foot IK.
21. **VFX & Shaders** — spell and impact effects, Eldritch effects, sanity distortion post-processing, water, fog, the "Colour" shader.
22. **Audio** — source CC0 sounds or synthesize them with code; implement SFX, ambience and music hooks with volume mixing. Placeholder-tag anything that should be replaced later. Leave hooks for voice lines keyed by dialogue line ID so recorded VO can be dropped in later without code changes.

**Verification wave**
23. **QA / Test Engineer** — EditMode and PlayMode tests for damage math, item generation, save/load, inventory, sanity thresholds; an **automated bot** that plays through Act I on each class and reports blockers; crash and error log review.
24. **Balance Analyst** — simulates damage and survivability at levels 1–15 for each class, checks drop rates and time-to-kill, and tunes the JSON data.
25. **Performance** — profiling, LODs, occlusion, batching, keeps 60 fps on mid-range hardware.
26. **Build & Release** — Windows build, `README.md` with controls and how to run, a known-issues list.

You may merge, split or add roles if it gets the job done better. Log why in `swarm/DECISIONS.md`.

---

## 8. Swarm rules and contracts

- **Single source of truth:** `design/GDD.md` and `design/DATA_SCHEMA.md`. If code and design disagree, fix one and log it.
- **File ownership:** each agent owns specific folders. Agents may read anything, but write only their own folders unless the Lead assigns otherwise.
- **Interfaces first:** the Tech Lead defines C# interfaces and events (e.g. `IDamageable`, `StatModifier`, `OnItemDropped`) before parallel work starts. Agents code against interfaces, not each other's internals.
- **Status board:** `swarm/STATUS.md` lists every task, its owner, its state (todo / in progress / review / done / blocked), and notes. Update it whenever anything changes.
- **Decisions log:** `swarm/DECISIONS.md` — every non-obvious choice, one line each, with the reason.
- **Never block:** if waiting on another agent, build against a stub or placeholder and mark it with `// TODO(swarm): <owner>`. Placeholder art is a grey-boxed mesh of the right size, never a missing reference.
- **Verify, don't assume:** after every code task, compile in batch mode and read the log. After every asset task, import into Unity and confirm it loads. After every scene task, capture a screenshot (render to file) and look at it.
- **Review gate:** the Lead reviews each agent's output against its definition of done before marking it done. Send work back with specific fixes when it falls short.
- **Commits:** small, frequent, with clear messages. Never leave `main` in a non-compiling state.

---

## 9. Phases and milestones

1. **Phase 0 — Setup and toolchain check.** Confirm Unity (version + HDRP + Windows build support), Blender, Git and Git LFS are installed and callable from the shell. Record exact paths in `swarm/ENVIRONMENT.md`. If anything is missing, write the exact install steps to `swarm/HUMAN_TODO.md` and stop only that part.
2. **Phase 1 — Design wave** (agents 1–10 in parallel) → reconcile into GDD and data schemas.
3. **Phase 2 — Foundation** (Tech Lead) → project compiles, empty test scene runs, data importers work.
4. **Milestone A — Grey-box playable:** a capsule player moves, dodges, uses 2 skills, kills grey-box enemies that drop generated items into a working inventory. Everything else is blocked until this works.
5. **Phase 3 — Build wave** (agents 12–22 in parallel) in this order of priority: full combat and skills → loot and inventory → enemies and AI → UI → zones → art → animation → VFX → audio.
6. **Milestone B — Content complete:** all 3 classes, all Act I zones, all enemies and the boss, real art in place, full UI.
7. **Phase 4 — Verification** (agents 23–25) → fix, tune, repeat until the definition of done is met.
8. **Phase 5 — Ship** (agent 26) → Windows build, README, known issues, and a short `swarm/FINAL_REPORT.md` covering what was built, what is placeholder, and recommended next steps (Act II, more classes, voice-over integration, endgame).

---

## 10. Human handoffs

Write anything only a human can do to `swarm/HUMAN_TODO.md`, with exact step-by-step instructions, then **continue with everything else**. Examples: installing software, accepting a license, signing in to a site, downloading an asset pack that needs an account. Never ask the human for passwords or API keys in chat.

Optional human assist for better animation quality: if humanoid animation quality is poor, add a TODO explaining how the human can download specific free animations (e.g. from Mixamo) into `Assets/ExternalAnimations/`, and design the rig so they retarget automatically. Keep the self-made animations working as a fallback.

---

## 11. Resuming across sessions

This build will take many hours and may span several sessions or hit usage limits. At the start of every session, read `swarm/STATUS.md`, `swarm/DECISIONS.md` and `swarm/HUMAN_TODO.md`, check the git log, and continue from where the swarm left off. If the human just says "continue", that means: resume this prompt from the current state.

---

## 12. Quality bar

- Combat must feel good before anything else: responsive input, impactful hits (hit stop, screen shake, sound, particles), clear telegraphs.
- Loot must be exciting: rarity beams and sounds, readable tooltips with affix comparisons, the occasional jaw-dropping unique.
- Horror must be felt: darkness, sound design, sanity effects, and enemies that look wrong.
- Every system ships finished, or is cut and logged. No half-wired features in the final build.

Begin with Phase 0.
