# Review, step 5, round 1: textures and materials

Panels are counted from left to right, top row first. Left and right are hers. Colours are judged by eye from the pictures, nothing
was measured.

**First look.** In her own set the eye goes to the pale right arm first, close up and from the game camera. That is right, and it is the
strength of this work. The second read is not the face yet: shirt and page edges are brighter. Boots, shoes, satchel, combed paper, the old
collar and the skin of the face look as if somebody chose them. Shirt, trousers, straps and the grey in the hair do not yet.

**Count: 0 BLOCKER, 7 MAJOR, 9 MINOR**

## Faults, worst first

### 1. MAJOR: one bone colour for four things, and the face is darker than all of them

* **Where:** `plain_angles` 1, 2, 8 (upper body); `plain_close` 6 and `a_close2` 1 (right sleeve and arm); `a_light` 5; `a_game` 1 and 4;
  `set2_game` 1.
* **What:** shirt, rolled sleeve, vellum and page edges have nearly the same yellowish bone and the same brightness. Three things follow.
  The changed arm seems to begin at the shoulder, because only the shadow of the roll parts linen from vellum. In the plain set the shirt is
  the largest pale surface and swallows the arm: the first read there is a shirt. In the warm game light the face is darker than the shirt
  opening right under it and darker than the page edges at the hip, so it comes third or fourth instead of second. The tidemark where the
  living skin ends, named in the order, cannot be found in any picture.
* **Fix:** put them in order and check that order in grey at 150 pixels. Vellum lightest and yellowest; then the face, lifted one step and
  less orange; then the shirt, still bone, but a clear step darker and greyer, darkest in the roll above the elbow; then the page edges,
  another step down and browner. Move the tidemark down until a finger's width of living skin shows between roll and vellum.

### 2. MAJOR: the Hue lies on the tendons instead of behind them, and is gone at game size

* **Where:** holes in the right forearm, `a_close1` 5, `a_close2` 1 (same in `set2_close1` 5, `set2_close2` 1); `a_game` 1 and 4,
  `set2_game` 1 and 4.
* **What:** close up, the brightest things in the holes are the strands themselves, pale green to white stripes on a dark brown-purple
  ground. They look like stalks of leek laid into the arm, and the hole has no depth. The bible wants the opposite: tendons, and the Hue
  behind them. From the game camera nothing green is left. The holes are a few dark specks that could be dirt, although the Hue is the one
  colour that must not fade with distance.
* **Fix:** tendons dark and wet, nearly silhouettes, with a thin lit edge. The light sits on the floor of the hole, strongest in the gaps,
  and dies before it reaches the rim; a trace of weak violet on the inside of the rim. Raise it until two or three green points survive at
  150 pixels, then stop.

### 3. MAJOR: strap leather looks like crumpled foil

* **Where:** `set2_close1` 1 and `set2_close2` 8 (satchel strap on the left shoulder); `set2_close3` 4 and `set2_angles` 5 (the same strap
  across the back); `a_close1` 2 (cross strap on the right shoulder); `a_close2` 6 (leather loop above the folio).
* **What:** wherever light grazes the straps they turn silver grey with hard, crumpled highlights, like kitchen foil or a bin bag. On the
  tweed back the upper half of the strap is grey and the lower half brown. The crumple is equally strong everywhere, also where nothing
  bends. This is the plastic shine the bible forbids, and at the shoulder it sits right beside the face.
* **Fix:** crumple down to a third; roughness on the flat not below 0.45; soft, brownish highlights. Cracks run across the strap and only
  where it bends: shoulder, ring, holes. Pale rubbed edges, dark round the holes. Belt and cross strap in `a_close3` 4 are already right:
  use them as the master for every strap.

### 4. MAJOR: the linen is chamois leather, the twill is felt, and both are evenly dirty

* **Where:** `plain_close` 1, 2, 5, 6 (shirt) and 3, 4, 7 (trousers); the shirt also in `a_close2` 1 and 8.
* **What:** no thread is visible anywhere, not even at the shirt cuff in `plain_close` 5, the nearest view of it. Both cloths carry the same
  soft clouds, spread evenly over the whole garment, so only the colour tells them apart. The dirt is also in the wrong place: chest and
  back are mottled, while the collar, which the bible wants grey, is the cleanest part of the shirt.
