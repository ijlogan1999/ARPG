# CANON — fixed names and numbers for the design wave

Every design agent must use these exactly. If you think one is wrong, use it anyway and note your objection at the end of your doc under "Objections to canon".

## Project
- Title: **Project Drowned Star**. Single-player isometric ARPG, Unity 6 HDRP.
- Year: autumn **1928**. Setting: the fictional New England coast, Essex County, Massachusetts.

## Act I skeleton (zones, in play order)
| id | Zone | Type | Level range |
|---|---|---|---|
| `z00a_museum_ruin` | **The Miskatonic Museum, After Hours** — the ruined museum in Arkham (opening, weapon only) | combat | 1 |
| `z00m_museum` | **The Miskatonic Museum** — the same building made whole: home base (waypoint, shared stash, main shop, haven) | hub | — |
| `z01_rail_cut` | **Gallows Cut** — the rail cutting and stalled train outside town (second level) | combat | 1–2 |
| `z01b_tide_marsh` | **The Tide Marsh** — the flooded town road and the ferryman's boardwalk over the flats (third level) | combat | 2–4 |
| `z00_marrow_harbor` | **Marrow Harbor** — hub town (waypoint, vendor, stash, safe haven "The Lamplight Hotel") | hub | — |
| `z02_saltworks` | **The Saltworks Wharf** — docks, canneries, fish-houses, flooded streets | combat | 3–6 |
| `z03_hollow_fields` | **Thessaly Farm & The Hollow Fields** — Colour-touched farmland and orchard; mini-boss | combat | 6–9 |
| `z04_st_brine` | **St. Brendan-by-the-Sea** — the drowned church and its undercroft; elite | combat | 9–12 |
| `z05_cistern` | **The Star-Cistern** — flooded caverns beneath the town where the star's fragment lies; Act boss | boss | 12–15 |
- Optional side area: `z02b_lighthouse` **Grey Rock Light** (off the Saltworks), level 5–7.
- Waypoints in every zone; safe havens (lamp-lit) in the hub and one mid-zone in z02, z03, z04.

## Act boss
- **Father Josiah Crane, the Tide-Bishop** — the town's priest, who went into the sea and came back as the mouthpiece of what fell. Multi-phase (3 phases). Arena: the Star-Cistern.
- The fallen thing: **the Drowned Star** (players and townsfolk call it "the Star"); its light is the impossible accent colour, called **the Hue**.

## Player
- Classes (ids): `occult_scholar` (**Occult Scholar**, INT), `gunfighter` (**Gunfighter**, DEX), `zealot` (**Brawler / Zealot**, shown in UI as "Zealot", STR).
- Attributes: **Strength, Dexterity, Intellect** (`str`, `dex`, `int`).
- Resources: **Life**, **Will** (mana), **Sanity** (0–100).
- Level cap in slice: **15** (system supports 100). Skill points: 1 passive point per level after 1, plus 1 from each of 2 quests = **16 passive points** by level 15.
- Dodge: **Space**, roll with i-frames.
- Healing: **Tonics** (flask equivalent).

## Damage and ailments
- Damage types (ids): `physical`, `fire`, `cold`, `lightning`, `eldritch`.
- Ailments (ids): `bleed`, `burn`, `chill`, `freeze`, `shock`, `dread`.

## Sanity thresholds
| id | Name | Range |
|---|---|---|
| `lucid` | Lucid | 100–75 |
| `unsettled` | Unsettled | 74–50 |
| `fractured` | Fractured | 49–25 |
| `mad` | Mad | 24–1 |
| `breakdown` | Breakdown | 0 |

## Skills and progression
- Active skills: **Rites** (skill items). Supports: **Glyphs**. Rites socket into a **Rite panel** of 6 Rite slots, each Rite with up to 3 Glyph sockets (no gear sockets in this slice — simpler, logged decision).
- Passive tree: **The Constellation**.

## Items
- Rarities (ids): `common` (white), `magic` (blue), `rare` (yellow), `unique` (shown as "Eldritch Unique", sickly green/violet).
- Crafting currency: **Reagents**. Healing: **Tonics**.
- Equipment slots (ids): `main_hand`, `off_hand`, `head`, `body`, `hands`, `feet`, `belt`, `amulet`, `ring_l`, `ring_r`, `charm` (a period trinket slot).
- Inventory grid: **12 × 5** cells. Stash tab: **12 × 12**.

## Data conventions (for any draft JSON)
- All ids `snake_case`, stable, unique within their type. Prefix by type where ambiguous (`rite_`, `glyph_`, `affix_`, `base_`, `uniq_`, `enemy_`, `node_`, `quest_`, `line_`).
- Numbers are plain numbers; percentages written as whole numbers with `_pct` in the key (e.g. `"damage_pct": 20`).
- Times in seconds, distances in metres (1 Unity unit = 1 m).
- Draft JSON goes in `design/data_drafts/<area>.json`. The Lead will normalise it into the final schema.

## Content rules
- Original characters, places and text. Use Mythos ideas, never copy story text.
- No racism or xenophobia. Horror comes from the cosmos and from human choices, never from ethnicity or "foreign blood". The changed townsfolk are victims of contact with the Star, not a "tainted race".
