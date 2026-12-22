# ACT I STORY — "The Hymn Beneath Marrow Harbor"

Owner: Lore & Narrative. Zone ids, names, classes and the boss follow `design/CANON.md`. Background is in `WORLD_BIBLE.md`, NPCs are in `NPCS.md`, and lines are in `design/dialogue/*.json`.

Target length: 60–90 minutes. Story beats are kept short so combat carries the pacing.

---

## 0. Conventions

### Quest states (used in dialogue `conditions.state`)
| state | meaning |
|---|---|
| `not_started` | quest not yet given |
| `active` | given, objectives incomplete |
| `ready` | all objectives done, waiting for turn-in |
| `complete` | turned in, reward granted |

A dialogue line with `conditions: {"quest": "quest_x", "state": "active"}` plays only in that state. Lines with an empty `conditions` play always, as greetings or idle lines. Extra optional keys that dialogue may use:
- `class` (`occult_scholar` / `gunfighter` / `zealot`): class-specific line.
- `flag`: requires a world flag to be set.
- `objective`: requires a specific objective done.
- `trigger` and `sanity_state`: used in `barks.json` only.

- `flag_not`: requires a world flag to be **unset**.
- `trigger`: the event that plays the line instead of a talk-to: `greeting`, `stash_open`, `stash_close`, `shop_open`, `identify`, `identify_unique`, `sell`, `buy_from_player`, `cannot_afford`, `boss_prefight`, `boss_phase_1/2/3`, `boss_phase_2_start`, `boss_phase_3_start`, `boss_death`, `player_death_boss`, `miniboss_*`, `elite_*`, `eben_encounter`, `nell_encounter`, `enemy_bark`, `enemy_idle`, `enemy_death`, `act1_ending`, `low_sanity`, `level_up`, `item_found_unique`, `item_found_rare`, `low_life`, `tonic`, `breakdown_recover`, `sanity_whisper`, `hallucination_dispelled`, `unseen_reveal`, `read_forbidden` and `enter_haven`. Barks with the same trigger form a pool; pick one at random and avoid repeats.
- `first_meeting`, `enemy` and `zone`: self-explanatory filters.

Extra optional line keys:
- `next`: jump to a line id after this one.
- `end`: true means the conversation ends here.
- `sets_flags`: a list of flags set when the line plays. Choice outcomes set their flags on the line the choice leads to.

Lines run in order inside a matching state block unless `choices` or `next` redirect. The JSON files are generated from a script and validated: line ids are unique across all files, and every choice `next` resolves.

### Speakers
- `player`: the player character. Lines may be class-gated.
- `npc_*`: NPCs (see `NPCS.md`).
- `narrator`: on-screen narration (intro and ending cards). Voiced later by a narrator.
- `whisper`: the Choir Beneath, for sanity UI whispers.
- `enemy_*`: enemy barks. These are narrative suggestions; the Enemies agent owns the final enemy ids.

### Flags
All flags are `snake_case` booleans and are set on the event named.

---

## 1. Main questline

