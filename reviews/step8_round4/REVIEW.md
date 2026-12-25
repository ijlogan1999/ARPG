# Review of step 8, round 4

Looked at: all 18 pictures in the folder, every panel. Coordinates are pixels (x, y) in the whole file, read by eye, so give or take 15.

## First impression

From the game's camera I see a narrow figure in a long black coat who carries one bare, corpse-pale arm away from her body, with a green
spark in it; then grey hair that looks like a flat cap, and two small boards on the shoulders that I could not name until the camera came
closer. The mood is right: the wet brick yard of a fish merchant at night, one gas lamp, cold stones, nobody there, no purple and no magic
fog. Close up she turns into a person, with a tired, crooked, stubborn face and the covers of a book round her neck, and I want to know what
she has read. So yes, I would want to play her, but under the lamp, where she should look best, I lose the lower half of her, and some of the
portraits are weaker than she is.

## Faults, worst first

### 1. MAJOR: the wet ground mirrors like a clean glass pane, and it looks like a rendering error

**Where:** seven of the 18 pictures.
- `beauty_8_masts`: a pale panel with ruler-straight sides right under her boots, x 430 to 655, y 885 to 930, and a second one at x 430 to 525,
  y 965 to the lower edge.
- `beauty_2_quay`: a white bar between her boots, x 523 to 567, y 885 to the lower edge; a boarded window (848, 935) and a barn door
  (1190, 930) lying in the stones.
- `beauty_5_strike`: a window beside her boot (740, 870), the notice from the door (690, 620), white scraps (65, 580) and (85, 780).
- `beauty_4_cast`: planks and a door, lower left (290, 940).
- `turn`: a pale upright rectangle behind her legs in all sixteen frames, in the first one at about (162, 240).
- `lights`, lower left panel: two pale cut-outs with a straight left side (185, 1200) and (185, 1320).
- `close`, upper left (580, 460) and lower right (1390, 1050).

**What is wrong:** window bars, planks and the strip of sky between two houses come back sharp and undistorted, although rain falls into the
water. Where the mirrored thing is dark, no edge of water can be seen, so a window seems to lie in ordinary stones like a double exposure.
Where it is sky, the panel is almost as bright as the sky itself and cut off by the corner of a house. It is the brightest thing in the lower
half of the picture and it sits under her feet, exactly where she should be tied to the ground.

**Fix:** break the mirror image up: ripples strong enough to bend a window bar, smeared downwards, softer with distance. Hold the mirrored sky
down to about the brightness of the wet stones (the bible says a tenth). Show the water before the mirror: a dark wet rim around each puddle,
and no mirror image on stones that stand out of it. For `beauty_2`, `beauty_8` and the turntable, move her or the camera half a metre, so that
the gap between the houses is not mirrored between her boots.

### 2. MAJOR: under the lamp, at the distance of the game, she sinks into a black patch

**Where:** `game_lamp`, she stands at (960, 550), the patch is about 300 pixels wide around (930, 620). The same patch without her:
`game_far` around (720, 720).

**What is wrong:** the ground right under the only lamp is the darkest spot of the yard. From the belt down, coat, hem and boots are black on
black; only the arm and the shirt are left. The hem is one of the four things the bible wants to be read from above, and it names the edge
light that should keep the coat from sinking into wet stones. The patch also has a soft wedge on its right side, (1060, 635) and in `game_far`
(830, 735), which looks like the shadow of somebody who is not there. And she is only about 120 pixels tall in both pictures; the bible
says about 150.

**Fix:** let the lamp's glow spread over that water (ripples or a rougher surface, so a broad warm sheen instead of one hot dot), so that she
stands against light and not against tar. Take the wedge away or give it an owner. Raise the edge light on hem and boots near the lamp. Bring
the camera closer until she is 150 pixels tall.

### 3. MAJOR: `beauty_4_cast`: the left shoulder of the coat breaks into two shells, and something seems to come through the cloth below it

**Where:** `beauty_4_cast`, shoulder x 780 to 935, y 465 to 590; patch at (835, 655).

**What is wrong:** the front of the coat stands up as a smooth dome, the top of the sleeve is a second shell behind it (920, 550), and there is
a dark gap between the two. A heavy wet coat that is too wide in the shoulder falls down over the arm; this one stands like a piece of armour.
A milder version of the same dome shows wherever the left arm hangs: `beauty_1_lamp` (570, 490), `lights` upper middle (1030, 195), `play_run` first panel
(290, 110). Under the shoulder there is a jagged red-brown patch in the black cloth. It has the colour of the waistcoat, so it looks as if the
waistcoat comes through the coat.

