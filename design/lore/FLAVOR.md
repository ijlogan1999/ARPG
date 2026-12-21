# FLAVOR — zone cards, lore pickups, unique item flavor

Owner: Lore & Narrative. All text is original. It is written for on-screen reading and for voicing later, in the narrator's voice for zone cards and the author's voice for pickups.

---

## 1. Zone entry text

Shown on zone entry as a title, a subtitle and 2–3 sentences. Ids match CANON.

### `z01_rail_cut` — Gallows Cut
*The Boston & Maine spur, two miles west of Marrow Harbor*
The rails run into the fog and the fog does not end. Somewhere ahead an engine still breathes, though no one is left to feed it. On the ridge the old county gibbet creaks, and something on it is humming.

### `z00_marrow_harbor` — Marrow Harbor
*Essex County, Massachusetts. Population: uncertain.*
Every window on Front Street holds a lamp, and every threshold a line of salt. The people who are left watch the harbour the way you watch a dog that has bitten once. Above the rooftops the stars are in the wrong places, and everyone has stopped mentioning it.

### `z02_saltworks` — The Saltworks Wharf
*Fish-houses, canneries, and streets the tide now keeps*
The cannery lines still run, though no one has worked them since September. Seawater stands in the streets at every tide and goes out a little less each time. Something in the cold-houses has been keeping very still.

### `z02b_lighthouse` — Grey Rock Light
*A tidal islet, a causeway, and a lamp that should be white*
Grey Rock Light has shone every night since 1871. It still does, but no longer in any colour a ship would know. The causeway opens at low water and closes behind you.

### `z03_hollow_fields` — Thessaly Farm & The Hollow Fields
*The ridge road, two miles inland*
In August this was a ten-acre orchard. Now it is a forest, and the apples glow in the dark like lamps someone forgot to put out. The cattle stand at the fence and face the sea, and they have not moved in weeks.

### `z04_st_brine` — St. Brendan-by-the-Sea
*Parish church of Marrow Harbor, consecrated 1838*
The church split in September, and half the nave slid down into the tide-caves without a single pew overturning. The bell rings on its own at the turn of every tide. Inside, the congregation is still singing.

### `z05_cistern` — The Star-Cistern
*Beneath the town*
The smugglers dug these cisterns to hide brandy from the King's men. Now the water is black and warm, and it hums. At the bottom of everything something hangs in the dark, giving off a light your eyes keep trying to forget.

---

## 2. Lore pickups

Ids are `lore_*`. "Zone" is where Level Design should place each pickup, with a suggested spot. Reading a pickup marked **[Sanity]** should cost a small amount of Sanity (Mechanics to tune). That cost belongs to forbidden or Hue-written texts.

### `lore_whitcombes_letter` — Letter, on surgery letterhead
**Zone:** `z01_rail_cut` (given in the intro; also in the inventory journal from the start)
> Marrow Harbor, Tues. 16th Oct. 1928
>
> My friend,
>
> I have no right to ask, and I am asking. Come to Marrow Harbor as soon as this reaches you. The train will be allowed through. Take a room at the Lamplight Hotel; Mrs. Rook will know your name.
>
> Something came down into the sea in August, and the town is answering it. I have tried medicine and I have tried reason. I need someone the thing has already noticed.
>
> Do not drink the water. Do not look long at anything that is the wrong colour.
>
> I will meet you if I can.
>
> — E. Whitcombe, M.D.

### `lore_conductors_watch` — Engraved pocket watch, stopped
**Zone:** `z01_rail_cut`, first carriage
> *To Walter, thirty years on the line. From the men of the B. & M.*
> The hands stopped at 4:51. The glass is cold. When you hold it to your ear it is not ticking, it is singing, very softly, a note too low to whistle.

### `lore_gibbet_broadside` — Torn broadside nailed to the gibbet post, 1764
**Zone:** `z01_rail_cut`, ridge gibbet
> ...HANGED at this place for the drowning of three souls at Marrow Cove, he having led them into the Sea at night, saying the Water was WARM and a Light was in it that called them by Name. He went to the rope singing, & would not Repent, & the Crowd heard the Tide answer him though the Sea is two miles hence...

