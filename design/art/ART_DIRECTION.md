# ART DIRECTION — Project Drowned Star

> **Since 23 December 2026 `ART_BIBLE.md` in the project root decides how things look** (shapes, palette, the Hue, bodies, classes and gear).
> This file stays valid for the technical parts: light units, file names, bone names, budgets, zones.


Owner: Art Director (merged role: Art / UI-UX / Audio). Binding inputs: `design/CANON.md`, `swarm/ARPG_SWARM_PROMPT.md` §1, §3, §4, §12.
Consumers: 3D Character Artist, Environment & Props Artist, Animator, VFX & Shaders, Level Builder, UI Programmer, Performance.

Companion files:
- `design/art/procedural_textures.py` — headless Blender script that bakes every procedural material in §4.3 to PNG texture sets (use when CC0 downloads are blocked).
- `design/ui/UI_SPEC.md` — UI style (Art Deco meets occult) reuses the palette tokens defined here.

---

## 0. The one-line brief

**"A wet daguerreotype of 1928, and something in it is the wrong colour."**

Everything human is muted, damp, heavy, period-accurate and physically plausible. Everything from Outside is lit by **the Hue** — a colour the eye cannot settle on — and breaks one physical rule at a time. The contrast between the two is the whole look. If a screenshot has more than ~3 % of its pixels in the Hue, it is overused.

Pillars:
1. **Realism first.** PBR, physically based light units, real-world scale (1 unit = 1 m), plausible wear. No stylised outlines, no hand-painted lighting.
2. **Lamp light pushes back darkness.** The player should always read lamps as safety. Warm (1800–2700 K) = human; cold blue moonlight = indifferent nature; the Hue = Outside.
3. **Wet.** Almost every exterior surface is damp. Puddles, drips, salt rime, sea fog.
4. **Readable at isometric distance.** Camera sits ~14–18 m from the player at 50° pitch. Silhouettes, value contrast and telegraph colours must read at ~120 px character height on 1080p.
5. **Wrongness is specific.** Outside things are wrong in a deliberate, catalogued way (§7), not just "slimy".

---

## 1. Palette

All hex values are sRGB, for albedo/UI authoring. Albedo values must stay inside the PBR-valid range (darkest non-metal albedo ≥ sRGB 30, brightest ≤ sRGB 240) — the swatches below obey this unless marked *UI/emissive only*.

### 1.1 Core world palette

| Token | Hex | Use |
|---|---|---|
| `sea_black` | `#0E1A1C` | Deep water, night shadows, UI base background (*UI only — too dark for albedo*) |
| `sea_deep` | `#1F3A3D` | Harbour water albedo tint, wet slate, oilskin dark |
| `sea_green` | `#3E5F57` | Weathered paint, verdigris shadows, fisherman oilskins |
| `sea_foam` | `#7E9C8E` | Faded trim paint, salt-washed wood highlights |
| `verdigris` | `#5C8A7A` | Copper roofs, bronze fittings, church bells |
| `kelp` | `#3B4A2A` | Seaweed, rotten rope, moss |
| `rust_deep` | `#4A2419` | Heavy rust in crevices, dried blood |
| `rust` | `#8A4A2B` | Rusted iron, rail, chains, ship hulls |
| `rust_bright` | `#B46A3C` | Fresh flaking rust edge, brick |
| `sepia_dark` | `#3A2C20` | Wet timber, leather, mud |
| `sepia` | `#6E5640` | Clapboard (unpainted), wool coats, dry rope |
| `sepia_light` | `#B49C7A` | Paper, plaster, sun-faded canvas |
| `bone` | `#D8CDB4` | Newsprint, bone, tallow candles, UI body text |
| `bruise_deep` | `#2B1F33` | Night sky zenith, deep shadow tint, Unseen silhouettes |
| `bruise` | `#4C3557` | Dusk sky, rotten fruit, faded velvet, curse VFX base |
| `bruise_light` | `#7A6283` | Mist highlights at dusk, lilac decay |
| `lamp_amber` | `#E8A14A` | *Emissive/UI only.* Gas lamp glow, safe-haven UI, Will orb rim |
| `ember` | `#C8502A` | *Emissive/UI only.* Fire, burn ailment |
| `blood` | `#6B1A1A` | Blood albedo (wet: roughness 0.15) |

### 1.2 The Hue (the impossible accent)

The Hue is the light of the Drowned Star. It is **not one colour**; it is a rendering behaviour. For data, UI fallback and colour-picking it has a **reference hex**:

| Token | Hex | Notes |
|---|---|---|
| `hue_ref` | `#C6FF3A` | Reference ("the Hue" when one value is unavoidable, e.g. text, colour-blind mode fallback) |
| `hue_a` | `#B8FF2E` | Acid chartreuse — cycle stop 1 |
| `hue_b` | `#E040FF` | Ultraviolet magenta — cycle stop 2 |
| `hue_c` | `#2EF7D0` | Phosphor cyan-green — cycle stop 3 |
| `hue_shadow` | `#1A0F24` | What the Hue's light "casts" in shadow (shadows go violet-black, not neutral) |

**Emissive intensity (HDRP, Emission set in EV100 on the Lit/Unlit shader):**
| Context | EV100 | Notes |
|---|---|---|
| Small accents (eyes, veins, glyph inscriptions on items) | 7 – 8 | Should bloom slightly at night, barely at dusk |
| Colour-touched flora / fungus / growths | 8 – 9 | Pulses ±0.75 EV on a 3.1 s period (deliberately not a musical tempo) |
| Eldritch skill VFX cores | 10 – 11 | Short-lived; bloom carries them |
| Star fragment (z05 boss arena) | 13 | The brightest thing in the game; exposure must not adapt to it (see §2.7) |
| Eldritch Unique item ground beam | 9 | See UI_SPEC §ground labels |