* **Fix:** take the clouds out. Linen: uneven threads with thick spots that hold in a bust picture, and creases with a sharp ridge that have
  stayed. Grey only inside the collar, along the cuff edge, under the braces and in the armpits. Trousers: the diagonal of the twill and a dry
  shine on knees and seat. The dust on the turn-ups is right and stays.

### 5. MAJOR: the coat does not read as wool from the waist shot on, and loses its black under the lamp

* **Where:** `a_close2` 4, 7, 8 (shoulders, left sleeve, skirt); `a_close3` 2 and 3 (skirt); `a_angles` 3 to 6; `a_light` 3 and 5.
* **What:** as a whole figure it is a good, heavy, black coat. Nearer, it is smooth, with wide soft highlights on shoulder, sleeve and
  pleats: neoprene above the belt, waxed canvas below it. The wear of wool is missing. I see no nap rubbed flat and shiny at the elbow, the
  cuff, the seat or beside the cross strap; instead small pale specks lie evenly over the whole skirt. The olive line along lapels and edges
  has the same width everywhere and reads as piping. In the warm game light (`a_light` 5) the coat turns khaki brown and falls together with
  strap, belt and boots.
* **Fix:** dead matt body with a soft fuzz of light at the outline, no wide highlight. Then rub the nap flat and slightly shiny at the left
  elbow, cuff edge, seat, under strap and belt and where the folio hangs, and fade the dye on the shoulders. Base colour back to neutral
  `#1E1F21`; the olive belongs only where the dye did not reach, broken and uneven, as it already is on the old collar. Specks only in the
  lowest hand's breadth.

### 6. MAJOR: the grey hair is a band of flat ribbons

* **Where:** right front of the head, `a_close1` 1, 2, 4 (same in `set2_close1`); `a_angles` 1, 2, 8; `a_light` 1, 3, 5.
* **What:** the order says grey at the temples. The pictures show a broad silver band that starts at the parting and covers the right front
  of the head. Close up it consists of ribbons several millimetres wide, each in one flat grey with a hard edge against the black. From a
  distance it is the white streak of a stage villain, and it pulls the eye away from the face below it.
* **Fix:** grey starts at the roots of both temples, more on one side, as single hairs between dark ones, and is gone after three or four
  centimetres. None at the parting. Strands a third as wide, uneven from root to tip, a middle grey at most.

### 7. MAJOR: tweed is sharp on the sleeve, smeared on the shoulder, and corduroy from further away

* **Where:** `set2_close1` 2 and 4 (right shoulder) against 8 (left sleeve); `set2_close2` 2, 4, 5.
* **What:** above the left cuff the herringbone is sharp and convincing. On the right shoulder only blurred streaks are left, bending in arcs
  like wood grain, directly below a sharp collar. On the upper left sleeve the pattern fades out. On the front the stripes are all equally
  strong and regular, without a single fleck, so in a bust picture the jacket reads as corduroy or a striped suit.
* **Fix:** the same sharpness on shoulder and sleeve head as above the cuff, with the pattern running straight down the cloth. Halve the
  contrast of the columns, break them up, add flecks of bone, rust and moss. Wear at pocket edges, lapel fold and cuff.

### 8. MINOR: saw teeth on the turned-back tweed cuff

* **Where:** left cuff, `set2_close1` 7 and 8, `set2_close2` 6 and 7.
* **What:** the border between lining and tweed is a row of regular small teeth without thickness or shadow. It looks like a badly cut mask.
* **Fix:** a turned edge: one slightly uneven line, a thin shadow under it, a few stitches.

### 9. MINOR: the vellum is still half wax

* **Where:** right hand and wrist, `a_close1` 5 and 6.
* **What:** the back of the hand is smooth and creamy like a candle: no follicle dots, nothing translucent, hardly any yellowing towards the
  edges. The ruled lines can only be guessed in panel 6. The prick holes run round the wrist like a tear-off line.
* **Fix:** faint follicle dots, thinner and warmer at finger webs, knuckles and the edge of the hand. Prick holes along the two long edges
  of the forearm, with the ruled lines starting from them.

### 10. MINOR: the covers are brick, not oxblood

* **Where:** back of the book covers, `a_close2` 3, `a_angles` 4 to 6, `a_light` 1 and 2.
* **What:** red is wanted here, but it is a clear step lighter and stronger than `#4A261C`. From behind, the two red wings lead before the arm.
* **Fix:** darker and browner; keep the scuffs, the dark blotches and the light corners exactly as they are.

