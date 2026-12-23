# GAME DESIGN DOCUMENT — Project Drowned Star (Act I vertical slice)

Status: **single source of truth** for rules and precedence (master prompt §8). Engine: Unity 6.3 LTS, HDRP (D90).
This document reconciles the design wave. It states *rules*; it points to the area doc that owns the *detail*; it does not restate tuning numbers that live in data except as orientation.

**Precedence rule (binding):**
1. `Assets/Data/*.json` (validated by `_schemas` and `tools/validate_data.py`) is authoritative for **numbers and ids** (D100).
2. `swarm/DECISIONS.md` (D##) and `design/DATA_NOTES.md` (DN##) are authoritative for **choices made between conflicting docs**.
3. This GDD is authoritative for **rules, scope and precedence**. Where it states a ruling not yet logged as a D##, it is marked **GDD-R#** and the Lead must log it.
4. Area docs (`design/<area>/*.md`) are authoritative for **detail and intent** that does not contradict 1–3.
5. `design/CANON.md` fixed the names and ids; later decisions that amend canon (e.g. D10 key layout) win over canon.

If an area doc and a data file disagree on a number, the data file is right and the doc is stale. Fix the doc, never the other way round without a logged decision.

---

## 1. Vision and pillars

**One line:** a single-player isometric ARPG in the vein of *Path of Exile 2*: weighty, telegraphed combat, loot and build depth, set on the New England coast in autumn **1928**, where contact with a fallen star has woken powers in people, and the price of power is your mind.

**Premise.** Something fell into the sea off Marrow Harbor, Essex County, Massachusetts. Townsfolk change, walk into the water, or start to hear a hymn. The stars over the town are wrong. The player arrives by train, called by a letter from Dr. Edmund Whitcombe, who has been dead for nine days. Act I ends beneath the town in the Star-Cistern, against Father Josiah Crane, the Tide-Bishop.

| Pillar | What it means in play | Owner docs |
|---|---|---|
| **1. Deliberate, readable combat** | WASD + cursor aim, dodge roll with i-frames, wind-up telegraphs on every dangerous attack, hit stop, stagger. Telegraphs are the main skill test (no player accuracy, D20). | MECHANICS, ENEMIES |
| **2. Sanity is power and danger** | Lower Sanity = more damage, crit and Insight, plus hallucinations, Unseen enemies, distortion and better loot. Every class plays with it differently. | MECHANICS §5, CLASSES, SKILLS §3 |
| **3. Loot worth stopping for** | Random items with affixes and tiers, Eldritch Uniques that change how a build plays, Reagent crafting, a grid inventory. | ITEMS |
| **4. Lamp light pushes back the dark** | Safe havens, lamps, braziers and light radius are the visual, audio and mechanical language of safety. The Hue is the language of Outside. | ART_DIRECTION, AUDIO, LEVELS |
| **5. Cosmic horror without bigotry** | Dread, the unknowable, small people against vast indifference. Changed townsfolk are victims, never a "tainted race". | WORLD_BIBLE, §6 below |

**Look:** "A wet daguerreotype of 1928, and something in it is the wrong colour." **Sound:** close and dry for humans, far and wet for the world, no room at all for the Outside. **Text:** all dialogue on screen, written to be voiced later.

---

## 2. Scope of the slice and definition of done

| Item | Slice target | Data / doc |
|---|---|---|
| Acts | **Act I only**, 60–90 min (LEVELS pacing: ~85 min with the optional side area, ~76 min without) | `zones.json`, LEVELS §3 |
| Zones | Museum (ruined opening, then home base) + town + 5 combat zones + 1 optional side area (9 total) | `zones.json` |
| Classes | 3: Occult Scholar, Gunfighter, Zealot | `classes.json` |
| Levels | 1–15 (system supports 100), 16 passive points | `progression.json` |
| Skills | 27 Rites (9 per class), 10 shared Glyphs | `rites.json`, `glyphs.json` |
| Passive tree | The Constellation, 133 nodes, 6 keystones | `constellation.json` |
| Items | 82 bases, 77 affixes, 12 uniques, 8 reagents, 9 tonic bases | `item_bases.json` … `tonics.json` |
| Enemies | 12 regular, 1 named quest unique, 3 Unseen, 3 elites/mini-boss, 1 three-phase Act boss | `enemies.json` |
| Quests | 6 main, 4 side | `quests.json` |
| Screens | Main menu, character creation, settings (graphics, audio, keybinds, accessibility), save/load, pause, death/respawn, and all gameplay UI | UI_SPEC |
| Build | Windows build in `Builds/Windows/` (D116), 60 fps on a mid-range gaming PC | ARCHITECTURE |

**Definition of done (master prompt §2):** a fresh player launches the exe, creates a character of any of the 3 classes, plays through Act I, finds and equips loot, spends passive points, manages sanity, kills the Tide-Bishop, saves, quits and reloads, with **no crashes or progression blockers**. Automated tests pass (`dotnet test` for Core, Unity EditMode/PlayMode tests, the Act I bot on each class). Every system ships finished or is cut and logged.

---

## 3. Player experience

### 3.1 The first ten minutes

| Time | Where | What happens | Teaches |
|---|---|---|---|
| 0:00 | Main menu → character creation | Pick a class, name the character. | — |
| 0:30 | `z00a` Miskatonic Museum, front door | Arkham, after closing time. The door shuts and the building is suddenly very old: peeling paint, broken stairs, black ooze. | Tone, moving |
| 1:00 | Entrance hall | **Amos Tilley**, the night watchman, dies on the floor and leaves his weapon: a plain one that suits the class. | Talking, picking up |
| 1:30 | Great hall, galleries | Small groups, fought with the weapon's basic attack and the dodge only. Ooze slows and eats at whoever stands in it. | Aim, attack, dodge, ground hazards |
| 5:00 | Research room, upper floor | A great mounted skeleton, alone in the room before it, comes to life; behind it lies a glowing stone. | First boss |
| 6:00 | The stone | Touching it turns the museum whole around the player. The first Rite, the class action, Will, Sanity and the Constellation open. | Rites |
| 6:30 | `z00m` the museum, home base | The people are back. Miss Wainwright, the curator, hands over Whitcombe's letter; Penhallow trades; the evening train waits. | Shop, stash, waypoint |

**After the museum** (times counted from the train)

| Time | Where | What happens | Teaches |
|---|---|---|---|
| 0:30 | Intro card (narrator) | Whitcombe's letter on the train, which stalls in the fog. | Story |
| 1:00 | `z01` first carriage | Three Dockhands wake. Chest: a class weapon. | The first Rite in a real fight |
| 2:00 | Along the train | A lunge-grab with a dodge prompt; a rat swarm; a Tonic prompt. | Dodge (Space), Tonics (1–2), area damage |
| 3:30 | Derailed coal hopper | Route splits north (ridge) or south (marsh, spitter decals). | Maps branch; telegraph decals |
| 4:30 | North ridge gibbet | A hanged shape that sings: first whisper, about −8 Sanity. | Sanity |
| 5:30 | Signal box | **Hollis Marsh** gives Whitcombe's Surgery Key and dies. | Story hook |
| 6:30 | Level crossing | First rare. The level-2 Rite and `glyph_of_quick_hands` are guaranteed in z01. | Rares, second Rite, Glyphs |
| 7:00 | `wp_gallows_cut` | First waypoint; level ~3. | Waypoints |
| 7:30 | `z00` Marrow Harbor | The Lamplight Hotel restores Sanity and Tonics. Rook turns in m01 (**stash**, magic weapon); Ingersoll gives m02; Pell trades. | Safe havens, stash, vendor, hub loop |

### 3.2 Act I, zone by zone

Levels are LEVELS §3 pacing results (full route). "Unlocks" are gates opened by completing the zone's quest.

| # | Zone | Mlvl | Min | Story beats (quest) | Encounters | Unlocks / rewards | Player level in → out |
|---|---|---|---|---|---|---|---|
| 0 | **Miskatonic Museum** `z00a_museum_ruin` → `z00m_museum` | 1 | 6 | m00 *After Hours*: Tilley, the stone, Miss Wainwright and the letter | Small groups, weapon only; skeletons that look like exhibits until you are close; the great skeleton (boss) | First weapon, all magic, home base | 1 → 2.4 |
| 1 | **Gallows Cut** `z01_rail_cut` | 1–2 | 7 | m01: Hollis Marsh, the gibbet | Dockhands, rats, spitters; first rare | Waypoint, road to town | 1 → 3.3 |
| 1b | **The Tide Marsh** `z01b_tide_marsh` | 2–4 | 6 | m01: follow the lanterns, the ferryman | Dockhands, spitters; the tide; six sleepwalkers to wake | Waypoint, boardwalk to town | 3.8 → 4.5 |
| 2 | **Marrow Harbor** (hub) | — | 6 | Quest givers in and around the hotel | none | Stash (m01); gates open on m01 (z02), m02 (z03), m03 (z04) | — |
| 3 | **The Saltworks Wharf** `z02_saltworks` | 3–6 | 16 | m02 *Salt and Silence*: relight the Harbourmaster's lamp, cold-house surgery, **Whitcombe's Casebook**; side s02 (Nell) | Tidebound and Congregation packs, wall ambushes; first Unseen | 1 of 3 rares; level-4 or level-5 Rite (DN26); s01, s02 | 3.3 → 6.6 |
| 3b | **Grey Rock Light** `z02b_lighthouse` (optional) | 5–7 | 9 | s01 *The Dark Lamp*: Abijah Lowe; clean flame or the Hue | Elite **Wreck-Captain** (D70) | **+1 passive point**; Keeper's Prism; $150/$75 | 6.6 → 8.2 |
| 4 | **Thessaly Farm & The Hollow Fields** `z03_hollow_fields` | 6–9 | 16 | m03: Voss's camp haven, spectroscope plates, the well-pit; side s03 (music box) | Scarecrows, heifers, husks, moths; **mini-boss the Orchard-Father** | **+1 passive point**; Thessaly Shard | 8.2 → 10.5 |
| 5 | **St. Brendan-by-the-Sea** `z04_st_brine` | 9–12 | 17 | m04: the Sexton's Key from Eben Coffin, Lady Chapel haven, undercroft, Sermon Book; side s04 (register) | Gunlines, casters, crawlers; **elite the Lantern-Deacon** | First-kill unique (DN17); cistern stair | 10.5 → 12.7 |
| 6 | **The Star-Cistern** `z05_cistern` | 12–15 | 14 | m05: kneeling Hearers (passable; killing one costs 2 Sanity), Whitcombe's phonograph, the arena | Divers, rare packs; **Act boss the Tide-Bishop** (L15) | Act I complete | 12.7 → **15** on the kill |

**Ending.** Ingersoll is waiting, wounded, at the stair. Rook puts out one lamp ("Just the one. Let's not be greedy."). Epilogue card: the tide goes out and does not come back on schedule. Whitcombe's voice, not quite his: "Thank you. Thank you. Now write to the next one." Flag `flag_act1_complete`; the player returns to the hub. If s04 is done, Rook reads the names aloud. Boss death without a win changes nothing: respawn at `wp_cistern_stair` (ACT1_STORY §3).

**Side-quest gates (DN28):** s01 and s02 need quest_m02 active or later; s03 needs quest_m03 active; s04 needs quest_m04 active. Quest XP is 15% (main) / 10% (side) of the current level's requirement (D72, DN25).

---

## 4. Systems summary

Each row gives the rule and the key numbers; the **Detail** column names the authoritative source.

### 4.1 Controls (D10, DN04–DN06, DN08)

| Action | Default | Notes |
|---|---|---|
| Move | W A S D (arrows alt) | Camera-relative; the character always faces the cursor |
| Rite slots 1–6 | **LMB, RMB, Q, E, R, F** | 6 Rite slots (D41). LMB never moves the character |
| Class action | **T** | Annotate (Scholar), Reload (Gunfighter), Testify (Zealot) |
| Dodge | **Space** | Roll with i-frames; keystones may replace it |
| Tonics | **1, 2** | Two tonic slots only |
| Interact / pick up | **G** (or click the target) | |
| Show labels | hold Left Alt | |
| Inventory / Character / Rite panel / Constellation / Journal | I / C / K / P / J | |
| Map overlay | **Tab** (M secondary) | DN05 |
| Combat log / Pause / Screenshot / Toggle HUD | L / Esc / F12 / Ctrl+H | |

Everything is rebindable (Settings → Controls, conflict-swap modal). Gamepad is deferred (D11). **Detail:** `keybinds.json`; UI_SPEC §3 for the rebinding UI. **GDD-R1:** a left-click on a hovered interactable (NPC, item label, door, lamp) interacts instead of firing Rite slot 1; with no interactable under the cursor LMB always fires the Rite.

### 4.2 Camera

Perspective, 30° vertical FOV, fixed 50° pitch and 45° yaw (no rotation). Distance 22 m by default, zoom 16–26 m in 2 m steps, 24 m in boss arenas. Critically damped follow (0.12 s), cursor look-ahead up to 2 m, occluders dither to 25% alpha. **Detail:** `constants.json → camera`; MECHANICS §7.

### 4.3 Combat and damage

| Rule | Value / summary |
|---|---|
| Resources | Life, Will (mana), Sanity (0–100). Ward is the INT energy-shield layer (D21): absorbs damage before Life, recharges 20%/s after 4 s without damage, **does not protect Sanity** |
| Hit chance | Player hits always land (D20). Enemy *attacks* roll against player Evasion with an anti-streak entropy counter (cap 75%). Spells, ground AoE and DoTs cannot be evaded |
| Damage order | base → conversion (physical → lightning → cold → fire → eldritch, cap 100%) → added → increased → more → crit |
| Damage types | `physical`, `fire`, `cold`, `lightning`, `eldritch`. Eldritch damage **taken** drains Sanity (`20 × taken / max_life`); eldritch damage dealt never drains the player |
| Defence | Armour (physical only, DR cap 90%), resistances (cap 75, hard max 90; Act I has no resistance penalty), block (attacks and projectiles, cap 50%, D24) |
| Modifiers | flat / increased / more / override. Override: highest priority wins, tie → smaller value (D113) |
| Skill timeline | wind-up → commit (costs paid) → recovery; Rites root by default, channels allow 50% move speed; dodge cancels wind-up (no cost) or recovery |
| Movement | 5.0 m/s base (class values 4.9–5.2); no stamina (D22) |
| Dodge | 4.0 m, 0.45 s, i-frames 0.05–0.35 s, cooldown 0.5 s from roll end. I-frames ignore hits, not DoTs or ground ticks. Not possible while frozen, stunned, staggered or in Breakdown |
| Feel | Local hit stop and four screen-shake presets (scaled by accessibility) |
| Stagger | Enemies stagger when build-up passes a threshold and take 20% more damage while staggered; heavy skills build ×2.5. The player is stunned 0.4 s, then immune for 3 s |
| Out of combat | After 5 s: +2% Life/s, +4% Will/s |
| Death | After 2 s, one **Rise** at the last checkpoint touched in the zone. Full resources, Sanity 75; killed monsters stay dead; the boss resets. **Act I: 0% XP loss**, no item loss (D23) |

**Detail:** MECHANICS §1–2, §4, §6, §9–10; `constants.json → damage, movement, feedback, stagger, death`. The worked examples in MECHANICS §2.4–2.6 are unit-test anchors.

### 4.4 Ailments

| Ailment | Type | Chance model | Effect (base duration) |
|---|---|---|---|
| Bleed | physical | flat chance | DoT 15% of hit/s (5 s); highest only, 8 stored |
| Burn | fire | damage vs ailment threshold | DoT 20% of hit/s (4 s); highest only |
| Chill | cold | always on cold hit | slow up to 30% to all action speed (2 s) |
| Freeze | cold | build-up to 50% of threshold | no actions (1 s; player cap 0.6 s), 4 s immunity; bosses gain threshold per freeze |
| Shock | lightning | threshold | +20% damage taken, max 50% (4 s) |
| Dread | eldritch | threshold | per stack: −8% move speed; monsters deal 5% less; **player loses 1 Sanity/s**; 3 stacks (4 s each) |

In Act I, **freeze and shock are player-inflicted only** (D30). Wet enemies have negative lightning resistance, and shallow water gives +15% lightning damage taken, so lightning is the player's tool against the Tidebound. DoTs tick at 4 Hz. **Detail:** MECHANICS §3; `constants.json → ailments`.

### 4.5 Sanity

Sanity runs 0–100, starts at 100, has **no natural regeneration**, and the state is read from `ceil(sanity)` with no hysteresis.

| State | Range | Damage (more) | Crit base / multi | Damage taken (more) | Insight | Hallucinations (interval / chance / group) | Unseen | Loot rarity (D29) |
|---|---|---|---|---|---|---|---|---|
| Lucid | 100–75 | — | — | — | 0 | — | no | — |
| Unsettled | 74–50 | +8% | +1 / +10 | — | 1 | 45 s / 35% / 1 | no | +5% |
| Fractured | 49–25 | +16% | +2 / +20 | +5% | 2 | 30 s / 60% / 1–2 (+15% pack add) | **yes** | +15% |
| Mad | 24–1 | +25% | +3 / +35 | +12% | 3 | 15 s / 85% / 2–3 (+30% pack add) | yes | +30% |
| Breakdown | 0 | — | — | — | 0 | — | yes | — |

**Drains:** eldritch damage taken (before Ward); horror sight on first aggro (`horror_rating` + rarity bonus, max 6 per 5 s); forbidden reading (5/10); skill costs; Dread (1/s per stack); hallucination hits; Hue zones; deep darkness; scripted events. **Restores:** safe havens (+10/s to 100, refill Tonics); street lamplight (+1/s, only to 75); Laudanum and Life tonics; Unseen kills; level-up (+10); respawn (set to 75); some gear, passives and Testify.

`sanity_resistance_pct` (cap 75) reduces every involuntary loss, never skill costs. **`horror_rating` ranges 0–6** (data: regulars 0–2, Unseen 3–6, elites 4–5, boss 6).

**Breakdown (Sanity 0).** Not death. A psychic backlash knocks enemies within 5 m back 3 m. Then **3 s** with no control (not invulnerable, but **enemies deal 50% less damage to the player**, D26); Dread and hallucinations are cleared. Sanity resets to **30**. The player then has **Shattered** for 20 s (20% less damage dealt, −15% move speed, threshold bonuses and Insight suppressed, 50% less sanity restoration) and **Numb** for 10 s (sanity cannot fall below 1).

**Hallucinations.** Phantoms of the current zone's regular enemies, with real telegraphs, spawned 8–14 m away (max 6). Their hits deal **no Life damage**, only Sanity damage; any hit dissolves them; no rewards; they vanish at Lucid. Tells: no shadow, footsteps or reflection, a brief flicker, a faint Hue rim (strength is an accessibility slider). The boss spawns scripted phantoms regardless of Sanity.

**Unseen.** Enemies that exist only below a threshold (Pale Usher and Angle-Whelp at Fractured, the Colour That Walks at Mad), from `U` spawners; max 1 per zone (2 in z05); havens despawn them. **They fade only after 5 s out of combat with Sanity above their threshold (D27).** Rewards: +50% quantity, +100% rarity, minimum magic, +25% XP, +2 Sanity.

**Whispers, distortion, accessibility.** Whisper text rises from 0.5 to 6 per minute and is kept in the combat log; post-process distortion has levels 0–3. Accessibility settings (distortion intensity, reduce flashing, whisper text, hallucination tells, screen shake) change presentation only; **the mechanic is never disabled.**

**Design target:** a player who ignores Sanity reaches each mid-zone haven around Unsettled–Fractured and first touches Mad in z04/z05.

**Detail:** MECHANICS §5; `constants.json → sanity`; ENEMIES §5; UI_SPEC §4.20 and §5.

### 4.6 Progression

| Rule | Value |
|---|---|
| Level cap | 15 in the slice (system 100) |
| XP | ~78k to reach 15 (50 at L1 … 16,970 at L14); monster XP by level × rarity × archetype, with a ±3 safe band; quests 15% / 10% (D72) |
| Passive points | 1 per level after 1 + 2 from quests (m03 Voss, s01 Lowe) = **16** |
| Attributes | +3 primary / +1 others per level (D28); STR → Life, melee, poise; DEX → Evasion, projectile; INT → Will, spell, Ward |
| Level-up | Full Life and Will, +10 Sanity |
| Respec | Constellation free in town (D61); Rites and Glyphs free out of combat |

**The Constellation.** A star chart of 133 nodes (87 minor, 37 notable, 3 start, 6 keystones) laid out as a six-spoked wheel: three class wedges (Scholar top, Gunfighter lower left, Zealot lower right), three shared hybrid wedges between them, a hub ring around *The Pole That Moved*, and rim arcs that close the loop. Other classes' start nodes cannot be taken or passed through (D62). Only 16 points are earnable, so the tree reads as big and the first keystone costs 8–9 points.

| Keystone | Region | Benefit | Drawback |
|---|---|---|---|
| Unbound Mind | Scholar spine | +25% damage, +1 max Marginalia | Sanity can't be restored above 50; Breakdown resets to 15 |
| Dead Man's Hand | Gunfighter spine | Last round of each cylinder/magazine always crits, +75% crit multi | 0 crit on all other shots; −20% reload speed |
| The Unbending Vow | Zealot spine | +30% Armour, +12% Life; Dodge becomes **Brace** | No dodge roll ever |
| Wrong Angles | Witch-House (S/G) | Dodge becomes a 6 m blink with arrival i-frames | 3 Sanity per blink; phantoms when blinking while Mad |
| Dry Law | Speakeasy (G/Z) | 1.5% Life regen/s, 4% Life on kill | No Tonics of any kind |
| Hymn from Below | Drowned Choir (Z/S) | 40% physical → eldritch, +25% Dread chance, Dread slows attacks | 20% increased eldritch damage taken |

**Detail:** `progression.json`, `constellation.json`; MECHANICS §11; CONSTELLATION.md.

### 4.7 Classes

| | Occult Scholar | Gunfighter | Zealot ("Brawler / Zealot") |
|---|---|---|---|
| id / attribute | `occult_scholar` / INT | `gunfighter` / DEX | `zealot` / STR |
| STR / DEX / INT at L1 | 12 / 14 / 24 | 14 / 24 / 12 | 24 / 12 / 14 |
| Base Life (+/level), before STR | 42 (+9) | 48 (+10) | 54 (+11) |
| Base Will (+/level), before INT | 36 (+5) | 26 (+3) | 22 (+3) |
| Sanity resistance | 0 | 10% | 25% + Fervour shield |
| Move speed | 5.0 m/s | 5.2 m/s | 4.9 m/s |
| Hook | Antiquarian who can suddenly read the Star | WWI veteran and PI Whitcombe once saved | Local dockworker, Crane's ex-seminarian, boxer |
| Silhouette | Spire | Wedge | Bollard |
| Starting Rite | Torn Page | Snap Shot | Knuckle Sermon |
| Starting tonics | 1 Restorative, 1 Smelling Salts (Will) | 2 Restorative | 2 Restorative |

Class base Life and Will come from `classes.json`, not `constants.player_base` (D115). Weapons are limited by attribute requirements, not class (D60).

**Signature mechanics (class action on T):**
- **Marginalia (Scholar).** Stacks from spell casts; the cap rises as Sanity falls (Lucid 1 … Mad 5); each stack adds spell damage and cast speed. **Annotate** (≥3 stacks) makes the next spell Echo, at **2 Sanity per stack**. Trading Sanity for power is the class fantasy.
- **Chambers and Inscribed Rounds (Gunfighter).** Chambers and reload come from the firearm base and apply to every class (D60, DN09). Gunfighter only: dodge-reload, and the last round of every cylinder is **Inscribed** (+40% damage, half converted to the active Inscription: Salt-Cut, Phosphor, Copper-Wound, Star-Metal at 1 Sanity per shot). T reloads.
- **Fervour (Zealot).** 0–100 from melee hits, kills and Life lost; boosts melee damage. **Sanity Shield:** Sanity loss is paid from Fervour at 4:1 first. **Testify** (≥60, consumes all): stunning slam that restores a little Sanity.

UI widgets: ink pips, revolver cylinder, candle ring. **Detail:** `classes.json`; CLASSES.md (backstory, animation sets).

### 4.8 Skills: Rites and Glyphs

**Rules (D40–D43).** Rites are class-locked skill items; Glyphs are shared support items. The **Rite panel** has 6 Rite slots, each with 3 Glyph sockets, all open from level 1; there are no gear sockets. **Rite level = character level** (plus gear `rite_level_add`), cap 20; Rites gain no XP. A Rite can be socketed when character level ≥ its unlock level. Gun Rites fire the equipped firearm (D43). The hub vendor sells every Rite the player's level allows (D42), so no Rite depends on luck. Each class has 4 Rites by level 5 and 6 by level 7.

| Unlock | Occult Scholar | Gunfighter | Zealot |
|---|---|---|---|
| 1 | Torn Page (eldritch bolt) | Snap Shot (revolver shot) | Knuckle Sermon (3-hit combo) |
| 2 | Brine Sigil (delayed cold AoE) | Coach Gun Blast (shotgun cone) | Relic Hurl (thrown relic, fire) |
| 4 | The Unwritten Name (curse) | Back-Alley Vault (leap back + shot) | Breakwater Slam (melee AoE) |
| 5 | Impossible Angle (blink) | Bathtub Firebomb (fire area) | Leap of Faith (gap closer) |
| 6 | Inkborn Servitors (minions) | Typewriter Burst (tommy channel) | Iron Vow (defensive buff) |
| 7 | **Open the Eye** (Insight, 12 Sanity) | **The Wrong-Coloured Round** (Insight, 10 Sanity) | **Call the Undertow** (Insight, 8 Sanity) |
| 9 | Threshold Ward (ward buff) | Tripwire Charge (trap) | Tolling Bell (curse) |
| 11 | The Unheard Threnody (channel) | Dead Man's Mark (curse shot) | Driftwood Saint (totem) |
| 13 | Colour Blight (eldritch ground DoT) | Hip Flask (buff) | Anchor Sweep (heavy melee AoE) |

Default slot assignment (`default_slot`, DN06) puts the first six Rites in LMB, RMB, Q, E, R, F. **Insight:** each Rite has Fractured-tier and Mad-tier bonuses on top of the global threshold bonuses, evaluated at cast time (channels, minions and ground effects re-check every tick).

**Acquisition:** starting Rite in LMB; class level-2 Rite guaranteed in z01; `glyph_of_quick_hands` in the z01 end chest; quest_m02 offers the level-4 or level-5 Rite (the other is sold by Pell); each elite and the mini-boss drops a guaranteed random Glyph; drops use smart loot (class pool, unlock ≤ area level + 2).

**Glyphs (10, shared):** Quick Hands, Passage, The Wide Circle, The Narrow Way, The Heavy Hand, The Many, Lingering, The Hue (50% to eldritch, Dread), Obedience (minions/totems/traps) and The Unquiet Mind (+1 Insight level for 1 Sanity per use). A Glyph fits a Rite only if the tags match; each multiplies the Rite's Will cost (100–140%).

**Detail:** `rites.json`, `glyphs.json`; SKILLS.md (per-Rite VFX/SFX/animation).

### 4.9 Items and loot

| Topic | Rule |
|---|---|
| Rarities | `common` (white, 0 affixes), `magic` (blue, 1–2), `rare` (yellow, 3–6, max 3 prefixes/3 suffixes), `unique` ("Eldritch Unique", green ↔ violet, fixed). Drop weights 700 / 250 / 45 / 5 |
| Bases and affixes | 82 bases with implicits (D50), 38 prefixes and 39 suffixes in 5 tiers by item level (ilvl = monster level) |
| Identification | Only rares and uniques drop unidentified (D51); Loupe or Pell's "Examine All". **Identifying a unique costs 3 Sanity** |
| Loot bonuses | Smart loot ×1.5 for the class's attribute; sanity-state rarity +5/+15/+30% (D29); monster rarity bonuses only from `loot_tables.json` (DN01) |
| Currency | Dollars (D52), not an item |
| Inventory / stash | Grid 12 × 5 with item shapes; shared stash tab 12 × 12 in the hotel, unlocked by quest_m01 |

**Uniques (12, final names per D54/DN12):**

| id | Name (class) | Hook |
|---|---|---|
| `uniq_the_montfaucon_witness` | The Montfaucon Witness (revolver) | Every 6th shot is a Hue Round (eldritch, crits, pierces; 2 Sanity) |
| `uniq_night_tide_chopper` | The Night-Tide Chopper (tommy gun) | Speed stacks while firing; a dodge clears them |
| `uniq_bitter_harvest` | Bitter Harvest (shotgun) | Kills burst for fire; Orchard-Father pool (DN13) |
| `uniq_codex_of_the_ninth_fathom` | Codex of the Ninth Fathom (tome) | More spell damage per missing Sanity; no Sanity from Tonics |
| `uniq_lantern_of_the_low_mass` | Lantern of the Low Mass (lantern) | Sanity floor 25, no Unseen; Lantern-Deacon pool (DN17) |
| `uniq_whitcombes_last_lancet` | Whitcombe's Last Lancet (dagger) | Your Dread burns; Dread kills restore Sanity |
| `uniq_last_spike_of_gallows_cut` | The Last Spike of Gallows Cut (knuckles) | Added physical per 40 Armour |
| `uniq_the_tide_bishops_thurible` | The Tide-Bishop's Thurible (cudgel) | Melee pulls; more damage vs Staggered; boss pool (DN17) |
| `uniq_the_undertakers_frock` | The Undertaker's Frock (body) | Regenerate Life and Sanity in water |
| `uniq_the_brass_saint` | The Brass Saint (head) | Unseen appear one threshold early; boss-exclusive |
| `uniq_the_ring_that_came_back` | The Ring That Came Back (ring) | Eldritch Sanity loss paid from Will; quest_s02 |
| `uniq_keepers_prism` | The Keeper's Prism (charm) | Breakdown sets Sanity to 30 instead; quest_s01 gift (DN14) |

Unused Lore names `uniq_st_brendans_drowned_medal` and `uniq_tidewalkers` are reserved for Act II.

**Reagents (8):** Jeweller's Loupe (identify), Quickening Ink (common → magic), Brine Wash (strip affixes), Witch-Glass (reroll), Salt of Unmaking (remove one), Star-Metal Filings (magic → rare), Drowned Pearl (add one to a rare), Shard of the Hue (unpredictable, makes the item unalterable, 5 Sanity). Pell sells the first four only.

**Tonics:** 2 slots; charges from kills, full refill at havens and on respawn. Four kinds: Restorative (Life, 30–40% by tier, +3 Sanity), Smelling Salts (Will), **Laudanum** (Sanity, D25, with a drowsy side effect) and Doctor's Elixir (hybrid). Numbers come from `tonics.json` (DN15).

**Vendor: Ozias Pell.** Buys, sells, identifies, buyback; stock refreshes on level-up and after a new waypoint, and always includes every class Rite the player's level allows (D42). Expected spendable cash per run: about $3,000–3,500.

**Detail:** `item_bases.json`, `affixes.json`, `uniques.json`, `reagents.json`, `tonics.json`, `loot_tables.json`, `vendors.json`; ITEMS.md.

### 4.10 Enemies and bosses

Every human-shaped enemy is a person from Marrow Harbor or a visitor changed by contact, dressed in named work clothes, read as *neighbours*. Final stats = Mechanics level formula × rarity tier × archetype multiplier.

| Family | Regular enemies | Role |
|---|---|---|
| Tidebound | Dockhand, Gill-Touched Gutter, Brine Spitter, Drowned Diver | Fodder, flanker, artillery, heavy |
| Congregation | Congregation Gunman, Hearer of the Congregation | Gunner that stands its ground; caster/support |
| Hue | Hue-Touched Scarecrow, Blighted Heifer, Grey Husk, Hue-Moth Swarm | Ambusher, charger, horde, swarm |
| Under-Hunger | Wall-Rats, Lath-Crawler | Swarm from cracks; wall ambusher |

Plus Nell Greeley (named, quest_s02, non-hostile if named) and three Unseen (§4.5). **Rarities:** normal, magic (whole pack, 1 mod), rare (2–3 mods, generated name, escort), unique, boss; 11 monster mods. **Telegraphs:** every attack ≥0.8× damage or with crowd control has a decal or body tell that fills in exactly the wind-up (minimum 0.35 s), coloured by damage type; a white pulsing rim means cover won't help; a double outline is a grab.

| Elite / boss | Zone | Level | Mandatory | Signature mechanic | Fight time |
|---|---|---|---|---|---|
| The Wreck-Captain (Skipper Amos Teague) | z02b | 7 | optional (s01) | Rotating lamp beam hurts both of you | 45–75 s |
| Jonas Thessaly, the Orchard-Father | z03 | 9 | yes (m03) | Root rows, bloom rings, kerosene drums | 55–80 s |
| Deacon Absalom Hurd, the Lantern-Deacon | z04 | 12 | yes (m04) | Lights Out phases, healers, salt lines | 45–75 s |
| Father Josiah Crane, the Tide-Bishop | z05 | 15 | yes (m05) | Three tide-driven phases | GDD-R4 |

Elites run longer than the generic unique target because of scripted phases (D71). Guaranteed rares: boss 3, Orchard-Father 2, Lantern-Deacon 2, Wreck-Captain 1 (DN18); the Lantern-Deacon's first kill guarantees a unique (DN17).

**The Tide-Bishop.** Arena: oval flooded cavern 52 × 40 m, central pulpit-stone dais (10 m), pew ring cover at 12–16 m, 4 pillars, 2 lightable braziers (6 m circle: +2 Sanity/s, immune to ambient drain and to the big Sanity attacks). Water level is the clock.

| Phase (meaning) | HP | Water | Key threats and answers | Adds | Sanity |
|---|---|---|---|---|---|
| **1 The Sermon** (faith) | 100–65% | ankle → knee | Grab, sweeps, Baptism wave; Sermon of the Deep channel (stagger him or stand in a brazier) | Hearers, Dockhands | −0.2/s, −6 |
| **2 The Mouth Opens** (possession) | 65–30% | knee | Tidal Surge (pillar shadow lanes), Drowning Hymn (get within 3–8 m), chasing roots | Spitters, Gutters, phantom Hearers | −0.5/s, −10, visions |
| **3 Low Tide** (repentance) | 30–0% | drained, tilted | Starfall Gaze (pillars block), pulse rings, Return of the Tide every 25 s; **The Star Notices** at 15% (−15 unless in a brazier) | 2 phantom Cranes (the real one casts a shadow) | −1.0/s |

Invulnerable transitions at 65% (5 s) and 30% (6 s). Soft enrage at 7:00, hard enrage at 9:00 (−5 Sanity/s everywhere). On death the fragment goes dark and a 20 s timed escape follows (deep water cannot kill). Loot: guaranteed unique + 3 rares + 3 reagents, plus a first-kill unique roll.

**Detail:** `enemies.json`, `monster_mods.json`, `loot_tables.json`; ENEMIES.md (behaviours, attack tables, animation and SFX lists).

### 4.11 World

| Zone | id | Type | Mlvl | Size (m) | Est. min | Waypoint(s) | Haven |
|---|---|---|---|---|---|---|---|
| Miskatonic Museum, After Hours | `z00a_museum_ruin` | combat (opening) | 1 | 136 × 96 + upper floor 124 × 76 | 6 | — | — |
| Miskatonic Museum | `z00m_museum` | hub (home base) | — | same floor plan | 2 | `wp_museum` | `haven_museum` |
| Gallows Cut | `z01_rail_cut` | combat | 1–2 | 264 × 80 | 7 | `wp_gallows_cut` | — |
| The Tide Marsh | `z01b_tide_marsh` | combat | 2–4 | 312 × 100 | 6 | `wp_tide_marsh` | — |
| Marrow Harbor | `z00_marrow_harbor` | hub | — | 196 × 96 | 6 | `wp_marrow_harbor` | Lamplight Hotel |
| The Saltworks Wharf | `z02_saltworks` | combat | 3–6 | 288 × 108 | 16 | entrance + Harbourmaster's | Harbourmaster's Office |
| Grey Rock Light | `z02b_lighthouse` | combat (optional) | 5–7 | 176 × 88 | 9 | causeway landing | — |
| Thessaly Farm & The Hollow Fields | `z03_hollow_fields` | combat | 6–9 | 292 × 116 | 16 | entrance + Merrimack camp | Merrimack camp (barn) |
| St. Brendan-by-the-Sea | `z04_st_brine` | combat | 9–12 | 260 × 96 + undercroft 264 × 68 | 17 | bluff road + `wp_cistern_stair` | Lady Chapel |
| The Star-Cistern | `z05_cistern` | boss | 12–15 | 240 × 88 | 14 | `wp_cistern_descent` (DN20) | — |

**Structure.** Hand-designed 4 m-grid layouts with fixed packs plus random packs, so runs differ. Lore pickups (`[Sanity]` ones cost 5, DN24), chests, secrets and Unseen spawners per LEVELS. Shallow water: −15% speed, +15% lightning taken. **Safe havens:** 12 m lit radius with no spawns; Sanity restores within 6 m of the lamp; mid-zone havens start unlit. Autosave at zone transitions, waypoints, havens and quit.

**Museum people:** Constance Wainwright (curator, m00 and m01), Silas Penhallow (shop, same stock as Pell), Winifred Oakes (archivist), Amos Tilley (watchman; alive again once the building is whole). The museum and Marrow Harbor share one stash and are linked by waypoint.

**Town NPCs** (all within ~25 m of the waypoint obelisk): Mrs. Delphine Rook (hotel desk: haven, stash, m01), Ozias Pell (Chandlery: vendor, DN22), Special Agent Ruth Ingersoll (parlour: m02, m04, m05), Miriam Coffin (parlour: m04, s04), Ada Thessaly (stair landing: s03), Tom Greeley (hotel steps, won't come in: s02), Vincent "Dutch" Calloway (Pell's back room: s01). Elsewhere: Hollis Marsh (z01), Professor Adelaide Voss (z03), Abijah Lowe (z02b), Eben Coffin (z04, DN23). The rail line is cut (Act II hook).

**Detail:** `zones.json`, `npcs.json`, `quests.json`, `lore_pickups.json`; LEVELS.md (maps, markers, modular kit); ACT1_STORY.md; FLAVOR.md.

### 4.12 UI

UI Toolkit (UXML/USS) for every screen (D80); "Art Deco meets occult" style. Pausing screens: Pause, Settings, Constellation, Rites, Character, Journal, Lore reader, hub dialogue; inventory, stash, vendor and map do **not** pause (D81).

**Screens:** HUD (Life and Will orbs, Sanity bar with 75/50/25 ticks, 6 Rite slots, 2 tonic vials, XP bar, buffs, minimap and quest tracker, boss bar with phase pips, class widget); Inventory and paper doll (I); Stash; Vendor; Rite panel (K); The Constellation (P); Character sheet (C, holds the Gunfighter's Inscription choice); item tooltips with comparison; ground labels and beams (rare 3 m, unique 12 m Hue beam); map overlay (Tab) and waypoint map; dialogue box; quest tracker and Journal (J); Lore reader; Main menu; Character creation; Pause; Settings (graphics, audio, controls, accessibility, gameplay); Death screen; Breakdown overlay; Loading screen. §5 lists where UI_SPEC numbers are overridden.

Colour-blind modes swap tokens and add always-on shape cues (rarity corner pips and frame styles; telegraph hatching). **Detail:** UI_SPEC.md.

### 4.13 Art

| Topic | Rule |
|---|---|
| Brief | Realism first (PBR, physical light units, 1 unit = 1 m); lamp light = safety; everything wet; readable at isometric distance; wrongness is specific and catalogued |
| World palette | Sea black/deep/green/foam, verdigris, kelp, rust, sepia, bone, bruise purples; `lamp_amber` and `ember` are emissive/UI only |
| **The Hue** | Not one colour but a rendering behaviour (`SG_Hue`): an OKLab cycle chartreuse `#B8FF2E` → magenta `#E040FF` → phosphor cyan `#2EF7D0`, view-dependent shift, local chromatic aberration, **ignores fog**, casts a violet light that does not match its surface, 23 Hz micro-jitter. Reference hex `#C6FF3A`. Budget: ≤ ~3% of screen pixels |
| Zone grades | Per-zone LUT targets, from sepia dusk (z01) to near-black with only the Hue saturated (z05) |
| Characters | Shared Unity-Humanoid rig; class silhouettes spire / wedge / bollard |
| Enemies | Pick 1–2 items from the catalogue of wrongness per design; phantoms read less solid |

**Detail:** ART_DIRECTION.md (lighting recipes per zone, materials, budgets, rig spec).

### 4.14 Audio

Sound effects, ambience and music only; **no voice-over in this build**. Unity built-in audio + AudioMixer (no middleware). Listener on the player. Everything is called by id (`sfx_*`, `amb_*`, `mus_*`) through `sound_events.json`; missing ids play a placeholder beep in dev builds. Sounds are CC0 samples or code-synthesised (`syn_*` recipes); synth placeholders are tagged for replacement. Music is layered stems: sparse explore layers, intensity-driven combat layers, a safe-haven cue, per-phase boss cues, and sanity layers that the safe haven filters out within 2 s. The Hue has a sound (`syn_hue_tone`). Every dangerous wind-up has an audio tell ≥0.4 s before impact.

**VO pipeline:** every dialogue line has a stable `line_` id that is its VO key. Files go to `Assets/Audio/VO/<speaker>/<line_id>.ogg`; a pre-build step writes `vo_manifest.json`. At runtime the text always shows; if a clip exists it plays, otherwise nothing happens. Dropping in recordings needs no code change. `design/audio/export_vo_list.py` produces the recording list CSV (currently ~288 lines, ~28 minutes).

**Detail:** AUDIO.md.

---

## 5. Precedence and conflicts resolved

### 5.1 Conflicts already resolved by a decision (the doc named is stale; fix it to match)

| # | Topic | Doc(s) that disagree | Resolved rule | Source |
|---|---|---|---|---|
| C1 | Rite keys | Prompt §4 (Q/W/E/R), CANON | LMB, RMB, Q, E, R, F | D10 |
| C2 | Class action key | CLASSES §0 and §1–3 ("F"), SKILLS objection 1 | **T** | D10, DN08 |
| C3 | Tonic slots | UI_SPEC §3 and §4.1 ("Tonics 1–4") | 2 slots, keys 1–2 | D10, DN04 |
| C4 | Map key | UI_SPEC (Tab only) | Tab, M secondary | DN05 |
| C5 | Unseen fade | MECHANICS §5.6, ENEMIES §5.2, `enemies.json → unseen_rules.source` (3 s, even mid-fight) | Fade only after 5 s out of combat with Sanity above threshold, then 1 s | D27 (`constants.sanity.unseen`) |
| C6 | Life tonic recovery | MECHANICS §8 (35%) | `tonics.json` bases: small 30%, medium 35%, large 40% | DN15 |
| C7 | Class base Life | MECHANICS §11.1 `player_life_base = 50 + 10(L−1)`; `constants.player_base.life_base_l1/life_per_level` | Per class from `classes.json` (42/48/54 + 9/10/11) | D115 |
| C8 | Attribute growth | MECHANICS (2 / 0.5) | +3 primary / +1 others | D28 |
| C9 | Breakdown harshness | MECHANICS §5.7 open question 7 | 3 s, not invulnerable, enemies deal 50% less to the player | D26 |
| C10 | Death XP loss | UI_SPEC §4.19 ("Lost 10%") | Act I 0% | D23 |
| C11 | Ward | UI_SPEC §4.1 ("energy shield not in slice") | Ward exists (INT layer) | D21 |
| C12 | Sanity tonic | MECHANICS open question 4 | "Laudanum" | D25 |
| C13 | Freeze and shock on monsters | CANON lists them generally | Player-inflicted only in Act I | D30 |
| C14 | Unique names | ITEMS §6 and §13 sim output (old ids: `uniq_last_six`, `uniq_marginalia`, `uniq_keepers_lamp`, …) | Lore ids/names per the DN12 mapping (§4.9 table) | D54, DN12 |
| C15 | Monster rarity loot bonus | ENEMIES §3 (magic +60%/+30%, etc.) | `loot_tables.json` only | DN01 |
| C16 | Rite unlock levels | CLASSES "recommended Rites by level" (1/2/4/5/8/10/12/14 by role) | `rites.json` pools (1/2/4/5/6/7/9/11/13) | DN11 |
| C17 | Scholar two-handed cane, gun chamber tables on the class | CLASSES §1–2 | Canes 1H only; chambers/reload from item bases | D53, DN09, DN10 |
| C18 | Elite fight length | MECHANICS (unique elite 20–30 s) | 45–80 s for scripted elites | D71 |
| C19 | Quest XP | LEVELS §3 "assumption" | 15% main / 10% side | D72, DN25 |
| C20 | Miriam's blessing | ACT1_STORY s04 (+5 max Sanity) | Permanent 5% reduced Sanity loss (max Sanity stays 100) | DN27 |
| C21 | Hub vendor id, chest ids, duplicate waypoint | LEVELS hub table (`npc_pell`), chest types, `wp_cistern_stair` twice | `npc_ozias_pell`; Items chest tables; z05 waypoint is `wp_cistern_descent` | DN19, DN20, DN22 |
| C22 | Narrative enemy ids in dialogue | Lore speakers (`enemy_orchard_father`, `enemy_eben_coffin`, …) | Enemies ids; Eben is `npc_eben_coffin` | DN23 |
| C23 | Lantern-Deacon unique chance | ITEMS (40%) | Guaranteed on first kill, 40% after | DN17 |
| C24 | Build output folder | Prompt §2 (`Build/`) | `Builds/Windows/` | D116 |
| C25 | Gear sockets for Rites | Prompt §4 | No gear sockets; 6-slot Rite panel | CANON, D41 |

### 5.2 Conflicts resolved by the precedence rule (data wins; no D## needed, but the doc must be fixed)

| # | Topic | Stale doc | Rule (from data) |
|---|---|---|---|
| P1 | `horror_rating` range | MECHANICS §5.2 and the description in `constants.sanity.drains.horror_sight.base_by_enemy` ("0–3") | **0–6** as authored in `enemies.json` (Unseen 3–6, boss 6). The schema has no maximum; the 6-per-5 s rate cap still bounds the drain. The constants description string must be updated |
| P2 | Camera distance | ART_DIRECTION §0 and §3 ("~14–18 m") | 22 m default, 16–26 m (`constants.camera`). Art readability checks (120 px character height at 1080p) must be redone at 22 m |
| P3 | Telegraph colours | ART_DIRECTION §1.3 (single orange-red standard) | Per damage type (`enemies.json → conventions.telegraph_colours`); ART's white core / red rim stays for unavoidable boss slams |
| P4 | Breakdown overlay | UI_SPEC §4.20 ("4–6 s", debuff "Shaken") | 3 s; debuffs are **Shattered** and **Numb** |
| P5 | Death screen | UI_SPEC §4.19 (two resurrect choices, 1.5 s) | One **Rise** at the last checkpoint touched, after 2.0 s (`constants.death`) |
| P6 | Starting tonics | CLASSES §1 calls Smelling Salts the Scholar's "sanity tonic" | Smelling Salts restore Will. No class starts with Laudanum (drop level 3; Pell sells it from level 3) |
| P7 | Tommy-gun capacity | SKILLS Typewriter Burst description ("the drum holds fifty") | 30 chambers (`item_bases.json`); flavour text to change |
| P8 | Channel move speed | MECHANICS §6.1 (50%) | Default 50%; a Rite's own `channel_move_speed_pct` overrides it (Threnody 40%) |

### 5.3 Open conflicts (no decision yet): provisional GDD rulings

| # | Topic | Disagreement | Provisional ruling | Action |
|---|---|---|---|---|
| **GDD-R2** | Paying a Sanity cost you can't afford | `rites.json → formulas.sanity_cost` and SKILLS §3: a Rite can't be used if Sanity ≤ its cost. `constants.sanity.drains.skill_cost` and MECHANICS §5.2: usable, sets Sanity to 0 and starts Breakdown | **Rites follow `rites.json`: unusable when Sanity ≤ cost.** Class and keystone costs (Annotate 2/stack, Star-Metal 1/shot, Wrong Angles 3/blink, Glyph of the Unquiet Mind) follow the same rule: the action is unavailable and the UI shows "Not enough Sanity". Voluntary costs never cause Breakdown | Lead logs a D##; update the constants text and MECHANICS §5.2 |
| **GDD-R3** | Boss phase display names | Lore/ENEMIES: The Sermon / The Mouth Opens / Low Tide. UI_SPEC boss bar "II — The Tide"; AUDIO cue notes "The Tide", "The Star-Mouth" | Lore names everywhere players see them; music cue ids stay | UI and Audio docs to update |
| **GDD-R4** | Act boss fight-time target | `constants.ttk_targets.act_boss_total` 150–240 s vs `enemies.json` Tide-Bishop `target_fight_time_s` 180–270 s | 150–240 s is **damage time** at 65% uptime (Balance gate); 180–270 s is **wall-clock** including 11 s of invulnerable transitions and adds. Both stand; Balance tests against the first | Lead logs a D## |
| **GDD-R5** | Dialogue files location | Two diverged copies: `design/dialogue/*.json` (Lore drafts) and `Assets/Data/dialogue/*.json` (normalised). AUDIO §8 and `export_vo_list.py` default to `design/dialogue` | `Assets/Data/dialogue/` is authoritative (D100). `design/dialogue/` is a frozen draft; the VO export must read `Assets/Data/dialogue` | Update the script default and AUDIO §8.3 |
| **GDD-R6** | Tom Greeley's position | ACT1_STORY and the LEVELS marker table say the hotel **front** steps; LEVELS hub layout notes say the **back** steps facing the quay | Front steps (marker data) | LEVELS layout note to change |
| **GDD-R7** | Hub time of day | LEVELS hub: overcast late afternoon that darkens per main quest; ART §2.2: perpetual early night | LEVELS: it starts at dusk and steps darker after each main quest, reaching night by m04 | ART §2.2 to update |
| **GDD-R8** | Tonic +1 max charge (m03) | ACT1_STORY suggests it; DN27 left it unapplied | Not in the slice | Close the suggestion |
| GDD-R1 | LMB on interactables | UI_SPEC: interact with LMB on target, and LMB = Rite slot 1 | See §4.1 | Lead logs a D## |

**Scan rule for the future:** before marking a doc "done", grep it for numbers that also exist in `Assets/Data` and for the old ids listed in DN12, DN16, DN22 and DN23.

---

## 6. Content rules

- **Original writing only.** Use Mythos *ideas* (a colour out of space, drowned congregations, rats in walls, angles that should not exist, a dreaming reef) and never copy text, names of characters or passages from any story. Entities are original: the Drowned Star ("the Morning Below"), Oth-Ammaru the Patient Tide, the Choir Beneath, the Angle-Walker, the Gnawing Mother, Yhemma the Reef That Dreams.
- **No racism or xenophobia.** The horror comes from the cosmos and from human choices: grief exploited (Crane), greed (Hurd's cannery), fear and denial. **Changed townsfolk are victims of contact with the Star, never a "tainted race", a bloodline or "foreign blood".** No ethnic group is coded as monstrous, and no "degeneration" rhetoric appears anywhere.
- **Enemies are neighbours.** Human enemies wear named work clothes; NPC dialogue mourns them. Naming people back to themselves (the rule of names: Eben, Nell, the parish register) is a recurring mercy.
- **Period accuracy with care.** 1928 details (Prohibition, the Bureau of Investigation, WWI veterans, Model Ts, phonographs) are welcome; period prejudices are not reproduced as the game's voice. Laudanum is presented as a period medicine with a side effect, not glamorised.
- **Voiceable text.** Every line has a stable `line_` id, speaker, emotion and direction. Never renumber; bump `vo_version` if text changes after recording.
- **Accessibility is part of content.** Sanity effects must stay readable with distortion at 0, flashing reduced and colour-blind modes on.
- **Child character.** Ada Thessaly (11) is never in danger on screen and never a combat participant.

---

## 7. Out of scope for the slice and future acts

| Out of scope now | Notes |
|---|---|
| Voice acting | Pipeline ready (§4.14); recordings later |
| Gamepad | Deferred (D11); mapping sketched in UI_SPEC §3 |
| Multiplayer, networking | Never in this build |
| Rail travel, Acts II+ | Train line cut; Act II hooks below |
| Gear sockets, Rite XP | Rites level with the character (D40) |
| Appearance customisation | Up to 2 presets per class if art delivers |
| Enemy-side freeze and shock | Later acts (D30) |
| Resistance penalty per act | Act I has none; table ready |
| Death XP loss | 0% in Act I; 5% / 10% table ready for later acts (D23) |
| Levels above 15 | System supports 100; XP stops at 15 in the slice |
| Unused uniques | St. Brendan's Drowned Medal, the Tidewalkers |

**Act II seeds (WORLD_BIBLE §10, ACT1_STORY):** the tide that does not come back on schedule; Yhemma the reef, held asleep by Grey Rock Light if the Hue was left burning (`flag_lamp_hue`); Tom Greeley changed but kind (`flag_tom_stayed`); "write to the next one": the Star's letters reaching other towns; the Gnawing Mother beneath St. Brendan's; the Merrimack Expedition and the Bureau's interest; rail travel beyond Marrow Harbor. Later: more classes, endgame, VO integration, a URP port path (D90).

---

## 8. Document map

**Rule:** `Assets/Data/*.json` is authoritative for numbers and ids; this GDD for rules and precedence; area docs for detail and intent.

### 8.1 Design and process docs

| Doc | Owns |
|---|---|
| `swarm/ARPG_SWARM_PROMPT.md` | The brief: vision, scope, roles, contracts, phases |
| `design/CANON.md` | Fixed names and ids (zones, classes, boss, slots, rarities, sanity states) |
| `swarm/DECISIONS.md` | D## decisions (process, controls, mechanics, skills, items, classes, enemies, UI, engine, architecture) |
| `design/DATA_NOTES.md` | DN## data-normalisation decisions |
| **`design/GDD.md`** | This document: rules, scope, walkthrough, precedence, conflicts |
| `design/DATA_SCHEMA.md` | Exact JSON shapes for every data file and the validator checks |
| `docs/ARCHITECTURE.md` | Core/Game split, module map, folder ownership, contracts (data, RNG, events, stats, damage, time, saves) |
| `design/lore/WORLD_BIBLE.md` | Setting, the Star and the Hue, factions, original entities, Marrow Harbor, setting rules, Act II seeds |
| `design/lore/ACT1_STORY.md` | Quests, beats, objectives, flags, boss phase meaning, ending, dialogue conventions |
| `design/lore/NPCS.md` | Cast: voice, motive, appearance |
| `design/lore/FLAVOR.md` | Zone cards, lore pickup texts, unique flavour |
| `design/mechanics/MECHANICS.md` | Stat model, damage pipeline, ailments, Ward/regen, sanity, movement/dodge/feel, camera, tonic defaults, death, XP curve (formulas and intent) |
| `design/classes/CLASSES.md` | Class fantasy, backstories, signature mechanics, silhouettes and animation sets |
| `design/classes/CONSTELLATION.md` (+ `gen_constellation.py`) | Passive tree layout, clusters, keystones, reachability |
| `design/skills/SKILLS.md` | Rite and Glyph design, Insight, skill framework, per-Rite VFX/SFX/animation |
| `design/items/ITEMS.md` (+ `sim_drops.py`) | Bases, affixes, uniques, reagents, tonics, drop system, vendor, economy sim |
| `design/enemies/ENEMIES.md` | Roster, behaviours, telegraphs, rarities and mods, Unseen, elites, the Tide-Bishop |
| `design/levels/LEVELS.md` | Act flow, zone maps and markers, pacing, pack templates, modular kit |
| `design/art/ART_DIRECTION.md` (+ `procedural_textures.py`) | Palette, the Hue shader, lighting per zone, materials, silhouettes, wrongness catalogue, budgets, rig |
| `design/ui/UI_SPEC.md` | Every screen and HUD element, style guide, rarity colours, settings, sanity UI effects |
| `design/audio/AUDIO.md` (+ `export_vo_list.py`, `vo_recording_list.csv`) | SFX, ambience, music, adaptive rules, mixer, synthesis recipes, VO pipeline |
| `design/data_drafts/*.json`, `design/dialogue/*.json` | **Frozen drafts.** Superseded by `Assets/Data`; reference only |
| `swarm/STATUS.md`, `swarm/ENVIRONMENT.md`, `swarm/HUMAN_TODO.md`, `swarm/UNITY_SETUP.md` | Task board, toolchain, human handoffs, Unity setup |

### 8.2 Data files (`Assets/Data/`, schemas in `_schemas/`)

| File | Owns |
|---|---|
| `constants.json` | Global rules: damage, crit, ailments, sanity (thresholds, drains, restores, hallucinations, Unseen, Breakdown, accessibility), movement/dodge, feedback, stagger, camera, combat state, TTK targets, tonic charge rules, death, inventory/stash grids, identification, respec |
| `stats.json` | Stat registry (ids, kinds, tags, caps) |
| `progression.json` | XP curve, level penalty, monster scaling and rarity tiers, pack rules, passive point budget |
| `classes.json` | Classes: attributes, base Life/Will, growth, base mods, starting gear/tonics/Rite, Rite pools, signature mechanics |
| `constellation.json` | Passive tree nodes, edges, keystones |
| `rites.json`, `glyphs.json` | Rites (costs, behaviours, payloads, Insight, level tables, acquisition) and Glyphs |
| `item_bases.json`, `affixes.json`, `uniques.json`, `reagents.json`, `tonics.json` | Item definitions |
| `loot_tables.json`, `vendors.json` | Drop rules and tables, chests, gold; vendor stock and prices |
| `enemies.json`, `monster_mods.json`, `name_lists.json` | Enemies, elites, boss (attacks, phases), monster mods, rare and character name generators |
| `zones.json` | Zone maps, markers, packs, waypoints, havens, pacing |
| `npcs.json`, `quests.json`, `lore_pickups.json`, `dialogue/*.json` | Story characters, quests/objectives/flags/rewards, readable documents, dialogue scenes and barks |
| `keybinds.json` | Default bindings (authoritative for controls) |
