# Review, step 8, round 15

Positions are pixels in the picture as delivered, x from the left, y from the top.

## First impression

An elderly, gaunt woman with the covers of a book standing behind her neck and one pale, wrong arm held away from her. I get that in a
second, in the portraits and from the game's camera. The yard is a real place: wet setts, a fish merchant's sign, a bricked-up arch,
masts behind the roofs. Skin, book boards, leather and cobbles are convincing. The hair is not. It is the one thing on her that
looks modelled rather than grown, and it sits on top of the face, where everybody looks first.

## Faults, worst first

### 1. MAJOR: the hair is a painted cap, not hair
- **Where:** `beauty_6_bust`, the whole crown and fringe (540-1050, 335-660), worst at the top (700-900, 350-450). The same in all three
  panels of `faces` (left 160-485, 105-305; middle 810-1140, 105-300) and in `beauty_4_cast` (650-840, 185-330).
- **What is wrong:** the crown is one matt, mid-grey mass with broad grooves like brush strokes in thick paint or clay. The locks have the
  same width and value, and the fringe ends in cut-out wedges lying on the forehead. Directly below it the skin has pores, veins and fine
  creases, so the two do not belong to the same picture. There is little pepper and salt and hardly a bright strand against a dark one.
- **How to fix:** break the crown into finer strands of clearly different value (near-white, mid, almost black) and thin the ends until
  the forehead shows through. Give it one soft band of shine that follows the skull, darken the roots, and let a few loose hairs break
  the outline. Judge it at the full size of the bust, not from afar.

### 2. MINOR: from a distance she looks bald
- **Where:** `turn`, upper row, panels 5 to 8 (heads at about 1125,55; 1368,55; 1612,55; 1862,55); `actions`, upper left (487, 318);
  `game_far` (963, 485).
- **What is wrong:** the pale crown closes to a smooth shell with the value of the skin. She reads as shaven or wearing a skullcap, and
  as an old man.
- **How to fix:** keep darker hair at the nape and crown, pale only at the temples, and rougher edges on the outline that survive at small size.

### 3. MINOR: the light of the spell looks like dye on the sleeve
- **Where:** `beauty_4_cast`, rolled sleeve (525-630, 490-580); also `close`, upper middle (1060-1230, 230-360).
- **What is wrong:** the linen is an even lilac from edge to edge, while the elbow between it and the holes (500-530, 555) stays cream.
  The light seems to skip a piece of arm. The violet area is far larger than the green in the holes, which should be the source.
- **How to fix:** let it fall off steadily from the holes: strongest on their rims, weak at the elbow, almost gone at the garter, and only
  on the faces turned to the holes. Make the inside of the holes the strongest point.

### 4. MINOR: she is not quite standing in the water
- **Where:** `beauty_8_masts`, both boots (475-560, 895 and 605-650, 900).
- **What is wrong:** the soles end in a clean line on the wet film. There is hardly a dark contact under them, no water edge on the leather
  and only a very faint reflection of a black coat. She is also warmer and lighter than everything round her without a visible lamp, so
  she looks slightly placed in front of the scene.
- **How to fix:** a tight contact shadow, wet dark leather on the lowest two centimetres, a broken dark reflection below the coat, and the
  warm front light down by about a third or explained by a lamp in the picture.

### 5. MINOR: the black coat turns brown
- **Where:** `beauty_3_back`, whole back and skirt (400-860, 440-1600); `close`, lower left and lower middle; `lights`, lower left. Compare
  with `beauty_7_hold` and `lights`, lower right, where it is blue-black.
- **What is wrong:** the coat is tobacco brown in one picture and navy black in the next. Dyed wool, belt and boots move together in
  colour, and the bible wants the coat black on both sides of the lamp.
- **How to fix:** take warmth out of the light on the wool or cool its base colour slightly, and leave the olive to seams, cuff and lining.

### 6. MINOR: the holding hand does not hold
- **Where:** `beauty_7_hold`, glove on the wrist (525-700, 675-780).
- **What is wrong:** the picture is about force, but the fingers lie round the wrist without pressing. The vellum does not crease or give,
  and the changed hand below hangs relaxed. The glove is navy here and grey in `close`.
- **How to fix:** close the fingers further, dent and fold the skin beside them, spread the changed fingers against the grip, and bring the
  glove back to grey.

### 7. MINOR: a striped patch on the cobbles looks like a texture error
- **Where:** `game_lamp`, lower left edge (0-100, 930-1010) and (170-400, 1030-1080).
- **What is wrong:** a fine, regular dotted pattern lies flat over the stones. If it is a net, it does not read as one; it shimmers like a
  faulty texture.
- **How to fix:** give it thicker cord, larger meshes, folds and a heaped edge with a shadow, or take it away.

### 8. MINOR: the darkest cloth in the bust has no shapes
- **Where:** `beauty_6_bust`, right of the lapel (1250-1400, 1100-1700).
- **What is wrong:** sleeve, shoulder and coat front fall together into one black area; the shoulder's form is lost.
- **How to fix:** a weak cold edge light on the sleeve, enough to separate lapel, armhole and arm.

### 9. MINOR: a burnt-out spot on the shoulder
- **Where:** `beauty_2_corner`, end of the shoulder strap (603-618, 283-290).
- **What is wrong:** a small, pure white glint on old wool and leather, brighter than the face beside it.
- **How to fix:** raise the roughness there or limit the highlight.

## Automatic fails of the brief

- Floating, unconnected or going through something: **no**. Straps, chain, book and collar are fastened. The boots in `beauty_8_masts` are weak contact, not floating (fault 4).
- Visible primitive shapes, plastic surfaces: **yes, in one place**: the clay-like hair in `beauty_6_bust` and `faces` (fault 1). Nowhere else.
- Bad anatomy (mitten hands, finger lengths, collarbones, neck, dead eyes): **no**. The long right arm is intended; neck and eyes are good.
- Perfect symmetry: **no**. Eyelids, mouth, collar, coat and wear all differ from side to side.
- Detail spread evenly: **no**. Arm first, then face and collar; the coat stays calm.
- Belts, pouches, runes, skulls, spikes, tentacles without a reason: **no**.
- Stretched textures, visible seams, blurry next to sharp: **no** on the figure. The patch in `game_lamp` (fault 7) comes near it.
- Collapsing elbows, shoulders, knees: **no**. The left shoulder bunches a little in `beauty_7_hold` (985, 390) but keeps its volume.
- Reminds of a character from an existing game: **no**.

Would a stranger ask "who made this?" Yes: collar, arm and coat were chosen by somebody. Only the hair in the bust asks "what made this?"

## Keep at all costs

The outline of the book covers behind the head together with the pale arm held away from the black coat; it works at 150 pixels and on a
wall. Also the tired, uneven face, the stitched holes with the green inside, the sewn back of the coat, the wet cobbles under the lamp,
and `beauty_3_back` and `beauty_8_masts` as compositions.

ABOVE MINOR: yes