### quest_m00_after_hours — "After Hours"
- **Giver:** starts by itself with a new character.
- **Zone:** `z00a_museum_ruin` → `z00m_museum`
- **Beats** (Ian's idea, DECISIONS D277):
  1. The player walks into the Miskatonic Museum in Arkham. The door closes, and the building is a ruin: peeling paint, breaking stairs, black ooze.
  2. **Amos Tilley**, the night watchman, dies just inside the door. He warns the player and leaves a plain weapon.
  3. The player fights through the galleries and up the stairs with that weapon only. No Rites, no class action, no Sanity yet.
  4. In the research room at the back a stone from the sea is glowing. The player touches it, and everything flips back to how it was. The people are visible again. The stone gives the player the first Rite.
  5. Downstairs **Constance Wainwright**, the curator, has a letter for the player from Marrow Harbor.
- **Flags:** `flag_watchman_spoke`, `flag_armed`, `flag_awakened`, `quest_m00_complete`.

### quest_m01_dead_mans_letter — "A Dead Man's Letter"
- **Giver:** `npc_constance_wainwright` hands over the letter (`npc_edmund_whitcombe`). It is handed on by `npc_hollis_marsh`.
- **Zone:** `z00m_museum` → `z01_rail_cut` → `z00_marrow_harbor`
- **Beats:**
  1. **Intro card (narrator):** the letter is read over black. The train is shown entering the Gallows Cut fog. The engine stalls and the crew walks into the fog.
  2. **The first carriage:** the first fight with the power from the museum.
  3. **The cutting:** the player fights along the stalled train, past the brakeman's van and up the cut. A Tidebound lunge across the rails has to be dodged.
  4. **The dying contact:** at the signal box, **Hollis Marsh**, the stationmaster, lies bleeding. He came to meet the train. He confirms Whitcombe is dead ("nine days now"), gives the player **Whitcombe's Surgery Key**, and dies. He asks the player to tell Delphine at the hotel that he tried.
  5. **The gibbet:** the player passes the ridge gibbet. This is the first Hue-touched horror: a hanged shape that is singing. It is a sanity tutorial, with the first whisper.
  6. **Arrival:** the player reaches the Gallows Cut waypoint and the road into town, then enters Marrow Harbor and talks to **Delphine Rook** at the Lamplight Hotel.
- **Objectives:**
  - `obj_m01_take_train`: Take the evening train to Marrow Harbor.
  - `obj_m01_survive_train`: Escape the stalled train.
  - `obj_m01_find_marsh`: Find whoever was meant to meet you.
  - `obj_m01_reach_town`: Reach Marrow Harbor.
  - `obj_m01_speak_rook`: Speak to the proprietor of the Lamplight Hotel.
- **Reward:** Stash unlocked; 1 Tonic charge refilled; a starting magic item (class-appropriate weapon).
- **Flags:** `flag_has_letter`, `flag_marsh_dead`, `flag_has_surgery_key`, `flag_hub_unlocked`, `quest_m01_complete`.

### quest_m02_salt_and_silence — "Salt and Silence"
- **Giver:** `npc_ruth_ingersoll`, met in the hotel parlour after Rook's introduction.
- **Zone:** `z02_saltworks`
- **Beats:**
  1. Ingersoll explains that Whitcombe's surgery stood on the wharf. The tides took it in September, and he moved his practice into the **Coffin & Sons cold-house**, the only building with ice and salt. She wants his casebook: "He knew something. He wrote everything down."
  2. The player enters the flooded Saltworks: fish-houses, net lofts, cannery lines still running by themselves.
  3. **Mid-zone haven:** the player relights the lamp at the **Harbourmaster's Office**, the first player-lit safe haven. Rook's line on return: "You lit one. I felt it."
  4. **The cold-house:** the player fights through the gutting floor. A rare pack waits by the salt bins. They unlock Whitcombe's makeshift surgery with the key and recover **Whitcombe's Casebook**.
  5. **Revelation (casebook):** the casebook links the changes to three places: the cistern water (St. Brendan's parish pump draws from it), the "flake" that fell at Thessaly Farm, and the church. Whitcombe's last entry says Crane asked for his help to "bring the light ashore" and that he refused.
  6. The player returns to Ingersoll.
- **Objectives:**
  - `obj_m02_reach_saltworks`: Enter the Saltworks Wharf.
  - `obj_m02_light_haven`: Relight the lamp at the Harbourmaster's Office.
  - `obj_m02_cold_house`: Find Whitcombe's surgery in the Coffin & Sons cold-house.
  - `obj_m02_casebook`: Recover Whitcombe's Casebook.
  - `obj_m02_return`: Return to Agent Ingersoll.
- **Reward:** XP; a choice of three rare-quality items for the player's class (Items agent: one per relevant slot); unlocks the Saltworks waypoint for travel. Ingersoll offers the next lead.
- **Flags:** `flag_saltworks_haven_lit`, `flag_has_casebook`, `quest_m02_complete`. Also unlocks `quest_s01_the_dark_lamp` (Dutch is now willing to talk) and `quest_s02_what_the_water_kept`.

### quest_m03_the_hollow_fields — "The Hollow Fields"  **[+1 PASSIVE POINT]**
- **Giver:** `npc_adelaide_voss` (by letter at first: Ingersoll passes on a note Voss sent to the hotel asking for "anyone who can still shoot").
- **Zone:** `z03_hollow_fields`
- **Beats:**
  1. The player takes the ridge road inland to Thessaly Farm. The orchard has grown in two months like a forest of thirty years. The apples glow faintly.
  2. **The Merrimack camp (mid-zone haven):** the barn, lamp-lit, where Voss and her last assistant, Lyle, hold out. Voss explains that the flake buried itself in the orchard. Jonas Thessaly, the farmer, tended it, and "fed" it. His family fled to town except for Jonas.
  3. Voss needs her **spectroscope plates** back from the abandoned survey tent in the fields, so she can prove the flake and the cistern fragment are "the same body", which would mean the cistern fragment is *pulling*.
  4. The player recovers the plates and fights through blighted livestock and walking scarecrows.
  5. **Mini-boss: Jonas Thessaly, the Orchard-Father** (narrative name; the Enemies agent owns stats and id). Jonas has fused with the burning flake at the heart of the orchard, in the old well-pit. He believes he is protecting his trees. On death, the flake cracks and the player takes the **Thessaly Shard**. It hums towards the town, towards the church.
  6. **Return to Voss:** she reads the plates and the shard. The shard is a compass. She shows the player how to "read the sky correctly": the wrong stars over Marrow Harbor are a map, and the player sees a new star burn in their own Constellation. **This is the +1 passive point.** Narratively, the player can now see the Star's chart and chooses where to stand in it.
- **Objectives:**
  - `obj_m03_reach_farm`: Reach Thessaly Farm.
  - `obj_m03_find_voss`: Find the Merrimack expedition camp.
  - `obj_m03_plates`: Recover the spectroscope plates.
  - `obj_m03_orchard_father`: Find what lives at the heart of the orchard.
  - `obj_m03_shard`: Take the Thessaly Shard.
  - `obj_m03_return`: Return to Professor Voss.
- **Reward:** **+1 passive point** (grant id suggestion `reward_passive_point_voss`); XP; Tonic upgrade suggestion: +1 max Tonic charge (Mechanics agent to confirm).
- **Flags:** `flag_hollow_haven_lit`, `flag_orchard_father_dead`, `flag_has_thessaly_shard`, `flag_passive_point_voss`, `quest_m03_complete`. Ada Thessaly's side quest becomes available if not already.

### quest_m04_the_drowned_church — "The Drowned Church"
- **Giver:** `npc_ruth_ingersoll`, with `npc_miriam_coffin` (Crane's former housekeeper, now hiding at the hotel).
- **Zone:** `z04_st_brine`
- **Beats:**
  1. With the shard pointing at the church, Ingersoll plans a raid. Miriam Coffin tells the player how to get into the undercroft: through the **sacristy tide-door**, which opens only at low water with the **Sexton's Key**. Miriam's late husband was the sexton, and the key is still on his body in the nave. ("They sat him in the front pew. He's still there.")
  2. The player climbs the bluff to St. Brendan-by-the-Sea, a granite church split down the middle where the nave slumped into the tide-caves. The Congregation sings inside.
  3. **Mid-zone haven:** the **Lady Chapel**, where Miriam used to keep the votive candles. The player relights the votive rack.
  4. The player recovers the **Sexton's Key** from the front pew. It is a tragic beat: the sexton, Eben Coffin, is Tidebound and still sitting. Saying his name makes him pause (World Bible, rule of names).
  5. **Undercroft:** flooded crypts and an older chapel beneath. The Gnawing Mother is hinted at here: walls that scratch, and rats wrong in a different way from the Hue.
  6. **Elite: Deacon Absalom Hurd, the Lantern-Deacon** (narrative name; the Enemies agent owns stats and id). He is the cannery owner who became Crane's right hand, with a lantern that burns Hue-flame. He guards the **cistern stair**.
  7. Beyond him, the player finds **Crane's Sermon Book** and learns the timeline: Crane rowed out, was shown his drowned wife and son "waiting below", and agreed to bring the town to them. The Answering is set for the next spring tide, which is **tonight**.
  8. Ingersoll meets the player at the cistern stair, shotgun in hand. "I'll hold the stair. Go."
- **Objectives:**
  - `obj_m04_speak_miriam`: Speak to Miriam Coffin.
  - `obj_m04_reach_church`: Enter St. Brendan-by-the-Sea.
  - `obj_m04_light_chapel`: Relight the candles in the Lady Chapel.
  - `obj_m04_sexton_key`: Recover the Sexton's Key.
  - `obj_m04_undercroft`: Descend through the tide-door into the undercroft.
  - `obj_m04_lantern_deacon`: Defeat the Lantern-Deacon.
  - `obj_m04_sermon_book`: Read Father Crane's Sermon Book.
- **Reward:** XP; guaranteed unique drop from the Lantern-Deacon's table (suggestion: `uniq_lantern_of_the_low_mass` or `uniq_st_brendans_drowned_medal`); cistern stair waypoint.
- **Flags:** `flag_church_haven_lit`, `flag_has_sexton_key`, `flag_eben_named`, `flag_lantern_deacon_dead`, `flag_read_sermon_book`, `quest_m04_complete`.

### quest_m05_the_tide_bishop — "The Tide-Bishop"
- **Giver:** automatic on `quest_m04_complete`. Ingersoll gives the final line at the stair.
- **Zone:** `z05_cistern`
- **Beats:**
  1. **Descent:** the smugglers' tunnels, now ribbed with something like coral. Hearers kneel in the water, singing. Many of them don't attack unless provoked; they are waiting. (Optional design: the player can walk past kneeling Hearers. Attacking them is allowed but costs Sanity.)
  2. **Whitcombe's last cylinder:** a phonograph left on a ledge. It plays Whitcombe's final recording, made in the cistern after he was taken down: "If you've come, the letter reached you. I didn't send it." This is the hook into the ending.
  3. **The Arena:** a vast flooded cavern with a ring of drowned pews. The fragment hangs above the water, held by chains and roots. Father Josiah Crane stands in the water in full vestments.
  4. **Pre-fight dialogue.** It has class variants; the Zealot variant is personal.
  5. **Boss fight, three phases** (below).
  6. **Ending** (section 3).
- **Objectives:**
  - `obj_m05_descend`: Descend into the Star-Cistern.
  - `obj_m05_cylinder`: (optional) Listen to the phonograph.
  - `obj_m05_crane`: Confront Father Josiah Crane, the Tide-Bishop.
  - `obj_m05_fragment`: Silence the fragment.
- **Reward:** Boss loot table (with a guaranteed unique chance; suggestion `uniq_the_tide_bishops_thurible`); Act I completion.
- **Flags:** `flag_crane_dead`, `flag_fragment_silenced`, `flag_act1_complete`, `quest_m05_complete`.

---

## 2. The Tide-Bishop: three phases with story meaning

Mechanics and telegraphs belong to the Enemies agent. This section gives each phase a meaning so that animation, VFX, audio and barks can serve it. Bark lines are in `design/dialogue/boss_tide_bishop.json`.

### Phase 1: "The Sermon" (100%–65%)
Crane is still a man, or wearing one. He fights from the pulpit-stone in soaked vestments, with a crozier made from a ship's boathook. He calls on his congregation: kneeling Hearers rise in waves, and the tide surges on his gestures.
- **Meaning:** this is the *faith* phase. Crane believes. He preaches to the player the way he preached for nine years, with warmth and sorrow, inviting rather than threatening. His attacks are sacraments turned wrong: a baptism as a drowning wave, a benediction as a falling fan of Hue-light.
- **Audio:** the Hymn plays softly in four-part harmony, and Crane's voice is clear and human.

### Phase 2: "The Mouth Opens" (65%–30%)
The fragment descends. Crane opens his mouth and the Star speaks through it in the Hue: light pours from his throat and eyes. His body lengthens and the vestments split. His speech fractures into two voices: Crane's, and a chord.
- **Meaning:** the *possession* phase, and the truth under the faith. The player sees what Crane saw at sea: brief Sanity-driven visions of a beach facing the wrong way, and a woman and child standing in the surf who are not quite his wife and son. The Star used Crane's grief as a door. Eldritch damage and Dread peak here. Hallucinated Hearers mix with real ones.
- **Audio:** the Hymn goes atonal, and whispers increase.

### Phase 3: "Low Tide" (30%–0%)
The cistern drains in one terrible breath as the sea outside draws back. **Oth-Ammaru**, the Patient Tide, notices. The ground tilts. Crane is now half-fused to the fragment by roots of Hue-glass, and he is *afraid*. He fights to keep the Star's attention on the player and not on himself. Between attacks, the human Crane surfaces, begging.
- **Meaning:** *repentance and cost*. The Star does not care about Crane; nothing down there ever did. His last lucid lines are an apology to the town and, if the player is a Zealot, to them by name. When he falls, the fragment cracks.
- **Audio:** silence except for the deep tide-pull, a sub-bass breath, and then the Hymn returns all at once and *stops*.

### Death
Crane's final line depends on the class. The fragment goes dark, and the water rushes back in (the player must reach the cistern stair: a short timed escape, or a cutscene if Level Design prefers).

---

## 3. Act I ending

1. **The stair:** Ingersoll is waiting, wounded but alive. The Congregation's survivors above have stopped singing. Some are weeping, some are just people again, and some do not wake.
2. **The hotel:** Delphine Rook puts out one lamp in the window for the first time since August. "Just the one. Let's not be greedy."
3. **The epilogue card (narrator):** in Marrow Harbor the Hymn has stopped. Off Grey Rock, the water glows brighter than it has since August. The tide goes out for an hour and eleven minutes and does not come back on schedule.
4. **Whitcombe's voice (the Choir):** a final whisper in the UI, then voiced: "Thank you. Thank you. Now write to the next one." The last words are not quite his.
5. **Flag:** `flag_act1_complete`. The game returns the player to the hub, and the free-roam continues for farming.

If the player dies to the boss, no story change happens; they respawn at the cistern stair waypoint and the "death bark" from Crane plays (see the boss dialogue file).

---

## 4. Side quests

### quest_s01_the_dark_lamp — "The Dark Lamp"  **[+1 PASSIVE POINT]**
- **Giver:** `npc_dutch_calloway`, in the back room of Pell's Chandlery (unlocked after `quest_m02_salt_and_silence` starts).
- **Zone:** `z02b_lighthouse` (Grey Rock Light, off the Saltworks)
- **Story:** Dutch's boats steer by Grey Rock Light, and since August it has shone the Hue. Three boats have run onto the rocks, singing. He wants the light put right: "a clean flame, the old kind". He also wants to know what happened to his paid man, the keeper **Abijah Lowe**.
- **Beats:**
  1. Cross the tidal causeway from the Saltworks at low water.
  2. Fight up the keeper's cottage and the tower stair, where the walls are wet with Hue-light.
  3. Find **Abijah Lowe**, who is still alive and half-changed, at the lamp room. He has been *trying to keep the Hue in the lens*, so it shines out to sea and not onto the town. He is protecting Marrow Harbor in his way. The player learns the light is holding something back: the reef (Yhemma) answers the lamp.
  4. **Choice:**
     - **Relight with clean flame** (Dutch's request): the Hue goes out, the rum boats can land, and Abijah dies at peace. Flag `flag_lamp_clean`.
     - **Leave the Hue burning**, as Abijah begs: the town stays shielded, Dutch's trade stays dead, and Dutch is angry but pays half. Flag `flag_lamp_hue`. This is an Act II seed: the reef stays asleep longer.
  5. Either way, Abijah gives the player the **Keeper's Prism**, a lens shard. Looking through it, the player sees their Constellation clearly. **This is the +1 passive point.**
- **Objectives:**
  - `obj_s01_cross_causeway`: Cross the causeway to Grey Rock Light.
  - `obj_s01_climb_tower`: Climb the lighthouse.
  - `obj_s01_find_keeper`: Find the keeper.
  - `obj_s01_decide_lamp`: Decide what the lamp should burn.
  - `obj_s01_return`: Return to Dutch Calloway.
- **Reward:** **+1 passive point** (`reward_passive_point_lowe`); the unique charm `uniq_keepers_prism` (given by Abijah); gold from Dutch (full or half). If `flag_lamp_clean`, Pell's stock gains contraband (Gunfighter-leaning items).
- **Flags:** `flag_lamp_clean` OR `flag_lamp_hue`, `flag_abijah_met`, `flag_passive_point_lowe`, `quest_s01_complete`.

### quest_s02_what_the_water_kept — "What the Water Kept"
- **Giver:** `npc_tom_greeley`, a changed fisherman sitting on the hotel steps who won't come inside ("the lamps hurt now").
- **Zone:** `z02_saltworks`
- **Story:** Tom's wife Nell walked into the water at the Saltworks in September. Tom is turning too, and he knows it. He asks the player to find Nell, "or what's left", in the flooded fish-houses and bring back her wedding ring, so he has something to bury that isn't the sea's.
- **Beats:** Find Nell's net-loft. Nell is Tidebound, singing to an empty cradle. She is a unique-named enemy, or non-hostile if the player says her name (dialogue choice at the encounter: `flag_nell_named`). Recover the ring.
- **Choice on return:** give Tom the ring (he says goodbye and walks into the sea at dawn, peacefully: `flag_tom_walked`), or keep the ring and tell him to hold on (he stays, and appears in Act II changed but kind: `flag_tom_stayed`).
- **Objectives:** `obj_s02_find_nell`, `obj_s02_ring`, `obj_s02_return`.
- **Reward:** XP; if given, Tom gives his grandfather's gutting knife as a magic item. If kept, the player keeps `uniq_the_ring_that_came_back`.
- **Flags:** `flag_nell_named`, `flag_tom_walked` OR `flag_tom_stayed`, `quest_s02_complete`.

### quest_s03_a_song_for_ada — "A Song for Ada"
- **Giver:** `npc_ada_thessaly`, aged 11, Jonas Thessaly's daughter, staying at the hotel under Rook's care.
- **Zone:** `z03_hollow_fields`
- **Story:** Ada's mother's music box is in the farmhouse. When it played, "the humming in the walls stopped". Ada wants it back, and she asks the player not to hurt her father "if he's still in there".
- **Beats:** Find the farmhouse in the Hollow Fields, which is overgrown and full of roots. Recover the **music box** from the nursery. Optional: find Jonas's last letter to Ada (`lore_jonas_to_ada`). Return it. If the Orchard-Father is dead, Ada asks the player whether he said anything. The player chooses a kind lie or the truth.
- **Objectives:** `obj_s03_farmhouse`, `obj_s03_music_box`, `obj_s03_return`.
- **Reward:** XP; the music box tune is played in the hotel (an audio hook) and Ada's gift, a rare charm "Ada's Lucky Horseshoe Nail". Suggestion to the Items agent: a rare charm with small Sanity regeneration.
- **Flags:** `flag_music_box_returned`, `flag_ada_told_truth` OR `flag_ada_told_kindly`, `quest_s03_complete`.

### quest_s04_the_parish_register — "The Parish Register"
- **Giver:** `npc_miriam_coffin`, at the hotel (available once `quest_m04_the_drowned_church` is active).
- **Zone:** `z04_st_brine`
- **Story:** The Congregation renames everyone it takes. Miriam wants the **parish register** from the vestry so the town can remember who they really were. "If nobody writes their names, then he's won, whatever you do to him."
- **Beats:** The vestry is guarded by a rare *Choir pack*. Recover the register and read it: the last pages are written over in a different hand, with old names crossed out and new names given ("Sister Sounding"). Return it to Miriam.
- **Objectives:** `obj_s04_vestry`, `obj_s04_register`, `obj_s04_return`.
- **Reward:** XP; Miriam's blessing. Suggestion: a permanent +5 max Sanity, or a Sanity-regen buff for the boss fight (Mechanics to decide); 3 Reagents.
- **Flags:** `flag_register_recovered`, `quest_s04_complete`. In the ending, if set, Rook reads names aloud in the hotel (an extra epilogue line).

---

## 5. Zone-by-zone beat summary (for Level Design)

| Zone | Story beats placed in zone |
|---|---|
| `z00a_museum_ruin` | Front door, Amos Tilley (dying), galleries, research room, the stone |
| `z00m_museum` | Miss Wainwright and the letter, Penhallow (shop), Miss Oakes (archive), Tilley alive, stash, waypoint, train |
| `z01_rail_cut` | The letter read on the train, Hollis Marsh (dying), ridge gibbet, waypoint, road to town |
| `z00_marrow_harbor` | Rook (stash/hotel), Pell (vendor), Ingersoll, Miriam, Ada, Tom (hotel steps), Dutch (Pell's back room), waypoint obelisk |
| `z02_saltworks` | Harbourmaster's Office haven, cold-house surgery and casebook, Nell's net-loft (s02), causeway to Grey Rock |
| `z02b_lighthouse` | Keeper's cottage, tower, Abijah Lowe, lamp choice (s01) |
| `z03_hollow_fields` | Merrimack camp haven (Voss), survey tent plates, farmhouse (s03), well-pit mini-boss (Orchard-Father) |
| `z04_st_brine` | Nave and front pew (Eben Coffin), Lady Chapel haven, vestry (s04), tide-door, undercroft, Lantern-Deacon, Sermon Book |
| `z05_cistern` | Kneeling Hearers, Whitcombe's phonograph, arena, Crane, collapse/escape |

---

## Objections to canon
None. The mini-boss (Orchard-Father) and elite (Lantern-Deacon) names are narrative suggestions; if the Enemies agent names them differently, the Lead should pick one and this doc will follow.