**How the Hue is rendered (Shader Graph sub-graph `SG_Hue`, owner VFX & Shaders):**
1. **Hue cycle in OKLab, not HSV.** Interpolate `hue_a → hue_b → hue_c → hue_a` in OKLab/OKLCh so lightness stays constant (no brightness pumping). Cycle phase = `time * 0.07 + worldPos.y * 0.15 + noise3D(worldPos * 0.4) * 0.6`, so adjacent surfaces disagree about what colour they are.
2. **View-dependent shift.** Add `0.25 * (1 - saturate(dot(N, V)))` to the phase — the colour changes as you walk past it (thin-film / iridescence feel). Optionally drive HDRP Lit "Iridescence" mask = 1 with thickness from the same phase.
3. **Local chromatic aberration.** Surfaces/VFX tagged `Hue` write a mask into a custom buffer (HDRP Custom Pass, `DrawRenderers` into a `R8` mask). A full-screen Custom Pass after post-process offsets R and B channels radially by `mask * 0.004 * (1 + sanityFactor)` screen units. Global CA from Volume stays ≤ 0.05 — the CA belongs to the Hue, not the camera.
4. **It ignores fog.** Hue materials use `Fog: off` (Unlit) or are rendered in the After Post-process / transparent "no fog" path so they stay saturated through volumetric fog that greys everything else. This is the single strongest "wrong" cue.
5. **Its light lies.** Real-time Light components near Hue sources use a **different** colour from the emitting surface: surface cycles chartreuse→magenta, but the light it casts is fixed `#7B3CFF` (violet) at low intensity, and shadows tint `hue_shadow`. The player's eye notices the mismatch subconsciously.
6. **Micro-jitter.** Vertex offset of 0–2 mm at 23 Hz on Hue-emissive geometry (hash-based, not sine) — a shimmer that reads as heat haze on a cold object.
7. **Colour-blind and accessibility fallback.** With Distortion Intensity < 25 % (settings), CA and jitter scale down; the cycle remains. In colour-blind modes the Hue is additionally marked with a fine 45° hatch pattern overlay (screen-space, 6 px) so it never depends on hue alone.

### 1.3 Gameplay signal colours (must stay distinct from world palette)

| Signal | Hex | Notes |
|---|---|---|
| Enemy telegraph — standard | `#FF5A1F` (orange-red) | Ground decals fill from edge to centre over wind-up |
| Enemy telegraph — eldritch | `hue_ref` cycle + hatching | Eldritch attacks also drain sanity — must look different |
| Enemy telegraph — unavoidable / boss slam | `#FFFFFF` core, `#FF2E2E` rim | Brightest decal in game |
| Player AoE indicators | `#E8D8A8` | Thin bone-white rings |
| Hallucination tint | `#9A8FB0` at 60 % opacity, desaturated | Phantoms are subtly less "solid" (see §7.5) |
| Friendly minion outline | `#5FB0A0` | Thin rim, only when occluded |

Rarity colours are defined in `UI_SPEC.md §2.2` and reused by ground beams.

### 1.4 Zone palette biases (colour-grade LUT targets)

| Zone | Shadows | Mids | Highlights | Saturation |
|---|---|---|---|---|
| `z01_rail_cut` | `bruise_deep` | `sepia` | `bone` | −25 % |
| `z00_marrow_harbor` | `sea_black` | `sea_green` | `lamp_amber` | −15 % |
| `z02_saltworks` | `sea_deep` | `sea_green` / `rust` | `sea_foam` | −20 % |
| `z02b_lighthouse` | `sea_black` | `#4E5B63` slate | `#F2E6C8` lighthouse beam | −30 % |
| `z03_hollow_fields` | `bruise` | `#8C8A5A` sick ochre | `hue_a` bleed | −10 % but greens pushed toward grey; Hue is the only saturated green |
| `z04_st_brine` | `bruise_deep` | `verdigris` | candle `lamp_amber` | −20 % |
| `z05_cistern` | `#05080A` | `sea_deep` | Hue | −35 % on everything except Hue |

---

## 2. HDRP lighting recipes per zone

Global setup (all zones):
- **Physically based units.** Sun/moon in lux, local lights in lumens (point/spot) or candela where noted.
- **Exposure:** `Fixed` mode by default (designer-controlled per zone, given in EV100 below), with a narrow `Automatic Histogram` override only in the hub (±0.75 EV range) so walking into the hotel feels like eyes adjusting. Fixed exposure keeps telegraph readability constant.
- **Sky:** Physically Based Sky for exteriors; HDRI Sky for z05 (black, star-less HDRI with very faint wrong constellations — see VFX).
- **Shadows:** Sun/moon cascades 4, max distance 60 m (isometric camera sees ~40 m). Contact shadows on, length 0.15. Local lamp shadows: max 8 shadow-casting lights visible; use shadow update mode `OnDemand` for static lamps.
- **Volumetric fog:** enabled everywhere (it is the look). Values below use HDRP Fog override: *Fog Attenuation Distance* (mean free path, m — lower = denser), *Base Height*, *Maximum Height*, *Albedo*. Volumetric Fog Distance 80 m, Denoising Gaussian, quality Medium (High on the High preset).
- **Screen Space:** SSGI off (cost) except High preset; SSR on for wet surfaces (all presets except Low); SSAO on, intensity 0.8, radius 1.5.
- **Bloom:** intensity 0.15, scatter 0.65, threshold 1.0, dirt texture: faint water spots.
- **Vignette:** 0.25 base, driven up by sanity (see UI_SPEC §sanity distortion).
- **Film grain:** Thin2, intensity 0.15 (0.35 at Mad).
- **Tonemapping:** ACES. Colour grade per §1.4 via LUT + Shadows/Midtones/Highlights.
- **Light temperature (Kelvin) standard table** — all local lights use HDRP "Color Temperature" mode with these values:

| Source | Kelvin | Intensity (typical) | Notes |
|---|---|---|---|
| Candle / tallow | 1850 K | 12 lm | Flicker: Perlin, ±18 %, 3–7 Hz |
| Kerosene lantern (hand / hanging) | 1900 K | 120 lm | Flicker ±10 %, 2–4 Hz |
| Gas street lamp (mantle) | 2000 K | 600 lm, range 9 m | Very slight flicker ±4 % (gas pressure) |
| Gas lamp, interior sconce | 2100 K | 250 lm | — |
| Carbon/early tungsten bulb (1920s electric interior) | 2400 K | 400 lm | Occasional brown-out dip −40 % for 0.2 s |
| Lighthouse lamp (z02b) | 2900 K | 30 000 cd spot, rotating 1 rev / 10 s | Spot angle 6°, volumetric multiplier 4 |
| Locomotive headlamp (z01) | 3200 K | 8 000 cd spot | Volumetric multiplier 3 |
| Firelight / burning debris | 1700 K | 800 lm | Flicker ±25 % |
| Moonlight (directional) | 4100 K *plus* blue tint `#9DB4D6` filter | see per zone | Artistic: cooler than physical |
| Hue light | n/a — RGB `#7B3CFF` | 150–2 000 lm | See §1.2 rule 5 |
| **Safe haven lamp** | 2200 K | 900 lm, range 12 m, *no flicker* | Steadiness = safety. Volumetric multiplier 2 |