**Fix:** correct the shoulder for the hanging arm (weights or a corrective shape): the extra width slides down the upper arm, there is a crease at the
armhole, no gap. Find out what the red-brown patch is; if it is the waistcoat, pull it in or hide it under the coat. Then take the portrait
again.

### 4. MAJOR: two of the eight portraits miss their own subject

**Where:** `beauty_1_lamp` and `beauty_7_hold`, the whole picture.

**What is wrong:**
- `beauty_1_lamp`: the lamp lights the wall and not her. The brightest large area is bare brick at (1250, 150), the lamp itself is cut off by
  the upper edge, and more than half of the picture is empty wall. The bible's own test fails: cover up the wall, and nothing on her tells you where the
  lamp hangs. The side of the coat that faces it is as dark as the other one, and the brightest thing on her is the arm on the far side.
- `beauty_7_hold`: the whole story is the glove on the arm, and that is about 60 pixels wide in a picture of 1600, (405, 455). The Hue between the
  fingers is a few dots. She stands in the left third and looks and reaches out of the left edge, while the right half shows a closed gate in
  haze. The sharpest bright detail is the row of white streaks on the tin roof, upper left (150, 80). Without the file name I would have said
  that she pulls up her sleeve.

**Fix:** `beauty_1`: come closer or crop to the left two thirds, the lamp either whole or out of the picture, and put her where the lamp is before
or beside her, so that one side of face, coat and arm is clearly lighter; the wall about one stop darker. `beauty_7`: from the hip up, glove and arm near the
middle, the Hue visible between the fingers, free space in front of her and not behind her, less haze, no white streaks on the roof.

### 5. MAJOR: her hair changes colour from picture to picture, and up close it is not the pepper and salt of the bible

**Where:** light grey from above (`sets` upper row (205, 140), `game_far` (965, 497)); nearly black from the front in the same outfits (`sets` lower
row (190, 570)); blue-black in the bust (`beauty_6_bust` (680, 360)); brown from behind (`beauty_3_back` (600, 240)); straw blond under the lamp
(`play_roll` lower row (1230, 800)).

**What is wrong:** the bible says pepper and salt, palest at the temples. The temples are pale in none of the near pictures. That is more than
light can do to grey hair. With black hair she loses ten years, and in `beauty_7_hold` she looks like another, younger person. The player meets a grey woman in
the game and a dark one in her portrait. In the bust the strands are also as thick as cord, and from above the smooth grey reads as a cap.

**Fix:** put the grey into the colour of the strands and not into the light on them: middle grey with single white strands, white at the temples and
above the ears, no blue shine. Finer strands at the hairline, a few loose ones on the crown. Then put game, shade, lamp and bust side by side until
it is the same woman.

### 6. MINOR: the coat is dry, and its skirt is lighter than its bodice

**Where:** `beauty_5_strike`, skirt (900, 720) against bodice (800, 540); `lights` lower left panel, skirt (290, 1350) against back (320, 1060); `turn`
upper row, frames 4 to 6.

**What is wrong:** above the belt the coat is black, below it is brown-grey felt, so it reads as a waistcoat and a skirt. The bible wants the
opposite: water climbs up from the hem, so the hem is the darkest and shiniest part. It rains, she stands in water, and the cloth does not know it.

**Fix:** a wet gradient from the hem to the knee, about a third darker and at the bible's wet roughness of 0.45; the same base tone above and below the
belt under the lamp; a little wet shine on the shoulders.

### 7. MINOR: the linen sleeve and the changed arm have the same tone

**Where:** `beauty_4_cast`, sleeve (525, 575); `actions` upper left (455, 385); `game_far` (927, 540).

**What is wrong:** from the game's camera the arm can be taken for a white shirt sleeve. Close up, the rolled sleeve with its ring looks like the joint of a
doll. In `actions` the arm burns out to plain cream, and nothing is left of the vellum.

**Fix:** linen one or two steps darker and greyer than the vellum; a stronger border where skin turns to vellum; a little less lamp on the arm,
so that its yellow edges and lines survive.

### 8. MINOR: the edge of the book's pages looks like wood and competes with the arm

**Where:** `close` lower middle (1240, 1220); `beauty_8_masts` (655, 620); `lights` upper left (385, 435) and upper right (1680, 440); `actions` upper
right (1480, 470).

**What is wrong:** close up it is a board with grain, from further away it is birch bark or a white brick. It is as bright as the arm, so there are two
first reads.

**Fix:** finer, denser lines that wave with the damp, brown damp edges, one step darker than the arm. `beauty_5_strike` (1110, 565) already looks like
paper: use that everywhere.

