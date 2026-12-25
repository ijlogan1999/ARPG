# Review, step 8, round 21

## First impression

A gaunt woman with a book torn open behind her head and one arm that is no longer hers. I understand her in a second, and I have not seen her in another game. The pale arm finds my eye in every
picture, also at game distance. The yard is a real place with a trade and an owner. What pulls me out is her hair: seen from the front it is nearly black, seen from above and behind it is a smooth
ash-gray shell, and from the game's camera that shell looks like a knitted cap. The rest is polish.

Pixel positions are read by eye from the pictures as shown, so take them as approximate.

## Faults, worst first

### 1. MAJOR: from above and behind, the hair is a gray cap, and not the hair of the portraits
- **Where:** `game_far` (962, 485); `game_lamp` (970, 480); `actions`, panels 1 to 3, clearest at (487, 318) and (485, 1027); `sets`, whole upper row, for example (207, 140); `close`, panel 4 (315, 780);
  `beauty_3_back` (695, 285). Compare `faces`, panel 2, and `beauty_6_bust` (800, 430).
- **What is wrong:** In the portraits she has almost black, ragged hair. From the game's angle the top of the head is one even mid-gray, with a clean round edge and no parting, tufts or dark roots. It reads as a
  skullcap or beanie. In `beauty_3_back` and `close` panel 4 the back of the head is pale ash and changes to near black along a fairly hard line in front of the ear, as if the head had two wigs. The bible wants pepper
  and salt, palest at the temples; here the crown and back are palest. The head is the first thing a player reads, and this is the view the player has all the time.
- **How to fix:** Bring the crown and back to within about half a stop of the front under the same light, and keep the pale tone at the temples only. Weaken the light from above and behind on the hair alone. Give the crown two or
  three large, visible shapes: a parting, a cowlick, a few tufts that break the outline. Check at 150 pixels: it must read as hair without being told.

### 2. MINOR: hair strands near the camera look carved
- **Where:** `beauty_6_bust` (720, 450) and (880, 470); `faces`, panel 1 (300, 160) and panel 2 (960, 160).
- **What is wrong:** The locks are thick parallel grooves of the same width, like combed wax. The skin beside them is much finer, so the hair looks a generation older than the face.
- **How to fix:** Halve the depth of the grooves, vary their width, let some strands cross, and add loose short hairs along the hairline and crown.

### 3. MINOR: hard light and shadow patches on the face when she moves
- **Where:** `play_roll`, bottom row, panels 2 to 4: black bar over the cheek (690, 815), (1215, 825), (1745, 830). `play_roll` (1700, 45) and (170, 435), `play_run` (1665, 50): flat white patch on forehead and temple.
  Also the forehead in `beauty_5_strike` (880, 180).
- **What is wrong:** The bar looks like war paint and the white patch like a hole in the hair. Both cost the face its age and modelling. It is seen only when the camera is this near.
- **How to fix:** Soften the lamp's shadow at the cheekbone, fill it a little, and limit the edge light on skin so the forehead keeps its texture.

### 4. MINOR: strap and shoulder piece push into the chin in the spell portrait
- **Where:** `beauty_4_cast` (660, 412).
- **What is wrong:** With the arm raised, the cross strap and a dark flap of the coat stand up off the shoulder and meet the jaw. The line of the chin, the most important line of a profile, ends in a black tangle.
- **How to fix:** Lower the shoulder piece and strap in this pose until there is a finger's width of air under the jaw, or turn the camera a few degrees.

### 5. MINOR: the full-length portraits share one stance
- **Where:** `beauty_1_lamp`, `beauty_2_corner`, `beauty_8_masts`; arm at (460, 440), (490, 440) and (460, 510).
- **What is wrong:** Same straight body, same stiff arm held out, same empty look past the camera. In `beauty_1_lamp` the hanging hand comes close to a stage zombie. As single pictures they hold; on one wall they repeat.
  `beauty_7_hold` shows how much better it gets when she does something.
- **How to fix:** Keep one as the standard pose. Give the other two a small act: the glove closing the book, the changed hand turned away from the lamp, weight clearly on one leg.

### 6. MINOR: the bust portrait is lit too evenly, and the wall competes
- **Where:** `beauty_6_bust`, face (780, 750), shirt (840, 1400), wall (600, 500) and arch (1200, 200).
- **What is wrong:** The face has little difference between lamp side and dark side, the linen is slate gray instead of bone, and the brick around her has more contrast than she does.
- **How to fix:** Take the wall down by about half a stop, let one side of the face fall into shadow, and warm the shirt toward bone.

### 7. MINOR: the spell colors the linen sleeve a flat violet
- **Where:** `beauty_4_cast` (590, 530).
- **What is wrong:** The rolled sleeve looks like lilac cloth and not like linen with a weak light on it, because the color covers it evenly and stops at the coat.
- **How to fix:** Let the light fall off within a hand's breadth of the holes and leave the upper half of the roll in its own color.

### 8. MINOR: the tweed is too orange from the game's angle
- **Where:** `sets`, upper row, panel 2 (605, 220) and panel 4 (1405, 230); `turn`, lower row.
- **What is wrong:** The jacket is the most saturated large surface in the picture and leaves tobacco for ginger. In the lower row of `sets` it is right.
- **How to fix:** Less saturation in the jacket, about a fifth, judged from above.

### 9. MINOR: fine net flickers into a pattern
- **Where:** `game_lamp`, lower left corner (60, 960) and (270, 1045).
- **What is wrong:** The net on the stones breaks up into a regular dot pattern that belongs to the screen and not to the yard.
- **How to fix:** Coarser mesh at this distance, or fade it to a solid dark tone.

## Automatic fails of the brief

- **Floats, not connected, goes through something:** no clear case. Closest: strap and flap against the chin, `beauty_4_cast` (660, 412), see fault 4. Belt, chain, book and collar are all fastened.
- **Visible primitive shapes, plastic surfaces:** no. The hair comes nearest (faults 1 and 2).
- **Bad anatomy:** no. Hands, collarbones, neck and eyes hold; the long right arm is intended.
- **Perfect symmetry:** no. Face, collar, coat and wear all differ from side to side.
- **Detail spread evenly:** no. Arm first, head and covers second, calm coat.
- **Belts, pouches, runes, skulls, spikes, tentacles without a reason:** no.
- **Stretched textures, seams, blurry next to sharp:** no real case. The net pattern in `game_lamp` (60, 960) is a flicker, see fault 9.
- **Elbows, shoulders, knees that collapse:** no. The bent left elbow in `beauty_4_cast` (1150, 640) and the crossed arm in `beauty_7_hold` keep their volume.
- **Reminds of a character from an existing game:** no. The coat and the port are familiar ground for the genre, the covers and the arm are her own.

Who or what made this? "Who", because of the collar, the arm and the sewn back. Only the gray cap of hair at game distance makes me ask "what".

## Keep at all costs

The torn book covers behind her head together with the one pale, stitched arm. After that: the bound back seam in `beauty_3_back`, the gesture of `beauty_7_hold`, the lived-in face, the wet stones under one lamp, and
the "Coffin & Sons" yard.

ABOVE MINOR: yes
