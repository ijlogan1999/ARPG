# CLASSES — Project Drowned Star

Owner: Classes agent. Binding names and numbers come from `design/CANON.md`. The data draft is `design/data_drafts/classes.json`. The passive tree is in `CONSTELLATION.md` and `design/data_drafts/constellation.json`.

Backstories follow the Lore agent's `design/lore/WORLD_BIBLE.md` §"Player classes" (Dr. Edmund Whitcombe, Father Josiah Crane, the Hue). Silhouettes follow `design/art/ART_DIRECTION.md` (the Scholar is a spire, the Gunfighter a wedge, the Zealot a bollard).

---

## 0. Shared rules

| Rule | Value |
|---|---|
| Attributes | `str`, `dex`, `int`. Every class starts with **50 points** in total, and the primary attribute gets 24. |
| Attribute growth | +3 to the primary attribute and +1 to each other attribute per level (+5 per level in total). |
| Attribute effects | Owned by Core Mechanics (`mechanics.json` → `attributes.per_point`): **Str** gives +0.5 Life, +0.2% melee damage, and +0.5 poise per point. **Dex** gives +2 Evasion and +0.2% projectile damage per point. **Int** gives +0.5 Will, +0.2% spell damage, and +0.2% increased Ward per point. |
| Equipping | Any class can equip any item whose attribute requirement it meets. Native weapons are the ones each class's Rites and animations are built around. |
| Class action key | **T** (rebindable; D10, keybinds.json `class_action`). It runs each class's signature action: Annotate, Reload, or Testify. F is the 6th Rite slot. |
| Passive points | 16 by level 15 (CANON). Each class starts on its own start node of The Constellation. |
| Dodge | Space. A roll with i-frames. The Mechanics agent owns its numbers. Keystones can replace it (see `CONSTELLATION.md`). |

### Class comparison at level 1

| | Occult Scholar | Gunfighter | Zealot |
|---|---|---|---|
| id | `occult_scholar` | `gunfighter` | `zealot` |
| STR / DEX / INT | 12 / 14 / **24** | 14 / **24** / 12 | **24** / 12 / 14 |
| Base Life (+per level), before Str | 42 (+9) | 48 (+10) | 54 (+11) |
| Base Will (+per level), before Int | 36 (+5) | 26 (+3) | 22 (+3) |
| `sanity_resistance_pct` (less Sanity loss) | 0 | 10 | 25, plus the Fervour sanity shield |
| Base Armour / Evasion (before Dex) | 0 / 10 | 5 / 30 | 25 / 0 |
| Move speed (m/s) | 4.8 | 5.5 | 4.6 |
| Life / Will at level 1, with attributes | 48 / 48 | 55 / 32 | 66 / 29 |
| Life / Will at level 15, with attributes, before gear and passives | 181 / 139 | 202 / 81 | 241 / 78 |
| Sanity identity | Gains the most from low sanity | Middle | Most sanity-resistant |

---

## 1. Occult Scholar (`occult_scholar`, INT)

### Backstory hook
In 1928 you were a lecturer in comparative antiquities at a small Boston college. On weekends you sold rare books from a cramped shop on Cornhill. In July, Dr. Edmund Whitcombe of Marrow Harbor mailed you a rubbing of marks scratched into a cannery wall. He asked whether you could read them, and you could not. On the night of 9 August, two hundred miles away, you woke up and *could*. The Star had started writing, and you were the reader it found. Since then your fingers ache to draw shapes that are not letters. Corners of rooms look subtly wrong to you, and your books fill up with notes in your own handwriting that you do not remember writing. Then a letter arrived from Whitcombe, who had been dead for nine days. In the Gallows Cut, the words you have been holding back come out of your mouth and burn.

### Starting gear (base ids are proposals for the Items agent)
| Slot | Base | Notes |
|---|---|---|
| main_hand | `base_brass_letter_opener`: Brass Letter-Opener (Ritual Dagger) | Low physical damage, implicit +10% spell damage |
| off_hand | `base_cracked_grimoire`: Cracked Grimoire (Grimoire) | Implicit +10 Will |
| body | `base_tweed_jacket`: Tweed Jacket | Light evasion/will body |
| feet | `base_worn_oxfords`: Worn Oxfords | |
| belt | `base_satchel_strap`: Satchel Strap | 2 tonic slots |
| tonics | 1× Small Restorative Tonic, 1× Smelling Salts (sanity tonic) | |

### Native weapon types
Ritual Dagger (1H), Walking Cane (2H staff analogue), Grimoire (off-hand), Lantern (off-hand: light radius, slower sanity loss).

