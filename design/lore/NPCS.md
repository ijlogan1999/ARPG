# NPCS — Act I cast

Owner: Lore & Narrative. Each NPC has a stable id, a role, a location and a paragraph of background, plus **voice and direction notes** for the voice-over sessions later. Dialogue is in `design/dialogue/<npc>.json`.

General VO direction: this is 1928 coastal Massachusetts. Use non-rhotic, clipped North Shore Yankee speech for locals and Boston or general American for outsiders. Keep the delivery understated. The horror lands harder when people talk about it plainly. Avoid melodrama except where noted.

---

## npc_amos_tilley — Amos Tilley, Night Watchman
- **Location:** `z00a_museum_ruin`, just inside the front door (dying); `z00m_museum`, entrance hall (alive). **Role:** gives the player the first weapon.
- **Voice:** an old Arkham man, plain and polite. **Direction:** in the ruin he is more worried about the player than about himself; afterwards he remembers none of it.

## npc_constance_wainwright — Constance Wainwright, Curator
- **Location:** `z00m_museum`, great hall. **Role:** closes m00, gives m01 and Whitcombe's letter.
- **Voice:** precise, dry, educated. **Direction:** she notices more than she says.

## npc_silas_penhallow — Silas Penhallow, Museum Shopkeeper
- **Location:** `z00m_museum`, great hall. **Role:** main shop and crafting; shares Pell's stock.

## npc_winifred_oakes — Winifred Oakes, Archivist
- **Location:** `z00m_museum`, great hall. **Role:** background on the stone and on Marrow Harbor.

## npc_hollis_marsh — Hollis Marsh, Stationmaster (the dying contact)
- **Location:** `z01_rail_cut`, signal box. **Role:** contact who hands on the quest and the key, then dies.
- Hollis is sixty-one. He has kept the Marrow Harbor depot since the Boston & Maine spur opened, and he is Delphine Rook's oldest friend. He walked out to Gallows Cut because Whitcombe's letter said a train "would be allowed through". He did not understand what that meant until the fog came. He is gutted by something he never saw, and he spends his last minutes making sure the player gets the key and the warning. He is decent, frightened and stubborn to the end.
- **Voice:** a reedy older man, thick North Shore accent, wet breathing. He speaks in short bursts and loses breath mid-sentence. **Direction:** do not play the death big. He is embarrassed to be dying in front of a stranger. His last line is almost conversational.

## npc_delphine_rook — Mrs. Delphine Rook, Proprietor of the Lamplight Hotel (stash keeper)
- **Location:** `z00_marrow_harbor`, the Lamplight Hotel front desk. **Role:** stash, safe-haven keeper, emotional anchor of the hub.
- Delphine is fifty-five, a widow and the fourth Rook to run the hotel. When the Hue came, she lit every lamp in the building and has not let one go out since. She sleeps in two-hour shifts to trim wicks. She is dry, unsentimental and fiercely hospitable, and she feeds anyone who comes through the door, Tidebound or not, as long as they stay on the far side of the salt line. She guards the guests' strongboxes (the stash) in the hotel's old vault. She has heard scratching in the cellar wall for years and has decided not to mention it.
- **Voice:** a low alto, Yankee flat, very dry wit and few wasted words. **Direction:** warmth shown through action, never stated. She never raises her voice. When she is frightened she gets *more* practical.

## npc_ozias_pell — Ozias Pell, Chandler (hub vendor)
- **Location:** `z00_marrow_harbor`, Pell's Dry Goods & Chandlery. **Role:** vendor who buys, sells and identifies items.
- Ozias is forty-four. He sells rope, lamp oil, salt, shotgun shells, tinned beans and, these days, "curiosities" that townsfolk bring in from the edges. He identifies items with a jeweller's loupe and a pinch of salt: if the salt goes clear, he charges extra. He is a cheerful mercenary who believes commerce is the last sane thing in town. He lets Dutch Calloway use his back room and doesn't ask questions. He is kind under the patter and gives credit to widows.
- **Voice:** a quick tenor, salesman's patter and big vowels, with a laugh that ends too soon. **Direction:** keep it bright and fast, with a flicker of fear when the player sells him something Hue-touched.

## npc_ruth_ingersoll — Special Agent Ruth Ingersoll, Bureau of Investigation
- **Location:** `z00_marrow_harbor`, hotel parlour; later the cistern stair in `z04_st_brine`. **Role:** main quest giver (m02, m04, m05).
- Ruth is thirty-four, one of a handful of women agents the Bureau still employs. She was a Navy telephone operator in the war, then a law clerk, then this. She came to investigate a mass drowning and has stayed seven weeks. She keeps a typed file on every Walk, every Tidebound sighting and every member of the Congregation, and she has started to dream in carbon paper. She doesn't believe in the supernatural. She believes in Crane, and in what men do to each other in the name of the supernatural. Over Act I she is forced to believe more, and she hates it.
- **Voice:** a clear Boston alto, clipped and precise like dictation. **Direction:** professional calm hiding exhaustion. She allows one crack in Act I, at the cistern stair.