### 2.1 `z01_rail_cut` — Gallows Cut (tutorial, dusk into night)
- **Sky/time:** last light of dusk. Sun 4° above horizon, azimuth 255° (WSW), 2 000 lux, temp 2600 K — long red light skimming the cutting walls. Moon not yet.
- **Exposure:** Fixed EV100 **9.0**.
- **Fog:** attenuation 70 m, base height 0 m, max height 12 m, albedo `#8E8494` (lilac-grey). Pools in the cutting floor.
- **Local lights:** stalled locomotive headlamp (3200 K), 3 kerosene lanterns dropped by passengers (1900 K), carriage interiors 2400 K bulbs failing (flicker).
- **Mood:** the last warm light of the human world is going down. Player walks out of the sunlight into the cutting's shadow.

### 2.2 `z00_marrow_harbor` — hub (perpetual early night, wet)
- **Moon:** elevation 38°, azimuth 140° (SE, over the sea), 0.6 lux artistic (physical full moon ~0.25), temp 4100 K + `#9DB4D6`.
- **Exposure:** Automatic Histogram, limits **EV100 3.0 – 4.5**, compensation 0. Hotel interior settles ~EV 3.2.
- **Fog:** attenuation 120 m (light), base height 0 m, max 8 m, albedo `#6F8686` (sea-grey). Extra local Density Volumes over the harbour: attenuation 35 m, albedo `#7A8C8A`.
- **Local lights:** gas street lamps every ~12 m on main streets (2000 K); **The Lamplight Hotel** (safe haven) facade and windows 2200 K steady, the warmest, steadiest light in the act; shop windows 2400 K; dock lanterns 1900 K. The Star's glow on the horizon at sea: emissive card, Hue, EV 6 (far, faint, *always* visible from the hub).
- **Wet:** global wetness 0.7 (see §4.2 wetness system), rain off, drips on.

### 2.3 `z02_saltworks` — Saltworks Wharf (night, heavy sea fog)
- **Moon:** elevation 25°, azimuth 120°, 0.35 lux, 4100 K + `#9DB4D6`. Moon mostly hidden — fog carries the light.
- **Exposure:** Fixed EV100 **2.5**.
- **Fog:** attenuation **28 m** (dense), base height 0 m, max 6 m, albedo `#8FA39C` (salt green-grey), anisotropy 0.6 (forward scattering — lamps get halos). Flooded streets: extra local fog volume attenuation 18 m, max height 1.2 m (ground-hugging).
- **Local lights:** no sodium-vapour lamps (period-wrong). Cannery interiors 2400 K bulbs behind grimy windows; dock gas lamps 2000 K; fish-house braziers 1700 K; mid-zone safe haven lamp 2200 K. Hue: faint emissive in water around drowned enemies (EV 7).
- **Wet:** wetness 1.0, puddle coverage high, rain: light drizzle VFX (optional, Medium+).

### 2.4 `z02b_lighthouse` — Grey Rock Light (stormy night)
- **Moon:** obscured; directional "storm sky" light elevation 60°, 0.15 lux, 6500 K desaturated.
- **Exposure:** Fixed EV100 **1.5** — the darkest exterior; the lighthouse beam (2900 K, rotating, 6° spot, 30 000 cd) is the navigation tool. Lightning flashes: directional 8 000 lux for 0.08 s, 2–4 per minute (respect Flashing Reduction setting: clamp to 800 lux, 0.25 s ramp).
- **Fog:** attenuation 40 m, albedo `#55606A`, max height 20 m (the beam must cut visible shafts).
- **Interior (lamp room):** kerosene 1900 K + the lamp itself; something Hue is in the lens (EV 9).

### 2.5 `z03_hollow_fields` — Thessaly Farm & the Hollow Fields (wrong daylight)
- **Sun:** "afternoon that never ends." Elevation 22°, azimuth 230°, **6 000 lux** (heavily overcast physical day is ~10 000 — kept dim to stay moody), temp **4800 K** — but colour filter `#D8E0B0` (faint sick yellow-green). Shadows tinted `#3A2E48` via Shadows/Midtones/Highlights.
- **Exposure:** Fixed EV100 **11.0**.
- **Fog:** attenuation 90 m, albedo `#B0AC88` (pale ochre), max height 4 m, low ground haze. Near Colour-touched areas, local fog volumes albedo `#C6FF3A` at attenuation 60 m — **the only place fog is tinted by the Hue**; fog there does not obey wind (static while normal fog drifts).
- **Local lights:** farmhouse kerosene lamps 1900 K (lit in daytime — someone is afraid of the dark); Hue lights from the well and orchard (`#7B3CFF`, 400 lm); mid-zone safe haven lamp 2200 K in the barn.
- **Wet:** wetness 0.2 (dry, dusty, grey-ash grass). Vegetation is ashen grey-green; only Hue-touched growths are saturated.

### 2.6 `z04_st_brine` — St. Brendan-by-the-Sea (night, interior candlelight; undercroft)
- **Exterior (graveyard approach):** moon elevation 50°, 0.4 lux, 4100 K + `#9DB4D6`. Fixed EV100 **2.5**. Fog attenuation 45 m, albedo `#7C7A8C`.
- **Nave:** Fixed EV100 **3.5** (exposure volume swap on entry, 1.2 s blend). Hundreds of votive candles 1850 K (use 6–10 real lights + emissive cards for the rest; never > 12 real-time lights in frame). Stained glass: moon through glass → coloured light cookies (`verdigris`, `bruise`, `bone`) — one window has been replaced with something Hue. Fog in nave: attenuation 60 m, albedo `#8C7E6A` (incense).
- **Undercroft:** Fixed EV100 **1.0**. Water to the ankles, Hue reflections from below. Kerosene lanterns 1900 K carried by cultists (real lights on elite only). Mid-zone safe haven lamp 2200 K in the sacristy.
- **Elite arena:** ring of 8 candelabra that are extinguished one by one during the fight (gameplay light).

### 2.7 `z05_cistern` — The Star-Cistern (Act boss)
- **No sun or moon.** Directional light disabled. Ambient from HDRI sky set to near-black (`#05080A`), Indirect Diffuse multiplier 0.4.
- **Exposure:** Fixed EV100 **0.0** — the Star fragment (EV 13 emissive) blooms hard. Exposure must **not** adapt to it: blinding, not readable-by-adaptation, is the point. Bloom threshold raised to 1.5 here so only the Star blooms.
- **Fog:** attenuation 22 m, albedo `#2A3A3C`, max height 30 m (cavern). Hue materials ignore fog (§1.2 rule 4), so the Star reads perfectly clearly through fog that hides everything else.
- **Local lights:** Hue light from the fragment, `#7B3CFF`, 2 000 lm, range 25 m, shadows on (the only shadow caster besides player lamp); drowned congregation's lanterns 1900 K (6 max); **player lantern**: every class carries a small belt lantern in z05 only (point, 2000 K, 180 lm, range 6 m, shadows off) so the player is always readable.
- **Boss phases (lighting script, driven by boss state):**
  - P1 "Sermon": as above.
  - P2 "Tide": water level rises 0.6 m, fog attenuation 16 m, lanterns extinguished, cistern lit only by Hue + player lantern.
  - P3 "Star-Mouth": exposure stays EV 0; Star intensity animates EV 13 → 15; all non-Hue colour desaturated to 15 % via a volume override (saturation −85) — the world drains to greyscale except the Hue and blood.

