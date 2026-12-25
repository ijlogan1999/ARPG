# Review, step 8, round 11

## First impression

Somebody made her. The pale arm, the book covers behind the head and the one long side of the coat are read at once, at the distance of the game and in every portrait. The yard is a real place: wet stones,
one lamp, a fish merchant's wall, masts behind the roofs. The mood is that of the bible: slate and tobacco, no purple night, one loud color, and very little of it.
What still says "3D model" is the hair as soon as the camera is near, and the portrait of the blow, which has no blow in it.

Counts: 0 BLOCKER, 2 MAJOR, 9 MINOR.

Positions are pixels in the picture file (x, y), read by eye.

## Faults, worst first

1. **MAJOR. The hair looks modelled, not grown.** `beauty_6_bust` (840, 400) and (930, 590); `faces`, all three panels, clearest in the middle one (985, 150).
   Wide, stiff strips with even parallel grooves, like clay drawn over with a comb. Along the parting runs a dark, jagged line (830, 410) that reads as a crack or a seam between two pieces, not as scalp. The locks on
   the forehead end in flat, dark points. The skin right beneath has pores and veins, so the difference is seen without looking for it, in the one picture that is only about her face.
   *Fix:* break the grooves up: uneven width, strands that cross, single thin hairs over the strips and along the outline and hairline. Make the parting a narrow, irregular line of skin in the skin's own color, with
   hairs falling over it. Fade the tips out. Less even gray from strip to strip, palest at the temples as the bible says.

2. **MAJOR. The portrait of the blow shows no blow.** `beauty_5_strike`, whole figure.
   The face (775, 240) is blank and looks past the book, the trunk is upright, the shoulders are quiet; the book hangs in the air at the right (1200, 610) as if it was held out to somebody. The changed arm points at the
   camera, so that the forearm shrinks to a stump and the hand (500, 515) becomes a paw with black balls on it: the first read of the character is lost. The picture also cuts her off at the shin (750, 990), which takes away the step that
   would carry the swing.
   *Fix:* another moment or another side: trunk turned into the swing, head and eyes going with the book, chain in one straight line from fist to book, the right forearm seen from the side with its holes, both feet in the picture. Some blur
   on the book alone would help.

3. **MINOR. The hand of the spell is seen edge on.** `beauty_4_cast` (270, 410) and (340, 480).
   Four fingers lie behind each other as one dark-tipped wedge and the thumb hangs down like a hoof. The holes are small and half turned away, the color hardly counts. The gesture is clear, the hand is not.
   *Fix:* turn the wrist or move the camera by 20 to 30 degrees until the fingers separate, and the holes face the viewer.

4. **MINOR. Hard black patch on the cheek near the lamp.** `play_roll`, bottom row, panels 2 to 4 (690, 815), (1215, 830), (1745, 840); weaker in `play_run`, middle row, panels 3 and 4.
   The hollow of the cheek becomes a dark stain with a sharp edge, like soot or a beard. Only at this near side view.
   *Fix:* soften the shadow there, or give the shadow side of the face a little of the light that the wall throws back.

5. **MINOR. The black coat loses its shapes in the near portraits.** `beauty_6_bust` (1330, 1350) and (440, 1500); `beauty_8_masts` (640, 750); `lights`, top left and top right, the skirt.
   Folds, pocket and lapel sink into one black area, although the bible wants shapes in the darkest third. `beauty_1_lamp` and `close` show how good the wool is when it gets light.
   *Fix:* a weak cold light from the side for the coat in these three places, or lift the cloth a little; leave the wall as it is.

6. **MINOR. Bright hairlines on edges.** `beauty_6_bust`, strap on the shoulder (485, 1060) and the lapel edge (1245, 1350); `beauty_2_corner`, a white spot on the shoulder at the strap (608, 287).
   They read as a drawn outline, not as worn leather or a turned edge.
   *Fix:* lower the edge light or the shine on these edges, and break the line up.

7. **MINOR. She stands lightly on the wet ground by the water.** `beauty_8_masts`, both soles (520, 900) and (625, 905).
   There is hardly any dark contact under the soles, and the mirror image below her is so faint that the boots seem laid on the picture. In the other portraits the contact is right.
   *Fix:* a tighter, darker shadow under the soles, and a little more of boots and coat in the water directly below them.

8. **MINOR. Bricks of two sizes in one building.** `beauty_2_corner`, wall (930, 400) against the filled arch (1330, 450); `game_far` (450, 420) against (150, 480).
   The bricks in the arch are clearly larger than those of the wall beside it. A later filling may use other bricks, but here it looks like two scales, and the small ones make the wall look bigger than it is.
   *Fix:* bring the two within about a tenth of each other, and let color and mortar tell that the arch was filled later.

9. **MINOR. Rain rings in the corner puddle look like a pattern.** `game_lamp`, bottom left (185, 1045), (340, 1060) and (50, 960).
   Thin concentric lines, close to a net or a coil of wire on the stones.
   *Fix:* fewer rings, weaker, fading before they meet.

10. **MINOR. The changed arm is cut off badly in the bust.** `beauty_6_bust` (130, 1650).
    A bright yellow lump in the lower left corner, without hand or holes; whoever does not know her cannot tell what it is, and it pulls the eye off the face.
    *Fix:* let the arm hang out of the picture, crop above it, or show it down to the first hole.

11. **MINOR. At the edge of the lamp the figure is quieter than the ground.** `game_far`, stones (560, 790) against the figure (960, 560); `game_lamp` (830, 690) against (965, 550).
    The shining stones are the brightest large area, while coat and legs are close to the dark stones around her. Arm and hair save the reading, so she is found at once, but the hem is not.
    *Fix:* take the shine of the stones down a little, or give the hem a bit more of the edge light.

## Automatic fails of the brief

* Floats, not connected, goes through something: **no**. The chain runs from belt to fist to book in `beauty_5_strike`, straps end in buckles or stitches in `close`; the weak contact in `beauty_8_masts` is fault 7.
* Primitive shapes, plastic surfaces: **no** for clothes, skin, metal and yard; the hair comes near to it (fault 1, `beauty_6_bust`, `faces`).
* Bad anatomy, mitten hands, pipe neck, dead eyes: **no**. Collarbones, sinews of the neck and eyes are good. The hands in `beauty_4_cast` and `beauty_5_strike` suffer from the angle, not from their build.
* Perfect symmetry: **no**. Face, collar, hem and wear all differ from side to side.
* Detail spread evenly: **no**. Arm first, face and collar second, the coat is calm.
* Belts, pouches and so on without a reason: **no**. Every strap carries something.
* Stretched textures, visible seams, blurry next to sharp: **no** on clothes and yard; the dark line in the parting (`beauty_6_bust` (830, 410)) reads as a seam and is part of fault 1.
* Elbows, shoulders, knees that collapse: **no**. The bent arm in `beauty_7_hold` and the hand on the hip in `lights` hold their volume.
* Reminds of a character from an existing game: **no**. Long coat and wet stones belong to the genre; the book covers, the arm and her age are her own.

Who or what made this? **Who**, at the distance of the game and in most portraits. In the bust the hair makes me ask **what**.

## Keep at all costs

The pale, stitched arm held away from the black coat, against the broken book covers behind her head: this is the character, and it works from 150 pixels up to the full portrait. Also `beauty_7_hold`, the best
picture of the round because it tells her story without a word; the tired, uneven face; the back with the five bands (`beauty_3_back`); the wet stones, and the restraint with the one loud color. All five sets work, and she stays the same woman in each.

ABOVE MINOR: yes