## npc_adelaide_voss — Professor Adelaide Voss, Merrimack University
- **Location:** `z03_hollow_fields`, the Merrimack camp in Thessaly's barn. **Role:** quest giver (m03); grants the first quest passive point.
- Adelaide is fifty. She is a geologist and spectroscopist, and the first woman to hold a chair at Merrimack, which she won by being right more often than the men around her. She came with five students and staff. Two walked into the orchard, one went home raving, one died of something in his lungs that glowed, and Lyle Haskett remains. She is brilliant, sardonic and running on coffee and fury. She has started to understand the Hue *as a language*, which terrifies her more than anything that has tried to eat her.
- **Voice:** a crisp mid-Atlantic academic, fast and precise, with dry humour. **Direction:** lecture cadence that speeds up when she is frightened. When she talks about the dead students, she slows almost to a stop.

## npc_dutch_calloway — Vincent "Dutch" Calloway, Night-Tide Company
- **Location:** `z00_marrow_harbor`, back room of Pell's. **Role:** side quest giver (`quest_s01_the_dark_lamp`).
- Dutch is thirty-nine and a former merchant mariner. He lost the top of his left ear to a Coast Guard bullet off Gloucester. He runs the rum trade on this stretch of coast with ledger-book precision and a rule against killing anyone he doesn't have to. His crews are local boys, and three of them are on the rocks at Grey Rock now. He wants the light fixed for money, but also because he hired those boys and he'd like someone to tell him it wasn't his fault. It was, partly.
- **Voice:** a quiet baritone, slow and even, with a Gloucester waterfront accent. **Direction:** never threatening on the surface. The menace is in the pauses. He is a businessman first.

## npc_miriam_coffin — Miriam Coffin, Sexton's Widow
- **Location:** `z00_marrow_harbor`, hotel kitchen. **Role:** quest giver (m04 info; `quest_s04_the_parish_register`).
- Miriam is sixty-three. She kept house for Father Crane for nine years and adored him. Her husband Eben was the sexton. She was there when Crane came back up the slipway dry, and she was the first to stop going to his services. She left when he began renaming people. Eben stayed. She knows every door, stair and key in St. Brendan's. She is devout in the old way and furious in a way she has no words for, so she peels potatoes very hard.
- **Voice:** an elderly North Shore woman with a church-hall cadence and soft vowels. **Direction:** gentle, then suddenly iron when she talks about Crane. She speaks of Eben in the present tense, then corrects herself.

## npc_ada_thessaly — Ada Thessaly, Farmer's Daughter
- **Location:** `z00_marrow_harbor`, the hotel stairs. **Role:** side quest giver (`quest_s03_a_song_for_ada`).
- Ada is eleven. Her mother died in 1926, and her father Jonas became the Orchard-Father. She walked to town alone in September, carrying her school satchel and a jar of the glowing apples, which Rook threw in the harbour. She is serious, observant and too old for her age. She draws the wrong stars in a composition book. She is the clearest-eyed person in Marrow Harbor about what has happened, and she still hopes her father is "in there".
- **Voice:** a young girl (cast a child or a young-sounding adult) with a rural Essex County accent. **Direction:** matter-of-fact, never cute. She becomes very quiet, not tearful, on the emotional lines.