### `lore_rook_ledger` — The Lamplight Hotel guest ledger
**Zone:** `z00_marrow_harbor`, hotel front desk
> Aug 9. — Mr. & Mrs. Fenn, Salem. Rm 4. (left at dawn without paying, both barefoot)
> Aug 14. — Prof. A. Voss + 5, Merrimack Univ. Rms 6–8. (moved to Thessaly's 22nd)
> Sept 2. — Agent R. Ingersoll, Bureau of Investigation. Rm 2. (still here)
> Sept 30. — No arrivals. Lamp oil: 40 gal. ordered from Pell. Delivered 22.
> Oct 21. — Reserved Rm 3 per Dr. W. — "my friend, arriving by train." Paid in advance, in cash, dated Oct 20. Dr. W. buried Oct 13. D.R.

### `lore_pells_price_list` — Price card behind Pell's counter
**Zone:** `z00_marrow_harbor`, Pell's Chandlery
> LAMP OIL, per gal. — 40¢ ~~22¢~~
> SALT, coarse, per lb. — $1.10 ~~4¢~~
> SHOT SHELLS, 12 ga., box — 90¢
> CANDLES, church, dozen — inquire
> IDENTIFYING CURIOSITIES — 25¢, or more if the salt goes clear
> NO CREDIT. (Except widows. — O.P.)

### `lore_cannery_notice` — Notice pinned at the Coffin & Sons gate
**Zone:** `z02_saltworks`, cannery gate
> NOTICE TO ALL HANDS
> The lines will run as usual. Any man or woman absent without cause will be docked. Any hand who hears music on the gutting floor is to report it to the foreman and NOT to sing along. Water from the yard pump is NOT for drinking until further notice.
> — A. Hurd, Prop.

### `lore_casebook_excerpt` — Whitcombe's Casebook, loose page **[Sanity]**
**Zone:** `z02_saltworks`, cold-house surgery (quest item; its text is also shown as a pickup)
> Patient 31, Mrs. N. G., 27. Body temp. 91°F, steady, *comfortable*. Pupils reflect lamplight green-violet. Hears "the chord" continuously; says it is "like being held". Asked whether she was afraid, she said: "Only of the lamps, Doctor."
>
> Every case drew water from the parish pump or bathed in the cove. The parish pump draws from the old cisterns. Crane came again tonight and asked me to help him "bring the light ashore". I refused. He thanked me as if I had agreed.

### `lore_harbourmaster_log` — Harbourmaster's tide log
**Zone:** `z02_saltworks`, Harbourmaster's Office (haven)
> Aug 10 — High water 4 min. early. Light over Grey Rock steady all night. Colour: (blank).
> Aug 19 — High water 9 min. early. Sea temp. at the slip, 71°F. In August. Up here.
> Sept 7 — High water 22 min. early. Four walked from the slip at low tide. Did not run. Smiling.
> Oct 3 — Tide does not keep its tables now. I keep writing them anyway. Somebody should.

### `lore_lowe_journal` — Keeper's journal, Grey Rock Light **[Sanity]**
**Zone:** `z02b_lighthouse`, keeper's cottage
> I saw it come down. I was on the gallery trimming. It did not fall so much as *arrive*, the way a thought arrives.
>
> The light from the water came up the tower and into the lens and the lens took it. Glass loves light, any light. I have turned the lens to sea. The Hue goes out over the reef now instead of over the town. The reef doesn't like it. I hear the reef. Out there, under the swell, something old and many-mouthed has been keeping this coast for a long time, and now it is dreaming the wrong dream.

### `lore_rumrunner_manifest` — Water-stained cargo manifest, Night-Tide Co.
**Zone:** `z02b_lighthouse`, wreck on the causeway rocks
> 40 cs. "Maple Syrup" (Canadian)
> 12 cs. "Medicinal" (Scotch)
> Crew: J. Pruitt, S. Doane, B. Medeiros.
> Landing: Grey Rock, green lamp, 2 a.m.
> *(Pencilled on the back, shaky:)* lamp was never green. Billy said it was beautiful. He steered right for it. Didnt even look at the rocks.

### `lore_voss_field_notes` — Merrimack field notebook, Prof. A. Voss
**Zone:** `z03_hollow_fields`, Merrimack camp
> Spectroscope, sample T-4 (apple flesh). Usual lines, plus one at 512 nm-ish that *moves* when observed through the eyepiece and does not move on the photographic plate. I have checked the instrument three times. I am now checking myself.
>
> Lyle asks whether the Hue is a substance or a signal. I said "yes" and he thought I was being clever. I wasn't.

### `lore_jonas_to_ada` — Unsent letter, farmhouse kitchen
**Zone:** `z03_hollow_fields`, Thessaly farmhouse
> Ada,
> I know you're angry I made you go. The trees need me and you don't, not like they do. That sounds hard. It isn't meant hard. Your mother's music box is in the nursery. Don't come for it. I'll bring it when the harvest's in.
> The apples are sweeter than they've ever been. I ate one this morning and I could hear your mother laughing in it.
> — Pa

### `lore_county_extension_report` — Typed report, Essex County Agricultural Extension
**Zone:** `z03_hollow_fields`, survey tent
> Visited Thessaly Farm 30 Aug. re: reports of "rapid fruiting". Orchard approx. 3x normal height. Fruit luminous at dusk. Cattle (11 head) standing at east fence, facing coast, unresponsive, not eating, *not losing weight*. Recommend: quarantine, soil samples. Recommend: someone other than me.

### `lore_parish_bulletin` — St. Brendan's parish bulletin, 2 Sept. 1928
**Zone:** `z04_st_brine`, narthex
> THIS WEEK AT ST. BRENDAN'S
> Sunday: Morning Below (all welcome; come as you are — come wet)
> Wednesday: Hearing (in the undercroft, low tide)
> Friday: Naming of those Gone Ahead
> Ladies' Auxiliary bake sale CANCELLED. Please do not bring the apples.
> "Do not fear the water. The water has always loved you." — Fr. J. C.

### `lore_eben_coffins_note` — Note in the sexton's coat pocket
**Zone:** `z04_st_brine`, front pew
> Miriam —
> I'm staying because somebody has to keep the doors and he can't do it himself now. Not with his hands like that. I'll keep the key on me. If you come for it I'll know you, I promise you I will. Even if I don't.
> — E.

### `lore_crane_sermon_book` — Father Crane's Sermon Book, last entries **[Sanity]**
**Zone:** `z04_st_brine`, undercroft (quest item for m04)
> I went out to drown. I will be honest now: that is why I rowed out. I wanted to go to Clara and the boy.
>
> And they were there. Below. On a shore that faces away from the sun. Clara said, "You were always too slow, Josiah." She was laughing.
>
> They told me the door is open now, and it will not stay open. Bring them, she said. Bring them all. No one need ever be left on the dry side again.
>
> The Answering: the spring tide of the 27th. Every soul. I will not lose another.

### `lore_undercroft_scratchings` — Scratches on the undercroft's older wall **[Sanity]**
**Zone:** `z04_st_brine`, the nameless lower chapel
> The marks aren't letters. They are tally marks, thousands of them, gouged by something with too many fingers and no patience. Beneath them, in old ink on a crumbling plaster patch: *WE BUILT OVER IT SO IT WOULD HAVE A ROOF. FEED IT NOTHING. — 1838*

### `lore_whitcombe_cylinder` — Edison cylinder, labelled "E.W. — last"
**Zone:** `z05_cistern`, ledge before the arena (plays as audio; see `npc_edmund_whitcombe.json` for line-by-line VO)
> They brought me down. I am not hurt. That is the strangest part; nobody here wants to hurt anyone.
>
> If you've come, the letter reached you. I didn't send it. I mean I *wrote* it. I remember writing it. I don't remember being alive when I posted it.
>
> Josiah thinks this is a door. It isn't. It's a mouth, and it's calling to something bigger than it, out past Grey Rock, under the shelf. When that thing answers, it won't come through a door.
>
> Light a lamp for me. I'd like to be remembered as a man who was afraid of the dark.

### `lore_hearers_hymnal` — Waterlogged hymnal, handwritten insert **[Sanity]**
**Zone:** `z05_cistern`, among the kneeling Hearers
> Hymn 1 (Morning Below)
> *Down where the lamps go out, / down where the sun forgets, / the Morning keeps a room for us / and calls us by our names...*
> (The second verse is written in a script that isn't writing. You read it anyway. You will remember the tune for days.)

Count: **19 lore pickups** (z01 ×3, z00 ×2, z02 ×3, z02b ×2, z03 ×3, z04 ×4, z05 ×2).

---

## 3. Eldritch Unique items

The Items agent assigns base types and stats. Each entry gives the id, name, suggested slot, flavor text in italics as shown in tooltips, and a one-line hint of what it should do. Suggested sources point back to quests where relevant.

| # | id | Name | Slot (suggested) |
|---|---|---|---|
| 1 | `uniq_whitcombes_last_lancet` | Whitcombe's Last Lancet | `main_hand` (dagger/scalpel) |
| 2 | `uniq_the_tide_bishops_thurible` | The Tide-Bishop's Thurible | `off_hand` (censer) |
| 3 | `uniq_keepers_prism` | The Keeper's Prism | `charm` |
| 4 | `uniq_the_ring_that_came_back` | The Ring That Came Back | `ring_l` / `ring_r` |
| 5 | `uniq_bitter_harvest` | Bitter Harvest | `hands` |
| 6 | `uniq_last_spike_of_gallows_cut` | The Last Spike of Gallows Cut | `main_hand` (fist/maul) |
| 7 | `uniq_night_tide_chopper` | The Night-Tide Chopper | `main_hand` (tommy gun) |
| 8 | `uniq_the_montfaucon_witness` | The Montfaucon Witness | `main_hand` (revolver) |
| 9 | `uniq_codex_of_the_ninth_fathom` | Codex of the Ninth Fathom | `off_hand` (tome) |
| 10 | `uniq_the_brass_saint` | The Brass Saint | `head` (diving helmet) |
| 11 | `uniq_st_brendans_drowned_medal` | St. Brendan's Drowned Medal | `amulet` |
| 12 | `uniq_tidewalkers` | The Tidewalkers | `feet` |
| 13 | `uniq_lantern_of_the_low_mass` | Lantern of the Low Mass | `off_hand` (lantern) |
| 14 | `uniq_the_undertakers_frock` | The Undertaker's Frock | `body` |

### `uniq_whitcombes_last_lancet` — Whitcombe's Last Lancet
*He cut out what he could. It was never enough.*
*Hint:* Bleed-focused dagger. Bleeding enemies that die restore a little Sanity. Bonus Intellect, so it fits the Scholar or a hybrid.

### `uniq_the_tide_bishops_thurible` — The Tide-Bishop's Thurible
*It still swings when no one holds it, keeping time with a hymn you almost know.*
*Hint:* Boss drop. Periodically emits a pulse of Eldritch damage around you; your Eldritch damage is increased while below `fractured` Sanity; small Sanity drain per pulse.

### `uniq_keepers_prism` — The Keeper's Prism
*Glass loves light. Any light. Abijah taught it to love the right kind.*
*Hint:* Quest reward (`quest_s01_the_dark_lamp`). Increased light radius; reveals Unseen enemies one threshold early; reduced Eldritch damage taken.

### `uniq_the_ring_that_came_back` — The Ring That Came Back
*Found in the belly of a cod, then a gull, then a cod again. It always finds a finger.*
*Hint:* Life on kill and cold resistance; the wearer's Sanity cannot fall below 10 from hallucinations; small increased chance to be targeted by Tidebound.

### `uniq_bitter_harvest` — Bitter Harvest
*Jonas's gloves, sap-stiff, still warm from the orchard. They remember the work.*
*Hint:* Hits apply `burn` as Eldritch-tinged blight that spreads to nearby enemies on death; reduced healing from Tonics.

### `uniq_last_spike_of_gallows_cut` — The Last Spike of Gallows Cut
*Driven in '84, pulled in '28, and it has not stopped ringing since.*
*Hint:* Zealot-leaning STR weapon. Heavy hits release a shockwave (`shock`); bonus stun/stagger; the first hit after a dodge deals double damage.

### `uniq_night_tide_chopper` — The Night-Tide Chopper
*Dutch kept it for "negotiations". The drum holds fifty rounds and none of them are quite lead anymore.*
*Hint:* Tommy gun. Every 10th round in a burst is a Hue tracer that deals Eldritch damage and applies `dread`; increased attack speed while moving.

### `uniq_the_montfaucon_witness` — The Montfaucon Witness
*It saw what happened in the barn. It has never said.*
*Hint:* Gunfighter revolver. The first shot after a reload always crits; crits against bleeding enemies refund a cartridge; no Sanity cost on crit kills.

### `uniq_codex_of_the_ninth_fathom` — Codex of the Ninth Fathom
*Its pages are always damp. The ink is always moving. It is always open to the page you were afraid of.*
*Hint:* Scholar tome. Large bonus to Eldritch spell damage that scales with missing Sanity; Rites cost some Sanity in addition to Will.

### `uniq_the_brass_saint` — The Brass Saint
*A Mark V diving helmet, dented where something tried to knock. The faceplate fogs on the inside with breath that isn't yours.*
*Hint:* High armour helmet. Immune to `dread`; reduced light radius; Sanity loss from seeing horrors is halved; whispers appear more often (cosmetic).

### `uniq_st_brendans_drowned_medal` — St. Brendan's Drowned Medal
*The saint who sailed to find Paradise. Someone pressed him into the sea-floor and he found something else.*
*Hint:* Amulet. Bonus to all resistances; while standing in water, regenerate Life; while in a lamp-lit area, regenerate Sanity.

### `uniq_tidewalkers` — The Tidewalkers
*Nell's sea-boots, still full of water that never drains. They know the way down.*
*Hint:* Boots. Increased movement speed; leave a trail of chilling seawater (`chill`); dodge roll distance increased; slight constant Sanity drain while in water.

### `uniq_lantern_of_the_low_mass` — Lantern of the Low Mass
*Deacon Hurd lit it once and never needed to light it again. The flame is the wrong colour, and it is very patient.*
*Hint:* Lantern off-hand dropped by the Lantern-Deacon. Converts part of fire damage to Eldritch; enemies in its light take increased damage; your own light radius is coloured with the Hue (cosmetic).

### `uniq_the_undertakers_frock` — The Undertaker's Frock
*Mr. Pruitt measured every drowned man in Marrow Harbor this autumn. He measured himself last.*
*Hint:* Body armour. Large Life and armour; when you would drop below 25% Life, gain a short ward and lose 10 Sanity (cooldown).

---

## 4. Misc. flavor strings (optional use)

- **Safe haven lit:** "The flame catches. For a moment, the humming stops."
- **Waypoint attuned:** "The brass needle shivers, then points out to sea."
- **Breakdown (Sanity 0) caption:** "You are standing at the water's edge. You do not remember walking here."
- **Recovery from Breakdown:** "Salt on your tongue. Lamplight. Your own name, said by your own mouth."
- **Unique dropped (loot label sting):** "Something here is looking at you."
- **Reagents (flavor stubs for the Items agent):** *Salt of Unmaking*: "Clear as glass. It forgets what it touches." / *Witch-Glass*: "Look through it once. Don't look through it twice." / *Star-Metal Filings*: "Warm, and faintly singing, like a kettle three rooms away."
- **Tonic:** "Laudanum, gin and something Mrs. Rook won't name. Drink."

---

## Objections to canon
None.
