# Review, step 8, round 29

## First impression

A gaunt, tired woman with a broken book behind her head and one arm that is no longer hers. I remember her after one look, and I ask "who made this?" The yard is a real place, the light has a source, the
palette is disciplined and the green is the only loud thing in it. From the game's camera I find her at once, by the pale arm and the pale boards. The full-length portraits hold. The weak point is the hair in the
near portraits: the face below it is a person, the hair on top of it is a piece of modelling.

Pixel positions are approximate and refer to the pictures as delivered.

## Faults, worst first

### 1. MAJOR: the hair reads as a wig in the near portraits
- **Where:** `beauty_6_bust`, parting and forehead (about x 780-1000, y 370-640); `faces`, all three panels, the same place, clearest in panel 1 (x 340-430, y 120-260) and panel 3 (x 1510-1810, y 110-290).
- **What is wrong:** The hair is two closed, dark caps that meet in a ridge at the parting. No scalp shows there. At the forehead the cap to the right of the parting ends in a hard, opaque, stepped edge that lies on the skin
  instead of growing out of it; the lock over the temple comes from under it like a cut-out. The fine strands over the brow on the other side are good, which makes the solid part look more solid. In `faces` panel 3 the left half
  is a smooth, pale, matt grey-brown and the right half is nearly black, so there the two caps even look like two materials. This is the biggest portrait of the set and the hair is right above the eyes.
- **Fix:** Open the parting: a narrow, irregular line of scalp colour with roots darkening towards it, and a few hairs crossing it. Along the whole hairline, above all on the right of the parting, replace the hard edge by short
  thin hairs of different length, with a soft shadow of stubble on the skin beneath. Break the caps into locks with gaps between them. Bring the light answer of both halves together in the light of `faces` panel 3.

### 2. MINOR: the hair changes its colour between front and back
- **Where:** `beauty_3_back` (x 640-780, y 210-370) and `close` panel 4 (x 250-420, y 700-890) against `beauty_6_bust` and `beauty_7_hold`.
- **What is wrong:** From behind it is a light, sandy brown in broad, even, combed stripes; from the front it is nearly black. The bible says dark, with single grey strands. The back also ends at the nape in a smooth, moulded shape.
- **Fix:** Darken the back and reduce its sheen, vary the width of the stripes, let the nape end in uneven, self-cut ends.

### 3. MINOR: the bust portrait is lit on the wall and not on her
- **Where:** `beauty_6_bust`, face (x 590-1000, y 500-980) against the bricks to the left and above (x 200-600, y 200-700).
- **What is wrong:** The face lies in flat, grey half light without a clear lit side; the bricks behind it are as bright and have more contrast. The coat on the right (x 1250-1400, y 1100-1700) sinks to a black area without shape.
  The bible asks for the lamp before or beside whoever matters.
- **Fix:** Turn her or move the camera until the lamp models one cheek, take the wall down by about a third of a stop to half a stop, and let a little edge light reach the left shoulder.

### 4. MINOR: the changed hand and forearm look like wax in warm light
- **Where:** `beauty_4_cast`, hand and wrist (x 215-420, y 360-480); `beauty_7_hold`, back of the hand (x 580-690, y 760-920).
- **What is wrong:** One even, creamy yellow with soft shading. The ruled lines, follicle dots and yellowing edges that make the forearm vellum in `close` panel 1 are lost, so the hand is closer to a candle than to parchment.
- **Fix:** Carry the fine lines and dots over the wrist to the knuckles, vary the gloss, let the light shine through at the finger edges only, and lower the brightness slightly.

### 5. MINOR: light breaks into hard patches on the face in motion
- **Where:** `play_run`, bottom row, panels 1 to 4 (heads at about y 790-860); `play_roll`, bottom row, panels 2 to 4 (heads at about y 780-850).
- **What is wrong:** Beside the lit wall the cheek splits into pale and dark blotches with sharp borders, and a pale streak lies across the front of the hair. For a moment it looks like paint on the face.
- **Fix:** Soften the lamp's shadow at this distance and check which strands throw a shadow on the cheek; dampen the sheen on the front hair.

### 6. MINOR: the shoulder strap on the cut side sticks out into the air
- **Where:** `beauty_6_bust` (x 315-400, y 1020-1060); `beauty_7_hold` (x 600-660, y 340-360).
- **What is wrong:** The end of the strap stands out past the cut shoulder as a thin, stiff point with nothing under it. It is held further in, but in the outline it looks loose.
- **Fix:** Bend the end down over the shoulder edge, or shorten it to the seam.

### 7. MINOR: haze eats the contact of the props, and the net shimmers
- **Where:** `beauty_1_lamp`, foot of the crates and barrel (x 860-1300, y 680-760); `game_lamp`, bottom left corner (x 0-100, y 930-1000 and x 150-400, y 1030-1080).
- **What is wrong:** The crates stand in a pale veil without a dark line beneath them and seem a little lifted. In the game picture the net on the ground turns into a fine regular dot pattern instead of a net.
- **Fix:** Contact shadow under the props and less haze close to the ground; a coarser net, or a simpler version of it for the game's distance.

### 8. MINOR: she hardly touches the wet ground in the picture with the masts
- **Where:** `beauty_8_masts`, boots and the water before them (x 500-700, y 880-1000).
- **What is wrong:** She stands in a film of water, but there is only a vague dark smear under her: no readable broken mirror image of boots and hem, and a weak shadow.
- **Fix:** A little more mirror image directly below the boots, broken by ripples, and a darker contact line at the soles.

## Automatic fails of the brief

| Fail | Answer | Place |
|---|---|---|
| Floats, not connected, goes through something | no | Book, chain, belt and cross strap are all held (`close` 3 and 5, `beauty_5_strike`). The strap end of fault 6 is attached and only stands out |
| Visible primitive shapes, plastic-looking surfaces | no | Nearest to it: the closed hair caps (fault 1) and the waxy hand (fault 4); wool, leather, linen and brass are convincing |
| Bad anatomy | no | Hands, collarbones, neck and eyes hold up in `beauty_6_bust` and `beauty_7_hold` |
| Perfect symmetry | no | Face, collar boards, sleeves and hem all differ from side to side |
| Detail spread evenly | no | Arm first, face and boards second; the coat stays calm |
| Belts, pouches, runes without a reason | no | Every piece has a job |
| Stretched textures, visible seams, blurry next to sharp | no | None that disturbs in `close` or the portraits |
| Elbows, shoulders, knees that collapse | no | Raised arm in `beauty_4_cast` and crossed arm in `beauty_7_hold` keep their volume |
| Reminds of a character from an existing game | no | Long coat and night port are common ground of the genre; boards, arm and chained book are her own |

**Who or what made this?** Who, in every picture; in the bust the hair makes me hesitate.

## Keep at all costs

The pale changed arm held away from the black coat, together with the broken book covers behind the head: it is the whole story in one outline, and it works from the game's camera to the portrait. Also keep the face itself
(uneven lids, tired eyes, crooked nose), the gesture of `beauty_7_hold`, the back view with the sewn spine, and the restraint with the green.

ABOVE MINOR: yes