---

## 3. Camera and readability (for Art + Level)

- Camera: Cinemachine, perspective FOV 30°, pitch 50°, yaw 45° default, distance 16 m (zoom range 12–22 m).
- Character height reference: 1.8 m ≈ 110–130 px tall at 1080p, default zoom.
- Walls/roofs between camera and player: dither-fade (screen-door) to 15 % opacity within a 2.5 m capsule around the camera→player ray. All environment shaders must support the `_OcclusionFade` dither.
- Value rule: player character rim-lit (a dedicated non-shadow-casting "hero rim" point light, 2200 K, 60 lm, offset 1.5 m behind/above relative to camera) so the player never disappears into fog.
- Interactive objects: subtle 1 px bone-white outline on hover only; no persistent outlines.

---

## 4. Materials (PBR)

Shader: HDRP Lit (metallic workflow) unless noted. Texture set per material: `_BaseColor` (sRGB), `_MaskMap` (linear; R = metallic, G = AO, B = detail mask, A = smoothness — **HDRP mask map stores smoothness, so roughness targets below are converted: smoothness = 1 − roughness**), `_Normal` (tangent-space, OpenGL convention / Y+, which is what Unity expects), optional `_Height` for tessellation/parallax (cobbles only, High preset).

### 4.1 Material list with targets

| Material id | Albedo (sRGB avg) | Roughness dry | Roughness wet | Metallic | Notes |
|---|---|---|---|---|---|
| `mat_cobble_wet` | `#4C4A46` stones, `#2E2B27` mortar | 0.55 stones / 0.85 mortar | 0.12 stones / 0.35 mortar, puddles 0.02 | 0 | Granite setts, 0.12×0.2 m; puddles fill low points (height < 0.3) |
| `mat_clapboard_weathered` | `#7E7A70` faded white paint over `#6E5640` bare wood | 0.80 paint / 0.70 wood | 0.45 / 0.40 | 0 | Boards 0.15 m exposure; peeling paint mask; salt streaks under sills |
| `mat_clapboard_painted_green` | `#3E5F57` | 0.75 | 0.40 | 0 | Shopfronts, trim |
| `mat_iron_rusted` | `#8A4A2B` rust, `#3C3B3A` bare | 0.85 rust / 0.35 bare | 0.60 / 0.15 | 0 rust / 1 bare | Metallic is **binary by mask** — never 0.5 |
| `mat_iron_painted_black` | `#26272A` | 0.55 | 0.25 | 0 (paint) / 1 at chips | Gas lamp posts, railings |
| `mat_brass_tarnished` | `#9A7B45` | 0.45 | 0.25 | 1 | Lamps, instruments, bullet casings; verdigris in cavities |
| `mat_copper_verdigris` | `#5C8A7A` patina / `#B06A48` copper | 0.75 / 0.30 | 0.45 / 0.15 | 0 patina / 1 copper | Church roof, bells |
| `mat_oilskin` | `#B48A2E` (classic yellow) or `#3E5F57` | 0.30 | 0.10 | 0 | Fishermen's slickers; strong creases in normal; specular sheen |
| `mat_wool_coat` | `#3A3630` charcoal / `#5B4B3A` brown tweed | 0.92 | 0.80 | 0 | HDRP Fabric shader (Cotton/Wool), fuzz tint `#8A8070`; tweed via weave detail map |
| `mat_wool_knit` | `#4C4A52` | 0.95 | 0.85 | 0 | Fisherman's sweaters, cable-knit normal |
| `mat_leather_worn` | `#3A2C20` | 0.55 (scuffs 0.75) | 0.30 | 0 | Holsters, boots, belts, book bindings |
| `mat_linen_cotton` | `#C9BFA8` | 0.85 | 0.65 | 0 | Shirts, sails, bandages (HDRP Fabric Cotton) |
| `mat_wood_dock_wet` | `#4A3E32` | 0.75 | 0.30 | 0 | Pilings, decking, barnacles at waterline |
| `mat_brick_red` | `#7A3E2C` | 0.85 | 0.50 | 0 | Cannery, mill, efflorescence (white salt bloom) on lower 0.5 m |
| `mat_slate_roof` | `#3A4044` | 0.60 | 0.20 | 0 | — |
| `mat_plaster_stained` | `#B49C7A` | 0.90 | 0.70 | 0 | Interiors, water damage tide-lines |
| `mat_glass_grimy` | tint `#C8D0C8`, alpha 0.35 | 0.25 (dirt 0.7) | 0.05 | 0 | HDRP Lit transparent, refraction off (cost) |
| `mat_skin_human` | per character | 0.45 – 0.55 | — | 0 | HDRP **Subsurface Scattering** diffusion profile `Skin` |
| `mat_skin_drowned` | `#7E8E86` mottled with `#4C3557` | 0.25 (slick) | — | 0 | SSS profile `DrownedSkin` (short, green-shifted); wet gloss always; specks of Hue in veins (emissive mask) |
| `mat_flesh_wrong` | `#6B4A55` | 0.2 – 0.9 noise-varied | — | 0 | Outside flesh: roughness varies in high-frequency noise so it never reads as one material |
| `mat_chitin_eldritch` | `#1A1420` | 0.15 | — | 0 | HDRP Lit **Iridescence** mask 1, thickness 0.6 – 0.9 (oil-slick) |
| `mat_hue_emissive` | Hue (shader-driven) | 0.4 | — | 0 | `SG_Hue` sub-graph, §1.2 |
| `mat_water_harbour` | n/a | 0.05 | — | 0 | HDRP Water System (Ocean, low wind 4 m/s) for open sea; custom Shader Graph for flooded streets (cheaper). Absorption `#1F3A3D` at 2 m depth |
| `mat_salt_crust` | `#D8D2C4` | 0.90 | 0.60 | 0 | Saltworks; detail decal |
| `mat_paper_aged` | `#D8CDB4` | 0.90 | 0.80 | 0 | Lore pickups, posters |