### Signature mechanic: **Marginalia**
Notes the Star writes in your books. They come faster as your grip on reality loosens.

- **Gain:** +1 stack each time you cast a spell Rite.
- **Maximum stacks depend on the sanity threshold:**

  | Threshold | Lucid | Unsettled | Fractured | Mad | Breakdown |
  |---|---|---|---|---|---|
  | Max Marginalia | 1 | 3 | 4 | 5 | 0 (all lost) |

  `marginalia_max_stacks` adds to every threshold except Breakdown. If sanity rises and lowers the cap, extra stacks are removed at once.
- **Each stack:** +5% spell damage and +2% cast speed. At 5 stacks that is +25% spell damage and +10% cast speed.
- **Decay:** 1 stack is lost every 4.0 s without a spell cast.
- **Annotate (T):** needs at least 3 stacks. It consumes all stacks, and your next spell cast within 5.0 s **Echoes**. The spell recasts automatically 0.35 s later, at the same target, for 40% damage plus 10% per stack consumed (3 stacks = 70%, 5 stacks = 90%, capped at 100%). The echo costs no Will. **You lose 2 Sanity per stack consumed.** Cooldown 1.0 s.
- **Why it works:** a Lucid Scholar is a competent caster. A Fractured or Mad Scholar is a glass cannon who decides every few seconds whether to trade more sanity for an Echo. Annotating while Unsettled can push you into Fractured, which raises your cap. That spiral is the class fantasy.
- **UI:** up to 6 small ink-blot pips under the Will orb. The pips write themselves in Hue ink as stacks build. Annotate makes the spell's VFX show a faint second "ghost" pass.

### Silhouette and animation set
- **Silhouette:** tall, narrow, and tapering like a spire. A large chained tome hangs at the left hip, long coat tails flare during casts, spectacles glint, and a scarf trails.
- **Idle:** upright with weight back, the book open in the off hand, and pages turning on their own.
- **Locomotion:** brisk walk and run, with the coat swinging. The run is slightly hunched, as if into wind.
- **Casting:** gestures at or above shoulder height. A **1H point-cast** (0.35 s) for projectiles. A **2H overhead invocation** (0.6 s) for area and nuke spells. A **book-raise** (0.5 s) for curses and summons. A **channel loop** for beams.
- **Annotate:** a quick scribble in the air with the letter-opener (0.25 s; can be layered on the upper body while moving).
- **Melee fallback:** a clumsy dagger jab.
- **Dodge:** a stumbling roll, with the book clutched to the chest.
- **Hit react:** flinches with a hand to the temple. **Death:** collapses to the knees, and the book falls open.
- **Low sanity layer** (Fractured and below): head twitch additive and occasional mouthing of words.

### Playstyle
- **Level 1:** stand back and spam the eldritch bolt. At full sanity Marginalia caps at 1, so the mechanic is barely felt. Kite with dodge, and the tutorial gibbet teaches you what sanity does.
- **Level 5:** bolt plus a ground AoE plus a curse, and a minor horror to soak hits. You are usually Unsettled in the Saltworks, so you sit at 3 stacks and Annotate the AoE on packs. Spend the first passive points in The Lantern (sustain) or The Marginal Hand (damage).
- **Level 15:** a deliberate sanity manager. You either run the Unbound Mind keystone (capped at 50 sanity, so always at least Unsettled, with +25% damage and higher caps) or go through the Drowned Choir to Hymn from Below for eldritch conversion. The rotation is: build 5 stacks while Mad, Annotate the nuke Rite, then drop back to Fractured. Minion builds through The Wainscot are a safer, sanity-stable alternative.

### Recommended Rites by level (roles; the Lead maps them to `rite_` ids)
| Level | Role |
|---|---|
| 1 | Primary ranged spell projectile (eldritch bolt). Left click, cheap. |
| 2 | Ground-targeted AoE (cold or fire) with a delayed burst and telegraph |
| 4 | Curse (vulnerability or slow) |
| 5 | Summon minor horror (1–2 weak minions) |
| 8 | Blink or ward utility |
| 10 | Channelled beam or chain lightning |
| 12 | Sanity-costing nuke (pays Sanity instead of Will) |
| 14 | Lantern ward aura (reduces sanity loss) |

---

## 2. Gunfighter (`gunfighter`, DEX)