### 11. MINOR: page edges look like wood, page stubs like cardboard

* **Where:** front of the folio, `a_close2` 5, `a_angles` 1 and 8, `a_light` 1; stubs behind the neck, `a_close1` 2 and 3.
* **What:** the page block has a few wide, wavy lines and dark marks: a bleached plank up close, birch bark from a distance. The stubs are
  khaki brown, although the bible asks for a pale bar between the covers.
* **Fix:** many fine, tight page lines, swollen and brown at the damp corner. Stubs in bone with lighter torn fibres.

### 12. MINOR: bare skin between ear and hair

* **Where:** both sides of the head, `a_close1` 2, 3, 4, `a_close2` 4.
* **What:** above and behind the ears lies a wide band of clean skin, then the hair starts at once. It looks like a wig or a modern
  undercut, not like a crop that has grown out.
* **Fix:** short stubble on the skin, dense at the hair and thinning towards the ear, and a few short hairs across the border.

### 13. MINOR: stitches on the olive flap are dots

* **Where:** folded front corner of the hem, `a_close3` 1, `a_angles` 1 and 8, `a_light` 1 and 3.
* **What:** round pale dots, all the same size and distance, in rows along both edges. They read as studs or perforation, not as thread, and
  they can be seen across the whole figure.
* **Fix:** short slanted strokes of uneven length, duller, each pulling the cloth in a little, one or two missing. The cuff in `a_close2` 6
  shows how.

### 14. MINOR: two kinds of buttons

* **Where:** coat front, `a_close2` 5 and 6; wrist of the glove, `a_close1` 8.
* **What:** the brass buttons all carry the same dark patches and look like small footballs; there is no green in the creases. The button of
  the glove looks see-through, the slit shows behind it.
* **Fix:** one clear worn relief, turned and worn differently on each button, green in the depths. An opaque glove button with a shadow.

### 15. MINOR: the tie is indigo and not knitted

* **Where:** `set2_close2` 2 and 8.
* **What:** the only violet-blue on the figure, a colour the palette does not have, and it looks like plain smooth cloth.
* **Fix:** wet slate or tar black, with the ribs of the knitting visible in a bust picture.

### 16. MINOR: the tall boots are lighter than the coat in lamp light

* **Where:** right boot, `a_light` 1 and 3.
* **What:** the shaft lights up in a warm middle brown and draws the eye down to the foot. They are meant to be nearly as dark as the coat.
* **Fix:** shaft one step darker and duller; polish only on the toe and in the folds of the ankle.

## Does every material read as what it is?

| Material | Verdict |
|---|---|
| Coat wool | from afar yes, from the waist shot on no (5) |
| Linen, twill | no (4) |
| Tweed | above the left cuff yes, front and shoulders no (7) |
| Calf of covers and satchel | yes; covers too bright (10) |
| Belt leather | belt and back of the cross strap yes, satchel strap and shoulders no (3) |
| Boots, oxfords, plain shoes | yes, the best leather of the round |
| Glove, elbow patch | yes |
| Brass, horn, iron | buckle, book corners, horn buttons and chain yes; coat buttons half (14) |
| Paper | combed paper yes, page edges and stubs no (11) |
| Vellum | half (9) |
| Living skin, eyes | yes, moist eyes with a clear highlight |
| Hair | black parts yes, grey no (6) |

**Three lights:** in neutral and harsh light the pieces stay apart. In the warm game light coat, straps, belt and boots become one brown (5).
**Game size:** the arm leads in three of the four pictures of her own set; in the second it is mostly hidden behind her.

## Keep at all costs

Above all: one pale, wrong arm alone in front of a black coat. It leads the eye at every distance.

* The hard yellow rims of the holes with their crooked black stitches, and the ink that has run into the creases of the fingertips.
* The olive story: the blotched old collar, the turned-back cuff with her uneven stitches, the lining.
* The skin of the face: broken veins on nose and cheeks, reddened lids, pale lips, cold clear eyes. Do not smooth it.
* The combed paper inside the covers: rich when near, quiet from afar.
* Boots and oxfords with their ankle folds and scuffed toes, the dust on the turn-ups, the ink drops on the left shirt cuff.
* The satchel, leather and olive canvas.

**Who or what?** Arm, collar, covers, boots and face: who made this. Shirt, trousers, straps and grey streak: still what made this. Nothing
here reminds me of a character from another game.

ABOVE MINOR: yes