### 4.2 Wetness system (shared shader feature)
- Every exterior Lit material includes the `SG_Wetness` sub-graph: inputs `_Wetness` (global, per zone via Volume-like `WetnessController`), `_PuddleMask` (from height + world-space noise), `_Porosity` (per material: cobble 0.5, wood 0.7, metal 0.0, fabric 0.9).
- Wet result: albedo darkened by `lerp(1, 0.6, porosity * wetness)`, roughness `lerp(dry, wet, wetness)`, puddles roughness 0.02 + flat normal + ripple normal (rain on).
- Vertical surfaces: drip streaks (world-space vertical flow map), wetness ×0.6.

### 4.3 Procedural texture recipes (Blender Python fallback)

Use when CC0 sources (ambientCG, Poly Haven) are unreachable. The full runnable script is `design/art/procedural_textures.py` (headless: `blender -b -P design/art/procedural_textures.py -- --out Assets/Art/Textures/Procedural --res 2048 --materials all`). It builds a node tree per material, bakes BaseColor / Roughness / Metallic / Normal / Height / AO with Cycles onto a 1×1 m plane (seamless — every noise is sampled on a 4D torus mapping or through `Texture Coordinate > Object` with periodic tiling wrappers), then packs Unity HDRP MaskMaps (R metal, G AO, B detail, A smoothness) using numpy.

Recipes (node logic summary — the script is authoritative):

| Material | Structure | Colour | Roughness | Normal/height |
|---|---|---|---|---|
| Wet cobblestone | Voronoi F1 (scale 6, randomness 0.85) → *Distance to Edge* gives mortar lines (threshold 0.06); per-cell random from Voronoi Color drives stone tint variation | Stones: ColorRamp `#3F3D39`→`#5B5750` by cell random; mortar `#2E2B27`; Musgrave (fBm, scale 25) grime overlay ×0.15 | Stones 0.55, mortar 0.85; puddle mask = low-freq noise (scale 1.5) > 0.62 AND height < 0.35 → 0.02 | Height = smoothstep of edge distance (domed stones) + noise 40 detail ×0.1 |
| Weathered clapboard | Wave texture (bands, Y, scale 6.67 → 0.15 m boards) + Brick texture for board end joints; wood grain = Wave (rings, distortion 8) stretched X×20 | Paint `#7E7A70` over wood `#6E5640`; peel mask = Noise(scale 8, detail 10) > 0.58 with edge-of-board bias | Paint 0.8, wood 0.7 | Board overlap bevel from band gradient (sawtooth), grain bump 0.05 |
| Rusted iron | Base plate + Musgrave (ridged multifractal, scale 5) rust mask; pits = Voronoi F1 small (scale 60) thresholded | Bare `#3C3B3A`; rust ramp `#4A2419`→`#8A4A2B`→`#B46A3C` | Rust 0.85, bare 0.35 | Rust raises 0.5 mm, pits −0.8 mm |
| Oilskin | Noise (scale 3, detail 2) large folds + Wave (bands, distortion 3) creases | Flat `#B48A2E` with darker crease AO ×0.7, wear lighter at ridges | 0.30 base, 0.45 at worn ridges | Folds from noise → bump 0.4 |
| Wool / tweed | Two Wave textures at 0° and 90° (bands, scale 120) multiplied = weave; Noise (scale 400) fibre fuzz | Base `#3A3630`, tweed flecks: Voronoi (scale 200) random colour mix 8 % `#8A4A2B`, `#5C8A7A` | 0.92 ± 0.03 | Weave bump 0.08; Unity side: HDRP Fabric Wool + fuzz |
| Salt crust | Voronoi cracks + Noise | `#D8D2C4` → `#A8A090` | 0.9 | Crystalline Voronoi bump |
| Plaster stained | Noise + gradient Y tide-lines (sin bands where world Z < 1 m) | `#B49C7A`, stains `#6E5640` | 0.9 | Low |

---

## 5. Period references (1928, New England coast)

Ground truth for all modellers. No anachronisms after 1929; nothing earlier than ~1880 unless it is old and decaying (which much of Marrow Harbor is).

**Vehicles**
- Ford Model T (1908–27; still the most common car in 1928) — black, tall, spoked wheels, often mud-caked; a **Model A** (new for 1928) as the "rich man's" car in the hub.
- Ford Model TT truck (flatbed, fish crates), a 1920s delivery van with hand-painted lettering ("HURD CANNING CO. — MARROW HARBOR").
- Horse-drawn carts still common in a poor fishing town.
- Rail: 4-4-0 or 2-6-0 steam locomotive (z01 stalled train), wooden passenger coaches with clerestory roofs, a caboose; telegraph poles along the cut.
- Sea: Gloucester-style wooden fishing schooners, dories, a rusting steam trawler, lobster boats.

**Clothing (1928)**
- Men: three-piece wool suits, flat caps / newsboy caps, fedoras, homburgs, celluloid collars, suspenders, waistcoats, trench coats (WWI surplus), wool overcoats, round wire spectacles, oilskin slickers & sou'westers (fishermen), cable-knit sweaters, rubber boots, rolled sleeves, armbands.
- Women: dropped-waist dresses, cloche hats, long wool coats with fur collars, Mary Jane shoes, cardigans; working women in aprons and headscarves.
- Clergy: cassock, biretta, surplice; Father Crane's vestments rotted, embroidered with things that weren't there before.
- Military: WWI doughboy kit — M1917 helmet ("Brodie"), puttees, khaki wool tunic, gas mask bag.

**Weapons & gear** — Colt Single Action Army and Colt M1911, Smith & Wesson Model 10, Winchester Model 1897 pump shotgun, Thompson M1921/M1928 SMG with drum, sawn-off double-barrel; trench knives, brass knuckles, gaff hooks, harpoons, boat hooks; doctor's bags, leather satchels, hardback books with tooled leather, kerosene lanterns, Brownie box cameras, candlestick telephones, cathedral radios (Atwater Kent / Philco style — do not model brand logos), pocket watches.

**Signage & typography** — hand-painted gold-leaf shop windows, enamel tin signs (generic, no real brands: "SALT COD", "TACKLE & BAIT", "DRY GOODS"), Prohibition-era "SODA FOUNTAIN" fronts for speakeasies, train station boards with stencilled lettering, church notice boards with movable letters, newspaper: *The Marrow Harbor Courier* (masthead in a Blackletter-ish serif). Typefaces in-world: Art Deco display (Broadway-style) only on new/rich things; most of the town predates Deco and uses Victorian slab serifs and condensed sans. See UI_SPEC for screen fonts.

**Street furniture & architecture** — cast-iron gas lamps (single-mantle, square lantern head with four glass panes, ladder bar), hitching posts, fire alarm boxes, wooden telegraph poles with glass insulators, horse troughs, cobbled main street + dirt side lanes, granite curbs. Buildings: Georgian & Federal clapboard houses with widow's walks, gambrel roofs, gable-front Greek Revival, brick mills and canneries with sawtooth roofs, fish-houses on pilings, a Gothic Revival granite church with a squat tower (St. Brendan's), a Victorian three-storey hotel with porch (The Lamplight Hotel).