### Backstory hook
You served in France in 1918. In a barn near Montfaucon, Captain Edmund Whitcombe of the Medical Corps dug a piece of German steel out of your side. Since the war you have been a Pinkerton, then a strike-breaker you would rather not talk about, and lately a private investigator working out of a two-room office on Scollay Square. You owe Whitcombe your life, so when his letter came you got on the train. You were awake when the carriage slid into the Hue. You saw the conductor's face change, and you drew and fired. The round left the barrel **the wrong colour**. The Star answers intent, and no one has ever had more intent behind a trigger than you. The cartridges you load now come out of the box already marked with signs you never scratched there.

### Starting gear
| Slot | Base | Notes |
|---|---|---|
| main_hand | `base_service_revolver`: Service Revolver (Revolver, 6 chambers) | Implicit +10% projectile damage |
| body | `base_army_trench_coat`: Army Trench Coat | Evasion body |
| head | `base_battered_fedora`: Battered Fedora | |
| feet | `base_army_boots`: Army Boots | |
| belt | `base_cartridge_belt`: Cartridge Belt | Implicit +5% reload speed |
| tonics | 2× Small Restorative Tonic | |

### Native weapon types
Revolver (1H, can be dual-wielded), Trench Knife (1H melee fallback), Pump Shotgun (2H), Tommy Gun (2H).

### Signature mechanic: **Chambers and Inscribed Rounds**
- **Chambers:** every firearm holds rounds. Revolver **6**, Shotgun **2**, Tommy Gun **30**. Each firearm Rite use consumes the rounds it lists (default 1). `chamber_count_flat` adds rounds; for the Tommy Gun it adds ×5.
- **Reload:** Revolver 1.1 s, Shotgun 0.9 s, Tommy Gun 1.6 s. You move at −30% speed while reloading. Reload happens automatically when you attack while empty, or manually with **T** (class action) at any time. `reload_speed_pct` scales it. These rules apply to **every class** that uses a firearm.
- **Dodge-reload (Gunfighter only):** each dodge roll instantly loads rounds: Revolver +2, Shotgun +1, Tommy Gun +8. The roll also cancels a reload in progress without losing the rounds already loaded. `reload_on_dodge_flat` adds rounds (×4 for the Tommy Gun).
- **Inscribed Rounds (Gunfighter only):** the **last N rounds** of every cylinder or magazine are Inscribed (base N = 1; `inscribed_rounds_flat` raises it). An Inscribed round deals **+40% damage**, converts **50%** of its damage to the active Inscription's element, and applies the Inscription's effect. One Inscription is active at a time. You choose it from the character sheet; it is free to swap while out of combat.

  | Inscription | Element | Effect | Unlock |
  |---|---|---|---|
  | `inscription_salt` Salt-Cut | physical | 30% bleed chance; +25% damage vs Hue-touched enemies | Level 1 |
  | `inscription_phosphor` Phosphor | fire | 40% burn chance; the shot lights a 2 m pool of light for 3 s | Level 4 |
  | `inscription_copper` Copper-Wound | lightning | 35% shock chance | Level 8 |
  | `inscription_star_metal` Star-Metal | eldritch | 30% Dread chance; **costs 1 Sanity per Inscribed shot** | Level 11 |

- **Why it works:** a rhythm game. Count your shots, place the Inscribed round on the target that matters, then roll to reload instead of standing still. "Fan the hammer" Rites spend the whole cylinder, so the Inscribed rounds come out together.
- **UI:** a revolver-cylinder widget beside the cursor (toggleable) and on the skill bar. Pips are brass, and Inscribed pips glow in the Inscription colour; Star-Metal glows in the Hue. A reload bar sweeps around the cylinder.

### Silhouette and animation set
- **Silhouette:** angled and asymmetric, a wedge with broad shoulders over narrow legs. A brimmed hat shadows the face, a long open duster or trench coat hangs loose, and one holster rides lower than the other. A long gun is slung diagonally across the back, and a cigarette ember glows.
- **Idle:** weight on one leg, gun hand loose and low, an occasional thumb on the hammer.
- **Locomotion:** a fast, low run. With a 2H gun, the run is the shoulder-forward soldier's lope.
- **Attacks:** a snap aim (upper-body aim IK toward the cursor through Animation Rigging) with sharp recoil kicks. A **hip fire** (0.2 s). An **aimed shot** (0.45 s, with a stance shift). **Fan the hammer** (palm slaps, 6 shots in 0.6 s). A **shotgun pump** (0.9 s cycle). **Tommy gun** sustained fire (looped recoil, legs braced). **Trap throw** (underhand, 0.4 s).
- **Reloads:** a revolver swing-out and speed-strip, a shotgun shell feed, and a tommy-gun drum swap. Each is a distinct upper-body layer that plays while moving.
- **Dodge:** a quick combat roll that ends in a crouched aim, with the dodge-reload "click" built into the roll.
- **Hit react:** a short stagger with the hat tipping. **Death:** spins, and the gun slides away.

