# UI / UX SPECIFICATION — Project Drowned Star

Owner: Art Director / UI-UX (merged role). Binding: `design/CANON.md`. Palette tokens from `design/art/ART_DIRECTION.md §1`. Sound ids from `design/audio/AUDIO.md`.
Consumer: UI Programmer (build wave #16), Gameplay/Items/Skills programmers (data the UI reads).

Reference resolution **1920×1080**, scales to 1280×720 – 3840×2160 (scale with screen height; safe area 3 % margin). Ultrawide: HUD anchors to a centred 16:9 region (option "HUD width: 16:9 / Full").

---

## 1. Implementation recommendation: UI Toolkit (with two exceptions)

**Use UI Toolkit (UXML + USS + C#) for all screens and the HUD.**

Why:
1. **Text-based assets.** UXML/USS are plain text — agents can write, diff and review them. uGUI prefabs/scenes are YAML with fileIDs and are brittle to hand-edit.
2. **Unity 6 runtime data binding** (`dataSource`, `[CreateProperty]`, `DataBinding`) cleanly binds HUD values (life, will, sanity) to the stat system without per-frame glue.
3. **Styling by theme.** One `ThemeStyleSheet` (`DrownedStar.tss`) holds every colour/font/size as USS variables — colour-blind modes and text-size scaling become variable swaps.
4. **Performance.** Retained-mode, batched; HUD that changes a few labels per frame is cheap. Grid inventory with 60+ cells is fine.
5. **Rebinding & settings** are form-heavy UIs, where UI Toolkit's controls (Slider, DropdownField, Toggle, ListView) are stronger.

Exceptions (use something else, behind the same `IUIScreen` interface):
- **World-space elements** (enemy life bars, damage numbers, ground item labels): screen-space UI Toolkit overlay panel (`WorldOverlay` UIDocument, sort order below HUD) with pooled `VisualElement`s positioned each frame from `Camera.WorldToScreenPoint` → `RuntimePanelUtils.ScreenToPanel`. Damage numbers are a pooled label set. (If perf proves bad with > 150 labels, fall back to a single `TextMeshPro` world mesh batcher — keep behind `IWorldLabelRenderer`.)
- **Shader-heavy visuals** (life/will orbs with liquid, the Constellation star chart, sanity distortion): render with Shader Graph into **RenderTextures** and show them in UI Toolkit via `Background.FromRenderTexture`. The orbs are a tiny quad camera or `Graphics.Blit` with a material — no extra scene.
- **Sanity UI distortion** (§5): the whole UI is drawn by `PanelSettings.targetTexture` into an RT, then composited to screen by an HDRP **Custom Pass (After Post Process)** or a final blit that applies wobble/chromatic split/whisper overlay. This is how distortion reaches the UI without custom UI shaders. Accessibility settings scale it.

Structure:
```
Assets/UI/
  Theme/DrownedStar.tss, Variables.uss, Fonts/, Icons/, Frames/ (9-slice PNG/SVG)
  Screens/<ScreenName>/<ScreenName>.uxml, .uss, <ScreenName>Controller.cs
  HUD/HUD.uxml ...
  Components/ (Tooltip, ItemCell, Orb, SanityMeter, Slot, DecoFrame, KeyHint) as custom VisualElements ([UxmlElement])
```
- One `UIDocument` per layer: `HUD` (sort 0), `WorldOverlay` (−10), `Screens` (10), `Modal` (20: dialogue, confirm), `Tooltip` (30), `Cursor/Drag` (40), `Debug` (100).
- `UIRouter` stack: push/pop screens; Esc pops. **Pausing screens:** Pause, Settings, Constellation, Rites, Character, Journal, Lore reader, hub dialogue (single-player, lets players read and plan safely — log in DECISIONS). **Non-pausing:** HUD, Inventory, Stash, Vendor, Map overlay, combat-zone barks.
- Input: new Input System, UI action map active when any screen is open; gameplay map disabled except for screens flagged `allowGameplayInput` (inventory, map overlay).
- Localisation: all strings via Unity Localization tables (`UI`, `Items`, `Dialogue`), keys = ids. English only in slice.

---

## 2. Style guide — "Art Deco meets occult"

The look: **1928 deco geometry (stepped frames, sunbursts, chevrons, thin double rules) that has been tampered with** — occult sigils engraved in the corners, constellation dots joined by fine lines, gilt that is tarnished. Brass on black-green. Never glossy fantasy gold; never parchment-fantasy.

### 2.1 Colours (UI tokens, sRGB)

| Token | Hex | Use |
|---|---|---|
| `ui_bg` | `#0E1A1C` @ 92 % | Panel backgrounds |
| `ui_bg_raised` | `#16262A` | Cells, list rows |
| `ui_bg_hover` | `#1F3A3D` | Hover |
| `ui_line` | `#9A7B45` | Brass lines, frames (tarnished brass) |
| `ui_line_bright` | `#D9B26A` | Selected, focus ring |
| `ui_line_dim` | `#4E4230` | Dividers, disabled |
| `ui_text` | `#D8CDB4` (bone) | Body text |
| `ui_text_dim` | `#8E8574` | Secondary, flavour |
| `ui_text_title` | `#E9DDBE` | Titles |
| `ui_positive` | `#8FBF8A` | Stat increase in comparisons |
| `ui_negative` | `#D0644A` | Stat decrease, insufficient |
| `ui_life` | `#8E1E22` → `#C8342E` | Life orb liquid (deep → surface) |
| `ui_will` | `#1E3A6E` → `#4C7CC8` | Will orb |
| `ui_sanity` | per threshold, below | Sanity meter |
| `ui_hue` | `hue_ref` `#C6FF3A` + animated cycle | Eldritch-tagged text, Insight bonuses |
| `ui_safe` | `#E8A14A` (lamp amber) | Safe haven, waypoint active |

Sanity meter fill colour by threshold: Lucid `#C9BFA8`, Unsettled `#9AA88A`, Fractured `#8A6F9A`, Mad `#B0408A`, Breakdown flashing `hue` cycle.

### 2.2 Rarity colours (text, borders, ground labels, beams)

| Rarity id | Shown as | Text hex | Border | Beam | Notes |
|---|---|---|---|---|---|
| `common` | Common | `#D8D4CC` | `#6E6A62` | none | |
| `magic` | Magic | `#6E9CFF` | `#3A5AA8` | none (short glint only) | |
| `rare` | Rare | `#F2D54A` | `#A88E2A` | thin, height 3 m, 4 s | |
| `unique` | Eldritch Unique | gradient `#9BE35A` ↔ `#B070E8` (sickly green ↔ violet, 4 s cycle) | animated same | tall 12 m Hue beam, persists until picked up/ looted, emissive EV 9 | Name text uses `Limelight`, everything else regular |
| reagent (currency) | Reagent | `#C9A97A` | `#7A6440` | none | |
| quest item | Quest | `#E8A14A` | `#E8A14A` | short amber beam 2 m | |
| rite / glyph | Rite / Glyph | `#5FB0A0` (rite), `#8FC7B8` (glyph) | | thin teal beam 3 m for new Rites | |

**Colour-blind modes** (Settings → Accessibility) swap these tokens AND add a shape cue that is always on: rarity is shown by **corner pips** on item cells and labels (Common 0, Magic 1 ◆, Rare 2 ◆◆, Unique 3 ◆◆◆ + star glyph) and by **label frame style** (Common none, Magic single rule, Rare double rule, Unique stepped deco frame). Modes:
- *Protanopia/Deuteranopia*: magic `#5AA0FF`, rare `#FFE14A`, unique `#FF8AE0` ↔ `#E0E0FF`, positive `#5AA0FF`, negative `#FFB000`.
- *Tritanopia*: magic `#FF6E9C`, rare `#FFFFFF` + bold, unique `#2EE6E6` ↔ `#FF4AA0`, positive `#2EE6E6`, negative `#FF4A4A`.
- Telegraphs in colour-blind modes get hatching patterns (physical = solid edge, eldritch = diagonal hatch, unavoidable = chevrons) — see ART_DIRECTION §1.3.

### 2.3 Fonts (all free; OFL unless stated)

| Role | Font | Licence | Use |
|---|---|---|---|
| Display / logo / screen titles | **Limelight** | SIL OFL 1.1 | Main menu title, screen headers, Eldritch Unique names |
| Deco subtitle / tabs | **Poiret One** | SIL OFL 1.1 | Tab labels, section headers (size ≥ 18 px only — thin) |
| Inscriptional headers (occult) | **Cinzel** | SIL OFL 1.1 | Rite names, Constellation notables, boss name |
| Body text | **EB Garamond** | SIL OFL 1.1 | Dialogue, tooltips body, lore reader |
| UI numerals / labels / settings | **Josefin Sans** | SIL OFL 1.1 | Numbers on orbs, stat sheet, key hints, settings (clean, geometric, 1920s-futura feel) |
| Typewriter documents | **Courier Prime** | SIL OFL 1.1 | Police reports, telegrams, letters typed |
| Newspaper | **Old Standard TT** | SIL OFL 1.1 | *Marrow Harbor Courier* clippings |
| Handwriting | **Pinyon Script** (formal) / **Nothing You Could Do** (scrawl) | SIL OFL 1.1 | Letters, diary entries, the dead man's letter |
| Accessibility font | **Atkinson Hyperlegible** | SIL OFL 1.1 | Replaces EB Garamond + Josefin Sans when "Readable font" is on |

All from Google Fonts (downloadable as TTF, embed licence texts in `Assets/UI/Theme/Fonts/LICENSES/`). Generate UI Toolkit `FontAsset`s (SDF) with ASCII + Latin-1 + typographic quotes/dashes + `★◆◇†‡§¶`.

Sizes (at 1080p, 100 % text scale): body 18 px, small 15 px, tooltip body 17 px, item name 22 px, screen title 40 px, HUD numerals 16 px. Minimum anywhere 14 px. Text scale setting: 80 %–150 %.

### 2.4 Frame motifs
- **Panel frame:** 9-slice. Outer 1 px `ui_line`, 3 px gap, inner 1 px `ui_line_dim` (deco double rule). Corners: **stepped (ziggurat) cut** of 3 steps, 4 px each, with a small engraved sigil (an 8-pointed star whose one ray is longer — the "wrong star", the game's mark).
- **Header bar:** centred title flanked by **chevron fans** (≫ deco sunburst segments) and thin rules running to the edges.
- **Buttons:** rectangle with 45° clipped corners; idle border `ui_line_dim`, hover `ui_line`, pressed fill `ui_bg_hover`, focus ring `ui_line_bright` 2 px. Primary buttons get a small sunburst behind the label on hover.
- **Dividers:** rule — dot — rule, where the dot is a tiny star.
- **Item cell:** dark inset (`ui_bg_raised`), 1 px inner shadow; rarity border on occupied cells; socket/usable status as corner marks.
- **Occult layer:** faint (6 % opacity) constellation line-work and lunar phase marks across large panel backgrounds; subtle noise grain (3 %). Under low sanity this layer becomes more visible and *moves* (§5).
- **Icons:** monochrome line icons (brass on dark), 2 px stroke at 32 px; item icons are rendered 3D thumbnails (auto-generated by an editor script from the item mesh with a fixed 3-point light rig, transparent background, 128×128 per grid cell unit).
- **Cursor:** one cursor for all classes — a brass fountain-pen nib over UI, a thin brass crosshair ring over the world; ring turns `#FF5A1F` over enemies, `ui_safe` over interactables, and shows a small hand-sigil over items.

### 2.5 Motion
- Screen open: 120 ms fade + 8 px rise; close 90 ms fade. Tooltip: instant (0 ms) appear, 60 ms fade-out. Avoid bouncy easing; use `ease-out-cubic`.
- Reduced motion (Accessibility): all screen transitions instant; no idle animations except essential (unique label cycle becomes static two-tone).

---

## 3. Default keybinds

All rebindable (Settings → Controls). Mouse buttons and keys allowed for any action; modifiers (Shift/Ctrl/Alt) allowed as part of a binding.

| Action | Default | Alt default | Notes |
|---|---|---|---|
| Move up / left / down / right | W / A / S / D | Arrow keys | Movement is WASD (camera-relative) |
| Primary skill (Rite slot 1) | Left Mouse | — | Uses the skill toward the cursor; LMB never moves the character (WASD game) |
| Secondary skill (Rite slot 2) | Right Mouse | — | |
| Rite slots 3–6 | Q / E / R / F | — | **Note:** CANON/master prompt list "Q/W/E/R" but W is forward movement. We use **Q, E, R, F** by default. See Objections. |
| Dodge roll | Space | — | |
| Tonics 1–4 | 1 / 2 / 3 / 4 | — | |
| Interact / pick up | Left Mouse on target, or **G** | — | G picks up the nearest highlighted item / talks to nearest NPC |
| Show item labels (hold) | Left Alt | — | Toggle mode in Accessibility (hold-vs-toggle) |
| Inventory | I | — | |
| Character sheet | C | | |
| Rite panel | K | | |
| Constellation (passive tree) | P | | |
| Journal / quests | J | | |
| Map overlay | Tab | | Toggle overlay full map |
| Waypoint map | (only via waypoint interaction) | | |
| Minimap zoom in / out | = / − | | |
| Pause / back | Esc | | |
| Quick-save | none (autosave) | | Saves at zone transition, waypoints, safe havens, quit |
| Screenshot | F12 | | |
| Toggle HUD | Ctrl+H | | |
| Chat log / combat log | L | | Text log of whispers & lore (sanity whispers stored here too) |
| Compare items (hold) | Left Shift | | Shows full comparison against equipped item(s) |
| Stack split | Shift + Left Click | | |
| Quick move (inv ↔ stash / sell) | Ctrl + Left Click | | |
| Destroy item | drag outside panel → confirm | | |

Gamepad (nice-to-have; mapped but not required): left stick move, right stick aim, A/X dodge, RT/LT primary/secondary, RB/LB/Y/B slots 3–6, D-pad tonics, Start pause, Select map.

---

## 4. Screens

Notation: `[ ]` button, `( )` toggle/radio, `<= =>` slider, `#` item cell, `░` filled bar, `|` panel edge. Wireframes are 1920×1080 proportional, not exact.

### 4.1 HUD

```
+--------------------------------------------------------------------------------------------------+
| [Buffs/ailments row: icons 36px, timers]                                       +---------------+ |
| (+Lamp-lit) (Bleed 3s) (Dread x2)                                              |   MINIMAP     | |
|                                                                                |  200x200 px   | |
|     QUEST TRACKER (right, under minimap) ───────────────────────────────────→  |  N ↑  zone nm | |
|                                                                                +---------------+ |
|                                                                                 ▸ The Letter   |
|                          ╔═══════ FATHER JOSIAH CRANE, THE TIDE-BISHOP ═══════╗  - Reach the   |
|                          ║░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒║    hotel (0/1) |
|                          ╚══ phase pips ◆◆◇ ═══════════════════════════════════╝                 |
|                                                                                                  |
|                                                (game world)                                      |
|                                                                                                  |
|                                                                                                  |
|   SANITY  ┌──────────────────────────────────────┐                                              |
|   72 ▾    │░░░░░░░░░░░░░░░░░░░░░░░░░│     │     │ │   <- vertical tick marks at 75/50/25        |
|  Unsettled└──────────────────────────────────────┘                                              |
|  .----.   [1][2][3][4]  [LMB][RMB] [ Q ][ E ][ R ][ F ]                                .----.   |
| ( LIFE )  tonics w/     skill icons 56px with cooldown sweep, Will cost, key hint      ( WILL )  |
|  '----'   charge pips                                                                   '----'   |
|  412/520  ══════════════════════ XP BAR (full width between orbs) ════════════ Lv 7  ══  86/140  |
+--------------------------------------------------------------------------------------------------+
```

Elements and behaviour:
- **Life orb** (bottom-left, 150 px): liquid fill (RT shader: sloshes on damage, surface ripple), number `current/max` beneath (Josefin Sans 16 px, toggle "always / on hover"). Energy-shield equivalent not in slice. Low life (< 30 %): orb pulses, vignette red tinge, heartbeat SFX (`sfx_ui_lowlife_heartbeat`). Damage taken shows a "ghost" layer that drains 0.6 s after the real fill (readable chip damage).
- **Will orb** (bottom-right, 150 px): same, blue. When a skill fails for insufficient Will: orb flashes + `sfx_ui_error_nowill` + short text "Not enough Will" above skill bar (rate-limited 1/s).
- **Sanity meter** (horizontal arc-bar above the life orb's right edge, 360×18 px; reads left-to-right 0→100 with fill from the left): threshold markers at 75 / 50 / 25 as engraved brass ticks with tiny threshold glyphs; current threshold name under the number. Fill colour per threshold (§2.1). Crossing a threshold downward: meter cracks briefly (sprite), name flashes, `sfx_sanity_threshold_down_<threshold>`; a toast near the meter lists newly active **Insight** bonuses in Hue text for 3 s ("Insight: +15 % Eldritch damage"). Crossing upward: soft chime `sfx_sanity_threshold_up`. Sanity drain events tick the meter with a small purple flash at the drop point. Hover: tooltip lists current threshold effects (bonuses & penalties). At Mad, the number occasionally displays a wrong value for 1 frame (accessibility: disabled when Distortion Intensity < 50 %).
- **Skill bar**: 6 Rite slots (LMB, RMB, Q, E, R, F by default — labels show actual bindings). Each 56 px: Rite icon, radial cooldown sweep (dark), cooldown seconds text if > 1 s, Will cost bottom-right (red if unaffordable), key hint top-left. Insight-active Rites get a thin animated Hue rim. Empty slot: dim socket graphic, click opens Rite panel. Drag Rites from Rite panel onto bar to assign.
- **Tonic slots 1–4**: 40×64 px vials, liquid level = charges/max (pips beneath), key hint; using → `sfx_tonic_drink`, slot glows; full-charge sparkle; no charges → greyed + error sound if pressed. Tonic type colours: life red, will blue, sanity bone-white "Laudanum"-style (Items agent names them).
- **XP bar**: full width between orbs, 6 px, segmented into 10 deco segments; hover: "Level 7 — 8 640 / 14 000 XP (61.7 %)". Level-up: bar flashes, banner "LEVEL 8" (Limelight) centre-top for 2 s, `sfx_ui_levelup`, passive point indicator appears (★ pulsing on P-hint at the bar end).
- **Buffs/ailments** (top-left): 36 px icons, buffs brass border, debuffs red border, eldritch debuffs Hue border; timer below, stack count bottom-right. Hover for tooltip. Max 2 rows of 12, then "+N".
- **Boss bar** (top-centre, 900×22 px, appears with boss intro): name in Cinzel, life fill with ghost drain, **phase pips** (3), poise/stagger sub-bar (thin, yellow) beneath when boss has poise. Phase transition: bar shatters & re-forms, phase name subtitle ("II — The Tide").
- **Elite / rare monster bar**: smaller (500 px) top-centre bar when targeting a rare/unique monster, with its affix names ("Drowning", "Hallucinatory").
- **Enemy health bars (world)**: over enemies when damaged; normal: thin white-red, magic: blue name, rare: yellow name + affixes; hallucinations show the same bar (fairness rule is the missing shadow, see ART §7).
- **Minimap** top-right (§4.13), **quest tracker** under it.
- **Interaction prompt**: centre-bottom above skill bar: "[G] Talk — Mrs. Rook" when near.
- **Safe haven indicator**: when inside a lamp-lit area, amber lantern icon in buff row "Lamp-lit: sanity restoring".
- **Damage numbers**: on by default, small (Settings: Off / Crits only / All). Crits larger with ★; eldritch numbers in Hue.
- **Combat text toasts**: "Unseen nearby…" (when Unseen spawn below threshold), item pickup feed bottom-right ("+ Salt of Unmaking ×2") 4 s.

### 4.2 Inventory (I) — 12×5 grid + paper doll

```
|============================== INVENTORY ===============================|
|  +-----------+          +------+          +-----------+                |
|  |           |          | HEAD |          |           |                |
|  | MAIN HAND |  +-----+ | 2x2  | +-----+  | OFF HAND  |                |
|  |   2x4     |  |AMUL.| +------+ |CHARM|  |   2x4     |                |
|  |           |  | 1x1 |          | 1x1 |  |           |                |
|  |           |  +-----+ +------+ +-----+  |           |                |
|  +-----------+  +--+    | BODY |    +--+  +-----------+                |
|                 |RL|    | 2x3  |    |RR|                               |
|  +------+       +--+    |      |    +--+  +------+                     |
|  |HANDS |               +------+          | FEET |                     |
|  | 2x2  |               | BELT 2x1|       | 2x2  |                     |
|  +------+               +---------+       +------+                     |
|------------------------------------------------------------------------|
|  # # # # # # # # # # # #      <- 12 x 5 grid, 52px cells               |
|  # # # # # # # # # # # #                                               |
|  # # # # # # # # # # # #                                               |
|  # # # # # # # # # # # #                                               |
|  # # # # # # # # # # # #                                               |
|------------------------------------------------------------------------|
|  Reagent pouch: [Salt 3][Witch-Glass 1][Star-Metal 0] ...   $ 1,240    |
|  [Sort]                                                 [Close  I/Esc] |
|========================================================================|
```
- Opens as a right-side panel (720 px wide); world remains visible on the left (stash/vendor open on the left when relevant).
- Equipment slots (CANON ids): `main_hand`, `off_hand`, `head`, `body`, `hands`, `feet`, `belt`, `amulet`, `ring_l`, `ring_r`, `charm`. Slot sizes are visual only; any item of the right slot type fits regardless of grid footprint. Two-handed main-hand items grey out `off_hand` (ghosted icon).
- Grid: items occupy w×h cells (Items agent defines footprints). **Interaction:** left-click picks up to cursor (item follows cursor, 80 % opacity), click to place; placing onto exactly one item swaps; hover over grid shows footprint preview (green valid / red invalid / amber swap). Right-click on item: context use (equip, use reagent → enters "apply to" targeting mode with cursor change; read lore item → lore reader). Ctrl+click: quick-equip or quick-move. Shift+click on stack: split dialog. Drag-and-drop also supported (press, move > 6 px, release).
- Reagents go in a dedicated **reagent pouch** row (not grid) — counts only (Items agent may override; if so, they use grid stacks).
- Equipping plays slot-specific sound (`sfx_ui_equip_<category>`); unequip `sfx_ui_unequip`.
- Requirements unmet: item icon tinted red, tooltip lists unmet requirement in `ui_negative`.
- Unidentified items: name "Unidentified <Base>", rarity border, icon with a wax-seal overlay.
- Currency `$` shown as dollars (1928) — Items agent defines coin name; display with thousands separators.

### 4.3 Stash (in hub) — 12×12

```
|============== STASH (The Lamplight Hotel) ==============|   |== INVENTORY ==|
| [Tab 1 ▾][Tab 2][+]          [Sort] [Search: ______ ]  |   |  (as 4.2)     |
|  12 x 12 grid of 44px cells                             |   |               |
|  # # # # # # # # # # # #                                |   |               |
|  ... (12 rows)                                          |   |               |
|  Reagent stash: counts per reagent type                 |   |               |
|=========================================================|   |===============|
```
- Opens on the left, inventory auto-opens on the right. Ctrl+click moves between them. Search highlights matching items (dims others to 25 %), matches name, base, affix text. Tabs: slice ships with **2 tabs** (rename on double-click, colour swatch); `[+]` hidden in slice (logged).
- Stash is shared across characters (save-slot-level shared stash file).

### 4.4 Vendor

```
|============== MR. <VENDOR NAME> — GENERAL GOODS ==============|  |== INVENTORY ==|
| [Buy] [Sell] [Buyback]                    Your money: $ 1,240 |  |               |
|  Buy tab: 12 x 10 grid of vendor stock (price under hover)    |  |               |
|  -----------------------------------------------------------  |  |               |
|  [Identify all: $45]   [Refresh stock: on level-up only]      |  |               |
|  Sell area: drop items here ┌─────────────────┐ Total: +$86   |  |               |
|                             │ sell basket 6x4 │ [Confirm sale]|  |               |
|                             └─────────────────┘               |  |               |
|  Dialogue: [Talk] [Leave]                                     |  |               |
|===============================================================|  |===============|
```
- Buy: click item → if affordable, confirm-less purchase for < 10 % of money, else small confirm modal. Price colour `ui_negative` if unaffordable.
- Sell: Ctrl+click from inventory moves to sell basket; confirm sells all; Buyback holds last 12 items sold this session at sale price.
- Identify: per-item (right-click item while vendor open: "Identify — $5") or "Identify all".
- Sounds: `sfx_ui_vendor_buy`, `sfx_ui_vendor_sell` (coins), `sfx_ui_error_nomoney`.

### 4.5 Rite panel (K) — 6 Rites × 3 Glyph sockets

```
|=========================== RITES ===========================|
|  Slot  Rite                         Glyphs (3 sockets)  Key |
|  [1] (◉ Bone-Lantern Rite  Lv 4)  —  (◇)(◆ Haste)(◇)    LMB |
|  [2] (◉ Drowning Word      Lv 3)  —  (◆ Echo)(◇)(✕)     RMB |
|  [3] (◉ ———— empty ———— )         —  (✕)(✕)(✕)           Q  |
|  [4] ...                                                   E |
|  [5] ...                                                   R |
|  [6] ...                                                   F |
|-------------------------------------------------------------|
|  Rites & Glyphs owned (list, filter: [All][Rites][Glyphs]) |
|  ┌───────────────────────────────────────────┐ Details:     |
|  │ ◉ Salt Ward          Lv 2  (Zealot)       │ name, tags,  |
|  │ ◆ Glyph of Echoes    supports: Spell,AoE  │ cost, cd,    |
|  │ ...                                       │ scaling, next|
|  └───────────────────────────────────────────┘ level preview|
|=============================================================|
```
- Rites are items: they live in this panel's owned list (not the 12×5 grid) — drop a Rite from the grid/ground and it auto-moves here (logged decision, CANON: no gear sockets).
- Drag a Rite into a slot. Drag a Glyph onto a socket; incompatible Glyph → socket shows ✕ red + tooltip "Glyph of Echoes cannot support Bone-Lantern Rite (needs Spell)". Locked sockets (✕ dim) unlock with Rite level (Skills agent defines; default: socket 2 at Rite lv 3, socket 3 at lv 6).
- Rite rows show **Insight** badges in Hue for thresholds where the Rite gains Insight; hover shows "Insight (Fractured): projectiles fork".
- Key column shows current binding; clicking it opens a quick rebind (same as settings).
- Rite XP bar per Rite (thin, under name). Level up via XP — "Rite levelled" toast, `sfx_ui_rite_levelup`.

### 4.6 The Constellation — passive tree (P)

```
|===================== THE CONSTELLATION =====================[X]|
|  Points: ★ 3 unspent  (12 / 16 allocated)     [Undo] [Apply]   |
|                                                                 |
|            .    *         *  ·                                  |
|       *·-----*----✦ (notable)         ·  *                      |
|        \    /      \                       (keystone ✸)        |
|  (SCHOLAR)*          *-----*-----*  ...                          |
|   start   \                 |                                   |
|            *----*     (GUNFIGHTER start)     (ZEALOT start)     |
|                                                                 |
|  [mini-overview  ▭ ] bottom-right       Search: [ ________ ]   |
|  Legend: · minor  ✦ notable  ✸ keystone  ◎ class start         |
|=================================================================|
```
- Full-screen star chart: dark sky background (`#0B1018` → `bruise_deep`), faint real-looking star field, the **wrong star** (Hue) visible at the centre. Rendered: background + nodes + edges into an RT by a dedicated orthographic camera **or** UI Toolkit `generateVisualContent` (Painter2D) — recommended Painter2D for edges + pooled VisualElements for nodes (hit-testing, tooltips, focus) inside a `TransformElement` container (pan = translate, zoom = scale).
- Pan: drag (LMB or MMB), WASD/arrow keys. Zoom: wheel, 0.35×–2.5×, zoom toward cursor. Double-click empty → centre on class start. `Home` key → recentre.
- Nodes: minor 18 px dots, notable 32 px framed stars with icon, keystone 48 px with a deco ring, class start 56 px class sigil. States: unallocated (dim `#5A5F6E`), **allocatable** (connected to allocated; bright outline, gentle twinkle), allocated (filled bone-white with glow; edges between allocated nodes drawn as bright brass lines, others as faint dotted lines), unreachable (very dim).
- Click allocatable → **pending** (amber). `[Apply]` commits (with `sfx_ui_passive_allocate`, constellation line "draws" between stars); `[Undo]` reverts pending. Refunds: right-click allocated leaf node (cost: Reagent or free in slice — Mechanics decides; UI supports "Refund (costs X)" confirm).
- Hover tooltip: name (Cinzel), stats, flavour (EB Garamond italic), for keystones a red "Changes how you play" line. Path preview: hovering an unreachable node highlights the shortest path and shows "Requires N points".
- Search: matches node names/stats; matches pulse with a ring; count shown.
- Mini-overview in corner shows viewport rectangle; click to jump.
- Must "feel big": 100+ nodes in data, the camera starts zoomed at 1.0 on the class start so the rest of the chart is out of frame; faint constellations figures (mythic shapes) drawn behind node clusters.
- Below Fractured sanity: some faint edges briefly draw to nodes that aren't there (cosmetic, disabled by Distortion < 50 %).

### 4.7 Character sheet (C)

```
|=============== CHARACTER ===============|
|  Name: Eleanor Pryce    Level 9          |
|  Occult Scholar        XP 61 %           |
|  [portrait 3D RT]                        |
|-----------------------------------------|
|  Strength   14     Dexterity  18         |
|  Intellect  41                           |
|-----------------------------------------|
|  [Offence] [Defence] [Sanity] [Misc]     |
|   Life            520   Regen 4.2/s      |
|   Will            310   Regen 6.0/s      |
|   Armour 220  Evasion 340  Ward 0        |
|   Resist: Fire 30% Cold 22% Light 15%    |
|           Eldritch 10%  (caps shown /75) |
|   Dodge cd 1.2 s                         |
|   Sanity: 63 (Unsettled) — active        |
|     Insight: +10% dmg, +5% crit ...      |
|     Penalties: whispers, phantoms ...    |
|=========================================|
```
- Every stat row hoverable: tooltip shows formula breakdown (base + flat + increased % + more multipliers) — the stat system exposes `GetBreakdown(statId)`.
- Offence tab shows per-Rite DPS for each slotted Rite (from Skills system).
- Resist values over cap shown as "75 % (+12 % over cap)".

### 4.8 Tooltips (items)

```
┌──────────────────────────────────────────┐   ┌───────────── EQUIPPED ───────────┐
│        ◆◆ WIDOW'S LAST CONFESSION        │   │  (same layout, dimmer, header    │
│           Engraved Revolver              │   │   "Currently Equipped")         │
│ ── ✶ ──────────────────────────────── ✶  │   └──────────────────────────────────┘
│ One Handed Firearm                       │
│ Physical Damage: 14–28                   │
│ Critical Chance: 7.00 %                  │
│ Attacks per Second: 1.60                 │
│ Requires Level 8, 24 Dex                 │
│ ──────────── implicit ─────────────────  │
│ +12 % reload speed                       │
│ ─────────────────────────────────────── │
│ +31 to Accuracy            [P] T3        │   <- affix tier tags: hold Alt to show
│ 42 % increased Physical Damage [P] T2    │      prefix/suffix + tier + roll range
│   (35–44)                                │
│ +18 % Cold Resistance      [S] T4        │
│ Adds 3–7 Eldritch Damage   [S] T5        │   <- Hue-coloured line (eldritch)
│ ─────────────────────────────────────── │
│ "She asked me to keep it loaded."        │   <- flavour, italic, uniques/rares
│ ─────────────────────────────────────── │
│ vs equipped:  DPS 33.6 → 41.2  (+7.6)    │   <- ui_positive / ui_negative
│               Cold Res 0 → +18 %         │
│               Accuracy −14               │
│ Item Level 11            Sell: $34       │
└──────────────────────────────────────────┘
```
- Placement: anchored to the hovered element, prefers right then left; never off-screen; follows no cursor jitter (anchored).
- **Comparison:** always shows a compact "vs equipped" summary (DPS / defence / changed stats, green up / red down). Holding **Shift** shows the full equipped item tooltip(s) side by side (both rings when hovering a ring).
- **Affix tiers:** hidden by default for a clean read; **hold Alt (or Settings: "Always show affix tiers")** to show `[P]`/`[S]`, `T1` (best) … `Tn` and roll range in grey under each line. Tier 1 lines get a tiny ★.
- Header frame per rarity (§2.2 + frame style rules). Unique: animated border, Limelight name, lore line.
- Unidentified: base stats only + "Unidentified — use Witch-Glass or visit a vendor".
- Rite/Glyph tooltips: tags (chips), level, cost, cooldown, damage/effect per level, Insight lines in Hue, "Supports:" list for Glyphs, current compatibility with the Rite under the cursor if dragging.
- Max width 420 px; long tooltips scroll with mouse wheel while Ctrl held (rare).

### 4.9 Ground item labels and beams

```
      ┌─────────────────────┐
      │ ◆◆ Rusted Gaff Hook │      <- rare label: dark bg 80%, yellow text, double rule
      └─────────────────────┘
   ┌──────────────────┐ ┌──────────────┐
   │ Salt of Unmaking │ │ Tonic Flask  │
   └──────────────────┘ └──────────────┘
                 ║
                 ║ (Eldritch Unique beam: 12 m tall Hue column, ignores fog)
```
- Labels appear for all items **on drop** for 8 s, then only rare+/reagents/uniques/quest items remain persistently visible; all labels visible while **Show item labels** (Alt hold/toggle) is active. Setting "Label filter": All / Magic+ / Rare+ (reagents, rites and uniques always shown).
- Label stacking: non-overlapping layout (greedy vertical push, max 8 px offset steps, labels tethered with a 1 px line to their item if displaced > 24 px).
- Hover label → item tooltip; click label → walk is WASD, so clicking a label **picks up if within 3 m**, else shows "Too far" and pings the item's location (WASD game; no click-to-move). Also `G` picks up the nearest label under the cursor or nearest item within 3 m.
- Rarity drop presentation: common — plain drop; magic — small blue glint; rare — 3 m yellow beam for 4 s + `sfx_loot_drop_rare`; unique — 12 m Hue beam persistent + screen-edge arrow if off-screen + `sfx_loot_drop_unique` (a single stinger that cuts through combat via ducking); reagent — `sfx_loot_drop_reagent`; rite — teal beam 3 m + `sfx_loot_drop_rite`.
- Minimap shows rare+ items as small coloured diamonds.

### 4.10 Minimap and full map overlay (Tab)

```
Minimap (top-right, 200 px, rotation: fixed north-up aligned to iso view):
 +-----------------+
 |   ·  ■■■        |   explored area (fog-of-war reveal radius 20 m)
 |  ·  ■ ▲ ■   ◆   |   ▲ player (arrow, facing)   ◆ rare/unique item
 |     ■■■   ⚑     |   ⚑ waypoint  ✦ safe haven  ! quest objective
 |  ✦          →   |   → zone exit with tooltip of destination
 +-----------------+
  Gallows Cut   [−][=]
```
- Minimap: circular-cut deco frame (or square option), shows explored geometry silhouettes (pre-baked per zone: Level Builder exports a top-down mask per zone; fog of war is a revealed-mask RT). Icons: player, NPCs (hub), vendor ($), stash (chest), waypoint, safe haven lamp, quest objective, zone exits, enemies **not shown** (horror — you must look), rare+ loot.
- Full map overlay (Tab): semi-transparent (60 %) full-screen map drawn over the game, non-pausing; scroll-zoom; legend panel; quest markers. Below **Mad** sanity: map occasionally shows a phantom path or mislabels an exit for 2 s (disabled at Distortion < 50 %).

### 4.11 Waypoint map

```
|=================== WAYPOINTS — ACT I ===================|
|   [ engraved sea-chart of Essex County coast ]           |
|                                                          |
|   ⚑ Gallows Cut ──── ⚑ Marrow Harbor ──── ⚑ Saltworks    |
|                         │                  │   ⚑ Grey   |
|                     ⚑ Hollow Fields         │     Rock   |
|                         │                                 |
|                     ⚑ St. Brendan's ── ⚑ Star-Cistern    |
|   (locked waypoints shown as dim, unlabeled "???")       |
|   Hover: zone name, level range, quests here, discovered |
|   [Travel]                                 [Close]       |
|==========================================================|
```
- Opened by interacting with a waypoint (a period object: **a lamp-post call box** / telephone pole box — Level designer may change). Current location ringed in amber. Travel: click → `[Travel]` → loading screen. Unknown waypoints are drawn as ink smudges.
- Zones listed by CANON names and ids (`z01_rail_cut` … `z05_cistern`, `z02b_lighthouse`).

### 4.12 Dialogue box

```
+---------------------------------------------------------------------------------+
|  [portrait 3D RT 180px]   DELPHINE ROOK — The Lamplight Hotel          ⟲ Log [L]|
|                            "Mind the salt. Step over it, don't scuff it.        |
|                             Thank you."                                         |
|                                                                                 |
|                            1. ▸ Who sent for me?                                |
|                            2. ▸ What happened at the cut?        (new: ●)       |
|                            3. ▸ [Lore] Ask about the lights at sea   (read: dim)|
|                            4. ▸ Goodbye.                                         |
|                                                         [Space/Click: continue] |
+---------------------------------------------------------------------------------+
```
- Bottom-centre modal, 1200×300 px. Game pauses in hub, **not** in combat zones (dialogue in combat zones is short barks shown as subtitle lines instead).
- Data: reads `design/dialogue/*.json` → `Assets/Data/Dialogue/` lines `{id, speaker, text, emotion, direction, conditions, sets_flags, next, end, choices…}` (fields as currently written by Lore; Lead's DATA_SCHEMA is final). Example text above is from `npc_delphine_rook.json` (`line_rook_001`). Speaker display name from NPC table.
- Text reveal: typewriter 60 chars/s (setting: instant). Click/Space: first completes the line, second advances. Choices selectable by mouse, number keys 1–9, arrows+Enter.
- Choice states: new (dot ●), already explored (dim), quest-advancing (amber ▸), skill/sanity checks (e.g. "[Sanity < 50]" in Hue, only shown when available).
- **VO hook:** when a line is shown, `DialogueService` raises `OnLineShown(lineId)`; `VoicePlayer` plays `VO/<speaker>/<line_id>.ogg` if it exists (Addressables lookup), else nothing (text-only). If VO playing, auto-advance option waits for clip end + 0.4 s. See AUDIO.md §8.
- Sanity whispers: at Fractured/Mad, 1 word in 40 may be replaced by a whisper word in Hue for 0.5 s then restored (cosmetic; disabled at Distortion < 25 %). Never alters choice text.
- Subtitles for barks/ambient VO: bottom-centre, speaker name in colour, 2 lines max, background box 60 % (setting).
- History/log (`L`) keeps all dialogue lines read.

### 4.13 Quest tracker & Journal (J)

Tracker (HUD, under minimap, max 3 quests pinned, 320 px):
```
 ▸ The Dead Man's Letter               (main, amber)
   – Speak to Mrs. Rook at the Lamplight Hotel
 ▸ Salt in the Wound                   (side, bone)
   – Recover cannery ledgers (2/3)
```
Objective complete: line strikes through with ink animation, `sfx_ui_quest_update`; quest complete: banner + `sfx_ui_quest_complete`.

Journal:
```
|========================== JOURNAL ===========================|
| [Quests] [Lore] [Bestiary] [Log]                              |
|  ACT I                            | THE DEAD MAN'S LETTER     |
|   ▸ The Dead Man's Letter  (main) | (handwritten-style summary)|
|   ▸ Salt in the Wound      (side) | Objectives:               |
|   ✓ A Light on Grey Rock   (done) |  ✓ Arrive in Marrow Harbor|
|                                   |  ▸ Speak to Mrs. Rook     |
|  [Pin to tracker]                 | Rewards: ★ passive point  |
|===============================================================|
```
- Lore tab = list of collected lore pickups grouped by zone (opens Lore reader). Bestiary: enemies seen with a sketch-style render and notes (unlocks by kills; cosmetic). Log: whispers & dialogue history.

### 4.14 Lore reader

```
|======================================================|
|  ◂ prev        Letter — "To whoever opens this"  next ▸|
|  ┌────────────────────────────────────────────────┐  |
|  │ (paper texture, document style per type:        │  |
|  │  letter=handwriting, newspaper=columns,         │  |
|  │  typed report=Courier Prime, journal=script)    │  |
|  │                                                 │  |
|  └────────────────────────────────────────────────┘  |
|  [Aa readable font]   [Read aloud: VO if present]  [Close] |
|======================================================|
```
- Pauses the game. Document types: `letter`, `newspaper`, `typed`, `journal`, `book_page`, `inscription` (data field). "Readable font" toggle swaps to Atkinson Hyperlegible on plain paper (handwriting can be hard to read — always offered).
- Forbidden documents (sanity cost on read): first read shows warning "Reading this will cost Sanity (−8)". [Read] / [Close]. Text partly scrambled with Hue glyphs that resolve as you read (cosmetic reveal 1.5 s).

### 4.15 Main menu

```
+--------------------------------------------------------------+
|                                                              |
|        (live 3D scene: Marrow Harbor from the sea at night,  |
|         fog, lighthouse beam, the Star's glow on horizon)    |
|                                                              |
|              P R O J E C T   D R O W N E D   S T A R         |   (Limelight, brass)
|                     ─── ✶ ───                                |
|                      Continue  (Eleanor Pryce, Lv 9, Saltworks)|
|                      New Character                          |
|                      Load Character                         |
|                      Settings                               |
|                      Credits                                |
|                      Quit                                   |
|                                                v0.1 slice   |
+--------------------------------------------------------------+
```
- Continue hidden if no save. Load Character: list of characters (name, class, level, zone, play time, last played) with delete (confirm modal with a 2 s hold-to-delete button).
- Music `mus_menu`. Hover `sfx_ui_hover`, click `sfx_ui_click`.

### 4.16 Character creation

```
+--------------------------------------------------------------------+
|                         CHOOSE YOUR CALLING                         |
|  +----------------+   +----------------+   +----------------+       |
|  | OCCULT SCHOLAR |   |   GUNFIGHTER   |   |     ZEALOT     |       |
|  | [3D model RT,  |   | [3D model RT]  |   | [3D model RT]  |       |
|  |  idle anim]    |   |                |   |                |       |
|  |  INT           |   |  DEX           |   |  STR           |       |
|  +----------------+   +----------------+   +----------------+       |
|  Selected: Occult Scholar                                           |
|  "A professor who read one book too many..." (backstory hook)       |
|  Playstyle: ranged spells, curses, minor summons.                    |
|  Sanity: gains the most from low sanity.   Difficulty: ●●●○         |
|  Signature: <Classes agent signature mechanic>                       |
|  Name: [ ____________________ ]  [🎲 period name]                   |
|  [Back]                                              [Begin]         |
+--------------------------------------------------------------------+
```
- Class cards: hover plays a short class sting `sfx_ui_class_<class_id>`; selected card lifts, others dim. Model RT shows class silhouette with idle; light swings across.
- Name: 2–20 chars, letters, spaces, apostrophes, hyphens; random button picks a period-appropriate name (list from Lore). Begin disabled until name valid. Duplicate names allowed (save files keyed by GUID).
- No appearance customisation in slice (logged). Gender/appearance variant: 2 presets per class if Character Artist delivers; else hidden.

### 4.17 Pause menu (Esc)
```
        ┌──────── PAUSED ────────┐
        │  Resume                │
        │  Settings              │
        │  Controls (keybind ref)│
        │  Journal               │
        │  Save & Quit to Menu   │
        │  Save & Quit to Desktop│
        └────────────────────────┘
```
- Pauses simulation (timeScale 0, audio: duck music −6 dB and low-pass world SFX at 800 Hz). Background: blurred + desaturated game frame.

### 4.18 Settings

Tabs: **Graphics | Audio | Controls | Gameplay | Accessibility**. Apply on change except resolution/display mode which ask "Keep these settings? (15 s)". `[Reset tab to defaults]`. Persisted to `settings.json` in persistent data path.

**Graphics**
```
 Quality preset       [ Low | Medium | High | Custom ]
 Display mode         [ Fullscreen | Borderless | Windowed ]
 Resolution           [ 1920 × 1080 ▾ ]       Render scale <=====|==> 100 %
 Upscaling            [ Off | DLSS | FSR2 | TAAU ] (only those supported)
 VSync                ( ) Off  (•) On
 Frame rate cap       [ 30 | 60 | 120 | 144 | Unlimited ]
 Brightness (gamma)   <====|====>   [calibration image]
 --- Advanced (sets preset to Custom) ---
 Shadow quality       [ Low | Medium | High ]
 Volumetric fog       [ Low | Medium | High ]
 Screen-space reflections [On/Off]   SSAO [On/Off]   SSGI [On/Off]
 Texture quality      [ Half | Full ]
 Anti-aliasing        [ Off | FXAA | SMAA | TAA ]
 Motion blur          [On/Off] (default Off)
 Film grain           [On/Off]
 Damage numbers       [ Off | Crits only | All ]
```
Presets map to HDRP Quality levels (Low / Medium / High assets).

**Audio**
```
 Master    <========|==> 80
 Music     <======|====> 60
 SFX       <========|==> 80
 Ambience  <=======|===> 70
 UI        <======|====> 60
 Voice     <=========|=> 90   (for future VO)
 Sanity audio effects <=====|=> 100 %   (whispers/tinnitus/heartbeat intensity, min 25 %)
 Mute when unfocused  [On]
 Output   [Stereo | Headphones (binaural-ish HRTF off/on) ]
```
Sliders map to AudioMixer exposed params (dB = 20·log10(v), v ∈ [0.0001, 1]).

**Controls** — keybind list grouped (Movement, Skills, Tonics, Interface). Each row: action, primary binding, secondary binding, `[Reset]`. Click binding → "Press a key… (Esc to cancel, Backspace to clear)" using `InputActionRebindingExtensions.PerformInteractiveRebinding`; conflicts show a modal "E is already bound to Rite slot 4. Swap?" [Swap] [Cancel]. Bindings saved as overrides JSON (`SaveBindingOverridesAsJson`). Mouse sensitivity not needed (cursor-based).

**Gameplay** — show item labels default filter; auto-pickup reagents (on/off); dialogue text speed; minimap shape; confirm on unique destroy; tutorial hints.

**Accessibility**
```
 Distortion intensity      <====|======> 100 %   (0–100; screen/UI/audio sanity distortion)
 Flashing reduction        [On/Off]   (clamps lightning, muzzle flashes, Breakdown strobe)
 Camera shake              <=====|====> 100 %
 Text size                 [ 80 % | 100 % | 120 % | 150 % ]
 Readable font             [On/Off]   (Atkinson Hyperlegible)
 Colour-blind mode         [ Off | Protan/Deutan | Tritan ]  (rarity + telegraphs + Hue hatching)
 Hold vs toggle:  Show labels [Hold|Toggle]   Compare [Hold|Toggle]   Channelled skills [Hold|Toggle]
 Subtitles / bark text     [On/Off]   Subtitle background <==|==> 60 %
 Reduce motion (UI)        [On/Off]
 Hallucination tell boost  [On/Off]   (phantoms get a subtle dotted outline in addition to no-shadow)
 Damage-number size        [ S | M | L ]
```
Preview pane at right shows a sample HUD with current distortion and colour-blind choices applied.

### 4.19 Death screen
```
+------------------------------------------------------------+
|        (screen drains to greyscale, water rises over view) |
|                                                            |
|                 Y O U   H A V E   D R O W N E D            |  <- varies: "You Have Fallen" (physical),
|                                                            |     "Your Mind Is Elsewhere" (eldritch)
|        Slain by: Tide-Brute (Rare) — Crushing Blow         |
|        Lost: 10 % of XP toward next level                  |  <- Mechanics owns the penalty; UI shows it
|                                                            |
|        [ Resurrect at last safe haven ]                    |
|        [ Resurrect at zone entrance ]                      |
|        [ Quit to menu ]                                    |
+------------------------------------------------------------+
```
- 1.5 s delay before buttons are clickable (avoid misclicks). Music cue `mus_death_sting`. Death recap: last 5 damage instances on hover ("Recap").

### 4.20 Breakdown overlay (sanity 0)
- Not death. Duration defined by Mechanics (UI assumes 4–6 s).
- Visual: screen edges close in with black ink tendrils (vignette 0.75), colour inverts towards bruise/Hue for 0.3 s at onset (flash reduced to a 1.0 s fade with Flashing Reduction), HUD elements **detach and drift** 10–30 px and rotate ±3° (springs back afterwards), skill bar locks (icons cracked with chain overlay — indicates loss of control), centre text in Cinzel: **"BREAKDOWN"** then a random line from Lore's breakdown list (e.g. "THE STARS ARE WRONG").
- Audio: `sfx_sanity_breakdown_onset` + music hard-cut to `mus_breakdown_layer` (AUDIO §6).
- End: tendrils retract, HUD snaps back with `sfx_sanity_breakdown_recover`, sanity meter refills to the reset value with a visible penalty debuff icon ("Shaken" — Mechanics names it).
- Distortion 0 %: only a vignette, the BREAKDOWN text, chain overlay on skill bar, and audio (mechanic preserved).

### 4.21 Loading screen
```
+-----------------------------------------------------------+
|  [Full-bleed illustration: zone key art render or         |
|   engraved-style vignette for the destination zone]       |
|                                                           |
|  THE SALTWORKS WHARF                       (Limelight)     |
|  Level 3–6                                                |
|  "The canneries never stopped. Nobody works them."        |
|                                                           |
|  Tip: Lamp-lit areas restore Sanity.                       |
|  ▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░  (deco segmented progress bar)       |
+-----------------------------------------------------------+
```
- Async scene load (`SceneManager.LoadSceneAsync` with Addressables). Tips from a tips table; sanity-flavoured tip if last sanity < 50. Minimum display 0.8 s to avoid flashing.

---

## 5. Sanity UI distortion effects (by threshold)

All effects scale by `distortion = Settings.DistortionIntensity (0–1)`. Effects marked **(M)** are mechanic-bearing information and are **never** removed — only their visual intensity scales.

| Effect | Lucid | Unsettled | Fractured | Mad | Breakdown |
|---|---|---|---|---|---|
| Vignette (bruise tint `#2B1F33`) | 0.25 | 0.30 | 0.38 | 0.48 | 0.75 |
| UI wobble (RT composite, sine-noise UV offset, px) | 0 | 0.5 | 1.5 | 3 | 8 |
| UI chromatic split (px) | 0 | 0 | 1 | 2.5 | 5 |
| Panel background occult layer opacity | 6 % | 8 % | 12 % (slow drift) | 18 % (crawl) | 25 % |
| Whisper text in UI (word swaps in dialogue/tooltips flavour, never numbers or choices) | — | — | 1 / 60 words | 1 / 25 words | n/a |
| Fake toasts ("Something is behind you", false pickup "+ Eldritch Unique") | — | — | rare (1 / 3 min) | 1 / 90 s | — |
| Minimap / map lies (phantom exit for 2 s) | — | — | — | 1 / 2 min | — |
| Sanity number glitch (1 frame wrong) | — | — | — | yes | — |
| Phantom enemy bars (hallucinations have normal bars **(M)**) | — | yes | yes | yes | — |
| Unseen indicator toast **(M)** "Unseen stir…" | — | when unlocked by threshold | yes | yes | — |
| Screen-edge ink tendrils | — | — | faint at corners | stronger | full |
| Insight badges on Rites **(M)** | — | yes | yes | yes | — |

- Fake toasts and map lies are disabled entirely when distortion < 50 %; whispers disabled when distortion < 25 %.
- Flashing Reduction caps any UI flash to ≤ 3 per second and ≤ 30 % luminance change.
- False pickup toasts never affect inventory; the log (`L`) marks them as "(you imagined this)" after the fact — a nice touch and keeps the player from feeling cheated.

---

## 6. Data the UI needs (contracts for programmers)

- `IStatReadout`: life/will/sanity current & max, thresholds, `GetBreakdown(statId)`.
- `SanityThresholdChanged(old, new)`, `InsightBonusesChanged(list)`.
- `IInventoryGrid` (w, h, items with footprint & position, `CanPlace`, `Place`, `Swap`), `IEquipment` (slot ids per CANON).
- `ItemView` DTO: name, base, rarity id, ilvl, requirements, implicit lines, affix lines `{text, kind: prefix|suffix, tier, range_min, range_max, isEldritch}`, flavour, icon address, footprint.
- `ComparisonService.Compare(item, equippedSlots) → list of {statId, before, after}`.
- `IRitePanel` 6 slots × 3 glyph sockets, compatibility check API.
- `IPassiveTree` nodes {id, pos (chart coords), type, stats, edges}, allocation state, `CanAllocate`, `Allocate`, `Refund`.
- `DialogueService.OnLineShown(lineId)`; quest events `QuestUpdated(questId, objectiveId)`.
- Zone map masks: `Assets/Art/Maps/<zone_id>_mask.png` + world bounds.

---

## 7. Objections to canon

1. **Q/W/E/R vs WASD.** The master prompt lists skills on "Q/W/E/R" while also using WASD movement — W cannot do both. Default skill keys here are **Q / E / R / F** (all rebindable). The HUD labels always render the actual bindings, so this is a data/default change only.
2. None other.