**Reference search terms (for humans; do not copy photos into the game):** "Gloucester waterfront 1920s", "Library of Congress Detroit Publishing Co. New England harbor", "Essex MA shipyard 1920s", "Model T in snow 1920s", "1920s Boston streetscape gas lamp".

---

## 6. Character silhouette rules (3 classes)

> **Changed by Ian on 2026-12-23:** "different items should change appearance of characters. Physicality should be what changes between
> classes (their gait, height, build, etc)". The signature elements below (book, hat and duster, wrapped fists) are items or example
> outfits.
>
> **Changed again by Ian on 2026-12-23, later that evening:** the player chooses a body at the start and keeps its height, build and gait
> for the whole game. The class does not decide the body. See `ART_BIBLE.md` section 9.

All player characters: realistic proportions, 1.75–1.85 m, 7.5 heads tall. Silhouette must be identifiable **in solid black at 64 px tall**. Each class owns a **shape language** and a **signature silhouette element**. Gear swaps may change detail but never remove the signature element (it is part of the base body mesh / class "frame").

| | Occult Scholar (`occult_scholar`) | Gunfighter (`gunfighter`) | Zealot (`zealot`) |
|---|---|---|---|
| Shape language | Vertical, narrow, tapering upward — tall rectangle/spire | Angled, asymmetrical, wedge (broad shoulders → narrow legs) | Wide, low, rounded-square — a bollard |
| Signature element | **Book**: a large chained tome at the left hip + long coat tails that flare in casting | **Brimmed hat + long open duster/trench**, one holster side lower than the other; rifle/SMG strapped across back breaks the outline diagonally | **Massive forearms / wrapped fists** (bandaged, chained relic on one) + bare head or knit cap; heavy shoulders |
| Head | Spectacles glint (emissive 0 — specular only), scarf | Hat brim casts face shadow; cigarette ember (tiny 1700 K emissive) | Bald or close-cropped; broken nose; priest's collar optional |
| Stance (idle) | Upright, book held open in off-hand, weight back | Weight on one leg, gun hand loose and low | Feet wide, knees bent, shoulders forward |
| Motion read | Floaty casting, coat motion, hand gestures above shoulder height | Snap aiming, recoil kicks, quick rolls | Heavy steps, wind-ups behind body, ground impacts |
| Colour block | Dark wool `#3A3630` + bone linen + faint Hue on the book clasp | Sepia/khaki trench `#6E5640`, dark hat, brass glints | Knit navy `#2E3640` + bandage `#C9BFA8` + rust chain |
| Weapon read | Tome / staff / ritual dagger — small or held close | Guns read clearly at hip and back | Weapons are short and heavy (knuckles, hooks, censers, mauls) |