### Playstyle
- **Level 1:** revolver shots at range. Six shots, then roll to reload. The Salt-Cut Inscribed round makes every 6th shot hit hard and bleed, and you learn to count.
- **Level 5:** primary shot plus a shotgun-cone burst, a bear trap at choke points, and a mobility shot. Phosphor unlocks at level 4: Inscribed shots light little pools of light that push back the dark. Passives go into The Long Night Road (crit) or The Snare (traps).
- **Level 15:** two archetypes. **Dead-Eye duellist:** Dead Man's Hand plus Scripture in the Casing, so the last rounds of every cylinder are guaranteed huge crits; you fan the hammer to dump them on bosses. **Tommy-gun bruiser:** through The Speakeasy to Dry Law, with sustained spray, life-on-kill, and no tonics. Wrong Angles (blink dodge) suits either, if you can pay the Sanity.

### Recommended Rites by level
| Level | Role |
|---|---|
| 1 | Primary single-target revolver shot (1 round) |
| 2 | Fan-the-hammer or shotgun cone (consumes all remaining rounds) |
| 4 | Thrown trap (bear trap or dynamite bundle) |
| 5 | Mobility shot (backstep or slide while firing) |
| 8 | Channelled tommy-gun spray |
| 10 | Piercing shot that makes the whole cylinder Inscribed once |
| 12 | Molotov or flare (area denial plus light) |
| 14 | Dead-eye focus buff (crit steroid on cooldown) |

---

## 3. Zealot (`zealot`, STR; shown as "Zealot", long name "Brawler / Zealot")

### Backstory hook
You grew up in Marrow Harbor. You hauled nets on the Saltworks Wharf at twelve, served at St. Brendan's altar at fifteen, and at nineteen studied for the priesthood under Father Josiah Crane himself. Then you broke your vows and left. You boxed for money in South Boston rings under another name, and Whitcombe stitched your brows after every fight you brought home. Contact reached you through **the sea**. You swam the harbour every summer as a child, and the water remembers you. When the Hue-fog fills the carriage, something enormous and calm presses up from below and fills your hands: the patience of deep water. You are not listening to the Star. You are standing on the thing it is calling. Crane taught you your catechism, and he will know your face.

### Starting gear
| Slot | Base | Notes |
|---|---|---|
| main_hand | `base_brass_knuckles`: Brass Knuckles (Fist weapon, 1H) | Fast; implicit +10% stagger dealt |
| body | `base_dockers_pea_coat`: Docker's Pea Coat | Armour body |
| hands | `base_taped_wraps`: Taped Wraps | |
| feet | `base_hobnail_boots`: Hobnail Boots | |
| charm | `base_st_brendan_medal`: St. Brendan Medal (tarnished) | Implicit 5% reduced sanity loss |
| tonics | 2× Small Restorative Tonic | |

### Native weapon types
Brass Knuckles (1H, can be dual-wielded), Cargo Hook (1H), Sledgehammer (2H), Reliquary (off-hand: fire and sanity), Hatch-Plate Shield (off-hand: block).