## npc_tom_greeley — Tom Greeley, Fisherman (changed)
- **Location:** `z00_marrow_harbor`, the hotel front steps (he won't come inside). **Role:** side quest giver (`quest_s02_what_the_water_kept`).
- Tom is thirty and has fished out of Marrow Harbor all his life. His wife Nell walked into the water in September. He is changing: his skin is cool and pearly, his eyes reflect lamplight like a dog's, and the Hymn is in his ears all the time. He knows exactly what is happening to him and has decided to be polite about it. He is a victim, and the most sympathetic face of the Changed. Nobody in town shuns him, but he sits outside so he won't frighten the children.
- **Voice:** a young local man, soft-spoken, with a faint harmonic doubling on certain words that audio can add as an effect. **Direction:** gentle, sad and a little amused at himself. Never play him as monstrous.

## npc_abijah_lowe — Abijah Lowe, Keeper of Grey Rock Light
- **Location:** `z02b_lighthouse`, the lamp room. **Role:** side quest NPC; gives `uniq_keepers_prism` and the second passive point.
- Abijah is seventy-two and has kept Grey Rock since 1889. He took Dutch's money to show a green lamp on clear nights because the Lighthouse Service pension is a joke. When the Star fell he saw it hit the water from the gallery. He has been exposed longer and more closely than anyone alive, and he understood something no one else did: the lens can *aim* the Hue. He turned it out to sea, towards the reef, and it has been holding something down. He is half-changed, half-blind and completely lucid.
- **Voice:** a very old Down East man with a slow, salt-cured voice. **Direction:** calm authority. He has made peace with dying and is only worried about getting the explanation right before he goes.

## npc_edmund_whitcombe — Dr. Edmund Whitcombe (deceased; the letter-writer)
- **Location:** heard in the intro letter (narration), in his casebook (lore), in the phonograph cylinder in `z05_cistern`, and in the Choir's whispers. **Role:** inciting voice and mystery.
- Edmund was fifty-two, Marrow Harbor's only physician, and a former Army Medical Corps captain who served in France. He was the first to chart the changes, the first to refuse Crane, and on 11 October he was the first found drowned in fresh-drawn seawater in a locked house. Whether he wrote the letter is the Act's quiet mystery. He is in the Choir now. He is the player's link to every class: the Scholar's correspondent, the Gunfighter's surgeon and the Zealot's family doctor.
- **Voice:** a warm, educated Boston Brahmin baritone, tired. **Direction:** the letter is read intimate and urgent. The phonograph has a period recording filter, and he is terrified but trying to sound calm. In the Choir, his voice should drift subtly out of tune in the last line.

## npc_josiah_crane — Father Josiah Crane, the Tide-Bishop (Act boss)
- **Location:** `z05_cistern`, the arena. **Role:** Act I boss. Dialogue is in `boss_tide_bishop.json`.
- Josiah was fifty-eight. He was a gentle, scholarly priest who came to Marrow Harbor in 1919 after his wife Clara and infant son Samuel died of the influenza. He was beloved and a fine preacher, and he trained the Zealot for the priesthood. On the third night after the fall he rowed out alone to the glow, and below the water he was shown Clara and Samuel waiting on a beach that faced the wrong way. He came back to bring the whole town to them. He is not lying. He believes every word, and that is the horror. In the final phase the Star stops needing him, and he understands at last what he has done.
- **Voice:** a resonant older baritone and pulpit-trained, beautiful and warm. **Direction:** Phase 1 is a tender sermon. In Phase 2, layer a second voice, a held chord pitched beneath him; the line reads should be calm and slightly too slow. Phase 3 is raw, breathless and human, frightened, with no reverb. The death line is a whisper.

---

## The sleepwalkers of the Tide Marsh

- **Orrin Tuck** (`npc_orrin_tuck`), net-mender. Voice: an old bass, embarrassed. **Direction:** he would rather talk about his shoes than about where he was going.
- **Lettie Vane** (`npc_lettie_vane`), schoolteacher. Voice: a clear classroom voice with the certainty gone out of it. **Direction:** she is taking attendance in her head.
- **Caleb Stroud** (`npc_caleb_stroud`), cooper. Voice: a big man speaking softly. **Direction:** asks after others before himself.
- **Nan Purdy** (`npc_nan_purdy`), laundress. Voice: quick and warm. **Direction:** talks so that it will not be quiet.
- **Amory Finch** (`npc_amory_finch`), postal clerk. Voice: a light tenor, precise. **Direction:** the letter bothers him more than the sea does.
- **Edith Sayle** (`npc_edith_sayle`), widow of a trawlerman. Voice: low and steady. **Direction:** she is not sure she is grateful, and she is too honest to hide it.
- **Enoch Gage** (`npc_enoch_gage`), ferryman of the tide marsh. Voice: gravel and salt. **Direction:** he has watched this for weeks, and tonight it was his turn.

## Unnamed / supporting voices (narrative suggestions; Enemies agent owns final ids)
- **narrator**: the intro and epilogue cards. A neutral older voice, like a radio serial announcer playing it straight.
- **Lyle Haskett**: Voss's surviving assistant, who is mentioned and does not speak in this slice.
- **enemy_hearer**: Congregation Hearers. Kind-voiced townsfolk with a Hymn undertone.
- **enemy_orchard_father**: Jonas Thessaly (mini-boss). A farmer's voice through bark and sap.
- **enemy_lantern_deacon**: Absalom Hurd (elite). A booming cannery-owner baritone, prideful.
- **enemy_nell_greeley**: Nell, the Tidebound wife (s02). She only hums a lullaby, with one line.
- **whisper**: the Choir Beneath. A layered mix of many voices that audio processes; see `barks.json`.