Rules for **all** characters (player and NPC):
- No pure black (#000) or pure white anywhere in albedo.
- Head-to-shoulder readability: hats, hair or collars must make the head shape distinct from the torso.
- Townsfolk NPCs are drawn from the same period wardrobe but **never** use a class's signature element (no tall chained books, no duster+hat combo on a gunman NPC near the player, etc.).
- Changed townsfolk (victims of the Star) remain recognisably *people*: changes are wounds of contact (see §7), never caricature. Do not design them around any real-world ethnicity or facial features (CANON content rules).

---

## 7. Enemy design language — what makes things look *wrong*

The rule: **start from something familiar, then break exactly one or two rules of nature, consistently.** Wrongness is more frightening when it is precise. Each enemy family declares which rules it breaks.

### 7.1 The catalogue of wrongness (pick 1–2 per design)
1. **Wrong count** — one extra joint in a finger, too many teeth in a row, an eye on the wrong side of the head, a second elbow. Never "lots of tentacles".
2. **Wrong symmetry** — perfectly mirrored where life is asymmetric (a face perfectly symmetrical), or broken where life is symmetric (one arm longer by 15 %).
3. **Wrong scale** — normal-looking parts at the wrong size: a hand the size of a torso, a child-size head on an adult body.
4. **Wrong motion** — moves without anticipation; joints rotate past limits; walks with no weight shift; stops instantly. Animators: remove ease-in/out on *some* moves only.
5. **Wrong light** — ignores fog (Hue), casts no shadow (or a shadow of a different shape), its reflection in puddles is delayed or different.
6. **Wrong material** — a material behaving like another: skin with the sheen of porcelain, hair that moves like seaweed underwater while on land, wood that bleeds.
7. **Wrong stillness** — parts that do not animate when they should (eyes that never blink, chest that never breathes, coat that ignores wind).
8. **Wrong geometry** — angles that do not resolve: flat planes that look like holes, faces that turn to follow the camera regardless of body, surfaces with impossible depth (parallax that goes the wrong way).

### 7.2 Families (generic — Enemies agent owns final roster; map these to their ids)

| Family | Base familiar form | Rules broken | Visual notes |
|---|---|---|---|
| **The Drowned** (melee townsfolk returned from the sea) | Fishermen, cannery workers in work clothes | 4 motion (no breathing, no weight shift), 6 material (skin is porcelain-wet), 1 count (gill-slits at the jaw that open in rhythm) | Clothes still dripping endlessly (VFX), barnacles, Hue in eyes and veins; walk as if underwater: hair/clothes float upward slightly |
| **Tide-Brutes** (heavy drowned) | Dockworker | 3 scale (one arm grown huge, crusted with shells), 2 symmetry | Poise bar enemy; telegraph glow in the swollen arm |
| **The Congregation / cultists** (gunfire, casters) | Ordinary townsfolk in Sunday clothes + oilskins | 7 stillness (fixed smiles, eyes don't blink), 8 geometry (one cultist variant's face is always turned to camera) | Human, period-accurate; the horror is that they're normal. Ritual knotwork embroidery; casters carry kerosene lanterns with Hue flames |
| **Colour-touched** (z03 animals, plants, farm folk) | Farm animals, scarecrows, orchard trees, farmers | 5 light (ignore fog, glow), 6 material (crystalline greying, ash flakes that fall *upward*) | Desaturated to grey except Hue fractures; things crumble when they die |
| **Rats in the walls** (swarms) | Rats | 1 count (rat-king knots), 4 motion (move in perfect unison) | Swarm = GPU instanced; count-based fear |
| **Things from Below** (elites, the Unseen) | Deep-sea creatures, but wrong | 8 geometry, 3 scale, 5 light | Iridescent chitin (`mat_chitin_eldritch`), translucent membranes, interior Hue |
| **Phantoms (hallucinations)** | Copies of real enemies | 7 stillness + 5 light: no shadow, no puddle reflection, slight desaturation (`#9A8FB0`), 2 % frame-skip stutter | **Rule for fairness:** hallucinations always cast no shadow; a sharp-eyed player can learn this. Colour-blind safe (it's a shadow cue) |
| **The Unseen** (exist only below a sanity threshold) | Tall, thin shapes at the edge of light | 8 geometry, 7 stillness | Rendered with a custom pass only when sanity < threshold; dithered edges; never fully lit |
| **Father Josiah Crane, the Tide-Bishop** (boss) | A tall priest in rotted vestments | P1: 7 stillness (only the mouth moves); P2: 3 scale (his body unfolds, vestments become a membrane, 6 m tall); P3: 8 geometry + 5 light (his mouth opens onto the Star — a hole of Hue in the shape of a person) | Mitre fused to skull; censer swings on a chain that is part of his arm; congregation candles embedded in his back |

### 7.3 Telegraph language (enemies)
- Every dangerous attack has: (a) a **body tell** — wind-up pose ≥ 0.4 s with a readable silhouette change, (b) a **light tell** — glowing part (orange-red physical/fire, Hue eldritch), and (c) a **ground decal** for AoEs (colours §1.3). Boss attacks add (d) an **audio tell** (see AUDIO.md).
- Decals: fill from edge inward over wind-up; crisp 2-pixel rim; never fully occluded by fog (decals render after fog via custom pass, opacity 0.65).

---

## 8. Modelling budgets

Triangle counts are LOD0, final in-engine (after triangulation). Textures are max sizes; Performance may downscale on the Low preset (global mip limit 1).

| Asset class | Tris LOD0 | Texture sets | Max size | Notes |
|---|---|---|---|---|
| Player character (body + default outfit) | 25 000 – 35 000 | Body 1, Head 1, Outfit 1–2 | 2048 (head 1024) | Gear pieces swap as separate skinned meshes sharing the rig |
| Player gear piece (helm, gloves, boots, body armour) | 2 000 – 6 000 each | 1 | 1024 | Bound to same skeleton; masking body sections via shader (hide hands under gloves) |
| Player weapon | 1 500 – 9 500 | 1 | 1024 | Pivot at grip; socket bone `prop_r`/`prop_l` |
| Hub NPC (named) | 15 000 – 22 000 | 2 | 2048 / 1024 | |
| Townsfolk / generic NPC | 8 000 – 12 000 | 1 (atlas) | 1024 | Modular heads/bodies, colour variation by mask |
| Regular enemy | 8 000 – 15 000 | 1–2 | 1024 – 2048 | 20+ on screen possible |
| Swarm unit (rat) | 300 – 2 000 | shared atlas | 512 | GPU instanced, vertex animation texture (VAT) |
| Large beast (heifer, lath crawler) | 15 000 – 20 000 | 1 | 2048 | At most a few on screen |
| Elite / mini-boss | 18 000 – 30 000 (the Unclassified 40 000) | 2–3 | 2048 | |
| Act boss (Crane, all phases) | 50 000 – 80 000 | 3–4 | 4096 (body) | Phase 2/3 transformation via blendshapes + additional meshes |
| Small prop (bottle, book, lantern) | 100 – 1 000 | trim/atlas | 512 | |
| Medium prop (crate, barrel, lamp post, cart) | 500 – 3 000 | atlas or own | 1024 | |
| Large prop (Model T, schooner hull section, locomotive) | 8 000 – 25 000 | 2–3 | 2048 | Locomotive is hero prop: up to 40 000 |
| Modular building piece (wall 4 m, roof, corner) | 300 – 2 500 | trim sheets | 2048 trim | Grid 0.5 m snap, wall height 3.2 m per storey |
| Whole building (assembled) | 5 000 – 15 000 | trim sheets + 1 unique | 2048 | |
| Terrain / ground tiles | — | tiling 2048 + detail 512 | — | Up to 4 layers per terrain |
| Foliage (grass card cluster, dead tree) | 50 – 300 / 2 000 – 6 000 | atlas | 1024 | |

Frame budget (Performance owns final): ≤ 2.5 M tris visible, ≤ 2 500 draw calls (SRP Batcher on, GPU Resident Drawer on in Unity 6), ≤ 12 shadow-casting local lights in view.

Texel density: **10.24 px/cm (1024 px per metre) for characters, 5.12 px/cm (512 px/m) for environment**, trim sheets 512 px/m. Isometric camera means most surfaces are seen at moderate distance; do not exceed.

### 8.1 LODs
| | LOD0 | LOD1 | LOD2 | Cull |
|---|---|---|---|---|
| Characters/enemies | 100 % (screen > 25 %) | 50 % (> 10 %) | 20 % (> 3 %) | < 1 % |
| Boss | 100 % | 60 % (> 15 %) | — | never cull in arena |
| Props | 100 % (> 15 %) | 40 % (> 5 %) | — | < 1.5 % |
| Buildings | 100 % (> 20 %) | 50 % (> 6 %) | 15 % impostor/box (> 2 %) | < 0.5 % |

- Generate with Blender Decimate (collapse, preserve UV seams, symmetry on for characters) in the export script; name `<mesh>_LOD0/1/2` so Unity's FBX importer auto-creates the LODGroup.
- LOD Bias 1.0 (High), 0.8 (Medium), 0.6 (Low).
- Because the isometric camera is at a near-constant distance, most visible geometry sits at LOD0/LOD1 — LOD1 must hold the silhouette exactly.

---

## 9. Shared humanoid rig spec (Unity Humanoid compatible)

One rig for every humanoid: player classes, NPCs, Drowned, cultists, Crane P1. Mixamo animations must retarget onto it (§10 Human handoffs of the master prompt).

### 9.1 Conventions
- Blender 4.x armature named `Armature`; root object at origin; character faces **−Y in Blender** (Blender front view), exported so it faces **+Z in Unity**.
- Rest pose: **T-pose**, arms horizontal, palms down, thumbs forward 45°, legs straight, feet parallel. Height 1.80 m (scale the mesh, not the rig, for other heights; NPC height range 1.55–1.95 m).
- Bone names below are **exactly** Unity's HumanBodyBones names (no `.L/.R`, no `mixamorig:` prefix) so `Avatar` auto-maps with zero manual work. For Mixamo FBX, Unity's Humanoid retargeting maps by avatar, so names needn't match — but our own animations rely on these names.
- Bone roll: Y-axis along the bone (Blender default), X-axis as primary bend axis for elbows/knees. Export with `Primary Bone Axis: Y`, `Secondary: X`.
- FBX export: Apply Scalings = `FBX All`, Forward `-Z`, Up `Y`, Apply Unit off, Use Space Transform on, `Add Leaf Bones` **off**, `Bake Animation` on (for anim files), `Only Deform Bones` on for skinned mesh files, armature `Deform` flag off on socket/helper bones.
- Unity import: Rig = Humanoid, Avatar Definition = Create From This Model (player base mesh `CH_HumanBase.fbx`) — all other humanoids use **Copy From Other Avatar** (`CH_HumanBase`). Root motion: `Root` bone drives motion via Root Transform from `Hips` projection; locomotion clips in-place with root-motion extraction for dodge roll only.
- Max 4 bone influences per vertex, weights normalised. ≤ 80 deforming bones.

### 9.2 Hierarchy

```
Root                              (at 0,0,0 — not mapped; root-motion carrier)
└─ Hips                           (pelvis, ~0.95 m)
   ├─ Spine
   │  └─ Chest
   │     └─ UpperChest
   │        ├─ Neck
   │        │  └─ Head
   │        │     ├─ LeftEye        (optional)
   │        │     ├─ RightEye       (optional)
   │        │     ├─ Jaw            (optional; mapped)
   │        │     └─ HeadTop_End    (helper, no deform — hat socket)
   │        ├─ LeftShoulder
   │        │  └─ LeftUpperArm
   │        │     ├─ LeftUpperArm_Twist   (helper deform, not mapped)
   │        │     └─ LeftLowerArm
   │        │        ├─ LeftLowerArm_Twist (helper deform, not mapped)
   │        │        └─ LeftHand
   │        │           ├─ LeftThumbProximal → LeftThumbIntermediate → LeftThumbDistal
   │        │           ├─ LeftIndexProximal → LeftIndexIntermediate → LeftIndexDistal
   │        │           ├─ LeftMiddleProximal → LeftMiddleIntermediate → LeftMiddleDistal
   │        │           ├─ LeftRingProximal → LeftRingIntermediate → LeftRingDistal
   │        │           ├─ LeftLittleProximal → LeftLittleIntermediate → LeftLittleDistal
   │        │           └─ prop_l         (socket, no deform — off-hand item, tome)
   │        ├─ spine_socket_back      (socket, no deform — rifle / sheathed weapon on back)
   │        └─ RightShoulder
   │           └─ RightUpperArm
   │              ├─ RightUpperArm_Twist
   │              └─ RightLowerArm
   │                 ├─ RightLowerArm_Twist
   │                 └─ RightHand
   │                    ├─ Right{Thumb,Index,Middle,Ring,Little}{Proximal,Intermediate,Distal}
   │                    └─ prop_r      (socket — main-hand weapon grip)
   ├─ LeftUpperLeg
   │  └─ LeftLowerLeg
   │     └─ LeftFoot
   │        └─ LeftToes
   ├─ RightUpperLeg
   │  └─ RightLowerLeg
   │     └─ RightFoot
   │        └─ RightToes
   ├─ hip_socket_l                    (socket — holster / tome chain)
   └─ hip_socket_r                    (socket — holster)
Root
└─ ik_foot_l, ik_foot_r, ik_hand_l, ik_hand_r   (no deform; Animation Rigging targets, optional)
```

Mapped Unity Humanoid bones (required ★ / optional ○):
★ Hips, Spine, Chest, Head, LeftUpperLeg, LeftLowerLeg, LeftFoot, RightUpperLeg, RightLowerLeg, RightFoot, LeftUpperArm, LeftLowerArm, LeftHand, RightUpperArm, RightLowerArm, RightHand.
○ UpperChest, Neck, LeftShoulder, RightShoulder, LeftToes, RightToes, LeftEye, RightEye, Jaw, all 30 finger bones.

### 9.3 Non-humanoid / extended rigs
- **Drowned / Tide-Brute:** humanoid rig + extra non-mapped bones (`gill_l_01..03`, `arm_growth_01..04`). Use Humanoid avatar for shared locomotion; extra bones animated via Generic additive layer.
- **Crane P2/P3, Things from Below, rats:** Generic rigs. Naming `<part>_<side>_<index>` e.g. `tendril_l_03`.
- **Facial:** blendshapes (ARKit-style subset: `jawOpen`, `mouthSmile_L/R`, `eyeBlink_L/R`, `browDown_L/R`, `browInnerUp`) on named NPCs and player heads only. Cultists' "fixed smile" is a blendshape at 1.0 that never animates.

### 9.4 Animation set checklist per humanoid (Animator owns)
Idle (×2 variants), walk, run, strafe/backpedal blend (8-way, since characters face the cursor), dodge roll (root motion, 0.5 s, i-frames flagged via animation event `iframe_start`/`iframe_end`), hit react (front/back light, heavy stagger), death (×2), attack/cast per Rite category, interact, tonic drink, Breakdown loss-of-control (stumble, clutch head). Animation events: `footstep_l/r` (audio), `hit` (damage frame), `vfx_<name>`, `sfx_<id>`.

---

## 10. VFX art direction (summary for VFX & Shaders)
- Human magic/tech (fire, gunpowder, holy relics): warm, physically lit, smoke and sparks, heavy particles that fall.
- Outside magic (eldritch): Hue, ignores fog, particles that move **against** gravity or in reverse time (spawn at destination, travel back to source), no smoke — instead "absence": screen-space darkening dither.
- Cold: sea-water and frost, `#BFD6D8`; lightning: blue-white `#D8E8FF` with brief real light (respect flashing setting).
- Impacts: hit stop 40–80 ms, decal splats, debris. Keep transparency overdraw low: ≤ 4 full-screen layers.

---

## 11. Asset naming & folders (art side)
- `Assets/Art/Characters/<class|npc|enemy>/<name>/` → `CH_<Name>.fbx`, `T_<Name>_<Part>_{BaseColor,MaskMap,Normal}.png`, `M_<Name>_<Part>.mat`.
- Environment: `EN_<Kit>_<Piece>.fbx` (kits: `Harbor`, `Saltworks`, `Farm`, `Church`, `Cistern`, `Rail`).
- Props: `PR_<Name>.fbx`. Weapons: `WP_<Type>_<Name>.fbx`.
- Textures: suffixes `_BaseColor`, `_MaskMap`, `_Normal`, `_Height`, `_Emissive`. Normal maps OpenGL (Y+).
- Placeholder (grey-box) meshes: `GB_<Name>` with the correct bounds, material `M_Greybox` (`#808080`, roughness 0.5).

---

## 12. Objections to canon
None. (Note: CANON uses the zone id `z04_st_brine` for St. Brendan-by-the-Sea; this doc uses the id as given.)