### Signature mechanic: **Fervour (and the Sanity Shield)**
- **Resource:** Fervour, 0–100, shown as a ring of votive-candle light around the Life orb.
- **Gain:** +4 per melee hit (at most +12 per attack, so cleaves don't explode it), +8 per kill, and +1 for every 2% of maximum Life lost to hits. `fervour_gain_pct` scales all of this.
- **Decay:** after 4.0 s without hitting or being hit, Fervour falls by 8 per second.
- **Passive power:** +4% melee damage and 2% less damage taken per 10 Fervour (+40% and -20% at 100).
- **Sanity Shield:** while you have at least 4 Fervour, **all Sanity loss is paid from Fervour first**, at 4 Fervour per 1 Sanity. `fervour_sanity_absorb_pct` raises how much each point absorbs (+25% means 3.2 Fervour per Sanity). Scripted story drains and the Breakdown reset bypass the shield.
- **Testify (T):** needs at least 60 Fervour and consumes all of it. A 4 m radius slam deals 150% of main-hand damage, +1% per Fervour above 60 (190% at 100). Normal and magic enemies are stunned for 0.8 s; heavy enemies and bosses take 40 poise damage instead. You restore 1 Sanity per 10 Fervour consumed. Cast time 0.6 s, which can be interrupted only by a stagger. Cooldown 6.0 s.
- **Why it works:** the Zealot wants to be in the thick of it. Fighting builds Fervour, and Fervour both protects sanity and hits harder. You choose between banking Fervour as a sanity shield and spending it on Testify to clear a pack and claw back a few points of Sanity. Combined with the base 25% reduced sanity loss, the Zealot is the most sanity-resistant class, as the brief requires.

### Silhouette and animation set
- **Silhouette:** wide, low and rounded, a bollard. Massive bandaged forearms, with a chained relic wrapped around one fist. Bare head or knit cap, a broken nose, heavy forward shoulders, and an optional priest's collar under the pea coat.
- **Idle:** feet wide, knees bent, shoulders forward, rolling the neck and flexing the wraps.
- **Locomotion:** heavy steps, a slightly rolling gait, with ground-impact footstep events.
- **Attacks:** wind-ups start behind the body. A **3-hit boxing combo**: jab 0.25 s, cross 0.3 s, hook 0.45 s, with the hook staggering. A **ground slam** (0.7 s, both fists overhead). A **shoulder charge or leap** (0.5 s). A **hook throw and pull**. A **sledgehammer overhead** (0.9 s).
- **Testify:** both fists raised, then slammed into the ground. Candle-light flares, and a shockwave decal expands.
- **Brace** (Unbending Vow keystone): a low guard with crossed forearms (looped hold, 1.0 s).
- **Dodge:** a short shoulder roll, heavier and shorter than the other classes'.
- **Hit react:** barely moves; a head snap. **Death:** falls forward to both knees, then face down, like a fighter going down.

### Playstyle
- **Level 1:** a punch combo. Fervour builds fast. Testify becomes available around the third pack, and it teaches you to "save it for the big pull".
- **Level 5:** combo plus slam plus a charge to engage, and the hymn-warcry to pull packs to you. In the Saltworks you are the class that shrugs off the Choir's whispers. Passives go into The Anchor (life and armour) or The Ring (attack speed).
- **Level 15:** **The Unbending Vow** tank. No dodge roll, but Brace makes you an immovable wall that feeds Fervour, and that suits the boss's telegraphs. Or **Hymn from Below** through The Drowned Choir: a Zealot who converts punches to eldritch and Dreads everything, using the Fervour shield to pay for the higher eldritch damage it takes. Dry Law through The Speakeasy is the third option, a regen brawler.

### Recommended Rites by level
| Level | Role |
|---|---|
| 1 | Primary 3-hit melee combo (last hit staggers) |
| 2 | Ground slam (short AoE, knock-down) |
| 4 | Gap closer (leap or shoulder charge) |
| 5 | Hymn-warcry (taunt, +Fervour per enemy) |
| 8 | Cargo-hook pull |
| 10 | Relic aura (fire pulse) |
| 12 | Counter or riposte stance |
| 14 | Abyssal heavy slam (eldritch AoE, small Sanity cost) |

---

## 4. Notes for other agents

- **Mechanics:** class bases are deliberate offsets around your `player_base` (50 Life +10 per level, 30 Will +3 per level), so the classes differ. Attribute growth is +3 primary and +1 to each other attribute per level, which is above your suggested 2 / 0.5 because the classes agent owns growth (`attributes.owner_note`). Fervour's sanity shield is applied **after** the `sanity_resistance_pct` reduction (whose cap is 75).
- **Skills:** Rites need a `consumes_rounds` field (int, or `"all"`) for firearm Rites and a `spell` tag, because Marginalia counts spell casts. The Scholar's level 12 nuke and the Zealot's level 14 slam should use `cost_sanity`.
- **Items:** base ids above are proposals. Firearm bases need `chambers` and `reload_time_s` properties. Inscriptions could later also come from charms. "Lantern" off-hand bases need `light_radius_pct`.
- **UI:** each class needs a signature widget: ink pips (Scholar), a cylinder (Gunfighter), and a candle ring (Zealot). Inscription selection goes on the character sheet.
- **Animation:** list per class in §1–3. All three share the humanoid rig. Reloads and Annotate are upper-body layers.

## Objections to canon
None. One soft note: the Zealot's 25% base reduced sanity loss plus the Fervour shield may make Breakdown rare for Zealots. That is intended ("most sanity-resistant"), but the Balance Analyst should check that Zealots still see Unseen enemies, since those only exist below a threshold.