### 9. MINOR: two pieces of leather look like something else

**Where:** the torn spine behind her neck in `faces` middle (1200, 405) and right (1460, 410), also as a bright splinter in `play_run` (172, 455); the five
bands on the back in `beauty_3_back` (565, 403) and `close` lower left (290, 1030).

**What is wrong:** the torn spine is crumpled tinfoil, right beside her face. The bands shine like toffee.

**Fix:** the roughness the bible gives for book calf (0.40 to 0.65), broken up by scuffs; the torn side matt, red and fibrous.

### 10. MINOR: the grey glove looks like a bare hand

**Where:** `close` upper right (1640, 330); `play_run` second and third row.

**What is wrong:** tendons and knuckles show as on skin, and only the cuff says glove. It also has the same grey as the cloth round the book.

**Fix:** seams along the fingers, a visible thickness at the cuff, flat empty fingertips as the bible describes them, fewer tendons, a slightly
colder grey.

### 11. MINOR: `beauty_5_strike` hides the arm and shows no effort

**Where:** hand (670, 490), face (825, 310).

**What is wrong:** the forearm points at the camera, so the first read is gone and a paw with black dots is left. The face is as calm as in every other
portrait; nobody swings a heavy book on a chain with that face.

**Fix:** turn the camera until the forearm and its holes are seen from the side, or take another frame of the blow; brow down, jaw set, eyes on
the target.

### 12. MINOR: the sky is too bright for the night below it

**Where:** `beauty_2_quay`, `beauty_4_cast`, `beauty_7_hold`, `beauty_8_masts`, the upper third.

**What is wrong:** the game pictures say night, these four say grey afternoon. The sky is the brightest large area; the bible wants the brightness to come from
the wet ground, not from the sky.

**Fix:** sky about one stop darker, and a little less haze between her and the camera, so that stones and lamp carry the picture.

### 13. MINOR: the shirt in the bust is sacking

**Where:** `beauty_6_bust`, chest (640, 1200), collar (790, 1000), a small black slit at the collar (632, 1050).

**What is wrong:** the threads are far too thick for thin linen, the collar stands like cardboard, and there is not one crease.

**Fix:** weave about five times finer, soft creases at the buttons and in the collar, grey at the collar's edge, close the slit.

### 14. MINOR: the rain looks like scratches on the print

**Where:** `beauty_6_bust` (550, 210), `beauty_1_lamp` (1205, 570) and (1290, 700).

**What is wrong:** a few single, long, hair-thin lines instead of rain.

**Fix:** many short, faint strokes at different distances; in the bust rather none.

## Automatic fails, one by one

- Floats, is not connected, or goes through something else: **yes**, one place, as far as the picture shows it: `beauty_4_cast` (835, 655), see fault 3.
  Straps, buckle, chain and bands are all fastened to something.
- Visible primitive shapes, plastic-looking surfaces: **no**. The torn spine and the bands (fault 9) come closest, but they are small.
- Bad anatomy (hands, fingers, collarbones, neck, eyes): **no**. The paw in `beauty_5_strike` comes from the angle and not from the hand.
- Perfect symmetry in face, outfit or wear: **no**.
- Detail spread evenly, nothing to look at first: **no**. The arm comes first, the face second; only the book's pages disturb that (fault 8).
- Belts, pouches, runes, skulls, spikes, tentacles without a reason: **no**.
- Stretched textures, visible seams, blurry next to sharp: **no**.
- Elbows, shoulders, knees that collapse: **yes**, the left shoulder in `beauty_4_cast`, x 780 to 935, y 465 to 590, see fault 3. Elbows and knees hold.
- Reminds of a character from an existing game: **no**. Green light in one arm is a distant echo of the marked hand in *Dragon Age: Inquisition*; the
  holes, the stitches and the vellum make it her own.

Would a stranger ask who or what made this? **Who**, for the woman: somebody chose that arm, that collar and that face. **What**, for the floor in the
portraits, as long as windows lie in the stones.

## What I would keep at all costs

The right arm, held away from the coat as if it were wet, with light only inside the holes: it is the first thing I see from the game's camera and the
best idea in the picture. Then the face in `beauty_6_bust`, with the hanging lid, the bent nose, the uneven mouth and eyes that are alive, and the book
covers as a collar, best from behind in `close` and `beauty_3_back`. Leave the yard alone as well: the sign, the bricked-up arch, the hoist and the masts in
`beauty_8_masts` are a port I believe. And the clothes work: at the sizes shown, all five mixes in `sets` hold without a hole or a clash.

ABOVE MINOR: yes
