# Review of step 5, round 5: textures and materials

Seen for the first time, from the pictures only. Colours are judged by eye, nothing was measured. Panels are counted left to right,
top row first.

## First impression

The eye goes to the right forearm first, in all three outfits and also at game size. It is the only large pale shape, and the small
green light holds the eye there. Second comes the face with the open shirt under it; in her own set the rust-red rims of the covers
pull almost as hard. Third is the book at the hip with its pale page edge, or the red satchel in the starting gear.

A stranger would ask "**who** made this?". Somebody decided that a coat is closed like the spine of a book, that lead type sits in the
hem and that one lace is binder's cord, and the surfaces carry those decisions. Wool, linen, tweed, boot leather and above all the
vellum read as what they are in all three lights. The weak places are those where one mask was laid over everything, or none at
all: the light in the holes, the worn edges of brass and covers, the trousers.

## Faults, worst first

### 1. MINOR: the hair turns ash-grey left of the parting, white dots along the crown

* **Where:** `a_angles` 1 and 3, the same in `plain_angles` 1 and 3 and `set2_angles` 1 and 3: her left of the parting, from the
  hairline to the crown. White dots: `a_angles` 4 and `a_light` 2, along the top of the head. Near: `a_close1` 1, `a_close3` 8.
* **Wrong:** in neutral light one closed patch goes light grey while the rest stays black. From the front it melts into the
  background and looks like a bald or missing piece. It is not at the temple and it is not single grey hairs. From behind, the ends
  of the hair cards on the crown light up as a row of white pixels.
* **Fix:** halve the highlight of the hair and break it up strand by strand; darker roots along the parting; let the shine fade out
  towards the transparent card edges and fill the transparent pixels with dark hair colour. Keep the grey as single hairs at the temples.

### 2. MINOR: near by, the light in the holes looks cut out with scissors

* **Where:** `a_close1` 5, `a_close3` 5 and 6, `a_macro` 7: floor and walls of the holes in the right forearm.
* **Wrong:** the green lies there as flat, evenly bright patches with a hard, ragged outline, like splinters of coloured plastic. At
  the upper end of the lower hole sits a blue-violet wedge with straight edges and a sharp corner. An ultramarine line follows the
  rims, and that comes close to the glowing outline the art bible forbids. In `a_close2` 1 and at game size it does read as light.
* **Fix:** soft edges on the green, brightest at the deepest point and falling off outwards; a little of it on the undersides of the
  tendons; the violet really `#7B3CFF` instead of blue, half as strong, gone after a few millimetres; cover or round off the wedge.

### 3. MINOR: satchel flap and elbow patch wear the red that belongs to the book

* **Where:** `set2_angles` 4 to 8, `set2_close1` 5, `set2_close2` 1, `set2_macro` 7 and 8, `set2_game` 3 and 4.
* **Wrong:** by eye it is the same oxblood as the covers. Chapter 4 keeps that colour for book leather only, and the order says only the
  covers are red. In the game camera the flap is the strongest colour right beside the forearm. It is also too new for twelve years
  of lecture notes: no pale fold, no scuffed corners, no buckle scars.
* **Fix:** turn both leathers to tobacco brown `#4A382A`, the patch a step darker; wear on the fold of the flap, on its lower corners
  and under the two closing straps.

### 4. MINOR: seen from her left, the nose is too red

* **Where:** `a_close1` 3, `a_close2` 4, `a_close3` 8, the same in set 2: bridge to tip of the nose and the inner cheek.
* **Wrong:** a closed brick-red area with a visible border against the pale cheek. It reads as sunburn or paint. From the front
  (`a_close1` 1) the redness is right.
* **Fix:** about a third less saturation; keep the red at the wings of the nose, at the old break and in a few small veins; let the
  border run out in spots over two or three centimetres.

### 5. MINOR: the eyebrows are not thin, they are gone

* **Where:** `a_close2` 2, `a_angles` 1, faint even in `a_close1` 1.
* **Wrong:** thin and plucked is agreed, but from bust distance there is nothing left between forehead and lids, and the second read
  loses expression.
* **Fix:** same narrow shape, hairs about a third darker and denser at the inner end, left and right not alike.

### 6. MINOR: from behind and from the game camera the glove reads as a plaster hand

* **Where:** `a_angles` 2 to 4, `a_light` 2, 4 and 6, `a_close2` 7, `a_game` 2: back of the left hand and wrist.
* **Wrong:** even mid-grey over modelled knuckles and tendons, with no seam, edge or dirt that survives the distance. The right hand is
  the changed one; a second strange hand tells the wrong story. In `a_close1` 7 and 8 it is clearly a glove.
* **Fix:** bring what the palm has to the back: darker seams, hand grease on fingertips and heel, a dark bound edge at the wrist; the
  whole glove a step darker and warmer.

### 7. MINOR: strap, belt and folio sink into the coat at game size

* **Where:** `a_game` 1 and 3, weaker in 2 and 4; `a_light` 4 to 6.
* **Wrong:** in the dark light leather and book have the same value as the wool, so the diagonal, the belt and the heavy left side
  disappear. Under the warm lamp (`a_light` 5) the front of the coat turns chocolate brown and moves even closer to the leather. Cuff
  and lining (`a_close3` 1 and 7) have hardly any olive left in their brown.
* **Fix:** strap and belt about a fifth lighter, with a rubbed upper edge; folio one more step greyer; the dyed wool cooler, towards
  `#1E1F21`, and brown only in the patches; a little more green in cuff and lining.

### 8. MINOR: the slate trousers have no history, and perhaps two colours

* **Where:** `plain_angles` 1, 4, 5 and 8, `plain_close` 3, 4, 7 and 8, `set2_angles` 1 to 8: everything above the turn-ups.
* **Wrong:** the largest surface of these two outfits is evenly dark and smooth, like felt or neoprene. No shine on the seat, no
  knees, no crease, no twill until the macro picture. By eye they are also greener and darker than in her own set (`a_angles` 1 and 8,
  `a_close2` 1 and 5), where they are proper slate.
* **Fix:** rubbed, smoother cloth on seat and thighs, slightly paler knees, a tired crease, twill a little stronger. Measure the
  colour of all trouser pieces and give them one value, `#3A4147`: trousers must not change colour with the boots.

### 9. MINOR: the edges of the covers look like rust, the brass corners like a scribble

* **Where:** `a_close1` 1 and 4, `a_close2` 2 to 4, `a_close3` 8: the leather turned in round the combed paper, the board edges, the
  corners.
* **Wrong:** orange blotches run evenly along every edge. That is rusty sheet iron, not calf scuffed to red suede, and it is the most
  saturated spot beside the face. The brass corners are yellow lines without body.
* **Fix:** edges as dark as the outside of the boards, bright suede only at corners and at the break; corners as one closed piece of
  brown metal, bright on the outer edge, green in the engraving.

### 10. MINOR: the tide marks on the skirt look like chalk strokes

* **Where:** `a_angles` 3 to 5, `a_close3` 2 and 3: lower third of the coat, her left side and back.
* **Wrong:** single pale arcs that do not follow the hem and end for no reason.
* **Fix:** one broad, soft edge all the way round, roughly parallel to the hem and higher where the cloth drags, with less contrast.

### 11. MINOR: the brass is worn on every edge alike and has no green

* **Where:** `a_close2` 5 and 6, `a_macro` 1 and 2: buckle, coat buttons.
* **Wrong:** a gold line on all edges, inside and outside, looks like an automatic edge mask. The green in the creases is missing.
* **Fix:** brown edges, bright only on the prongs, the outer bar and the button she uses every day; `#4F6B5C` in the creases.

### 12. MINOR: the navy patch turns into a torn blue spot

* **Where:** `a_angles` 2 and 3, left upper sleeve. Near by, in `a_close2` 4, it is good.
* **Wrong:** from full-figure distance it is a ragged, saturated blue, a colour the palette does not have.
* **Fix:** grey it down towards wet slate and lower the contrast of weave and stitches.

### 13. MINOR: pale shiny streaks on the living hand

* **Where:** `set2_close1` 7, `plain_close` 5, `set2_close3` 7: back of the left hand, from the wrist along the tendons.
* **Wrong:** they look like an old scar or like plastic, and the rest of the hand is smoother than face and neck.
* **Fix:** less shine on the tendons; pores, veins and red knuckles as on the neck.

**Why nothing is MAJOR.** I weighed 1 and 3 longest. The grey patch shows in the neutral studio light from the front and from her left; I
do not see it in the other two lights or in the game camera. The satchel breaks a written colour rule, but the picture does not suffer
from it. Neither should hold up the step.

## Automatic fails

* **Floats, is not connected, goes through something:** no. The cross strap ends in a riveted ring on the belt, the chain hangs from its
  own ring, the folio from its leather frog, the satchel from two rings.
* **Primitive shapes, plastic surfaces:** no. Closest to it are the glove (6), the hair shine (1) and the straight wedge in the lower
  hole (2).
* **Bad anatomy:** no. Fingers have joints and different lengths, the neck has tendons and folds, the eyes are alive: ring round
  the iris, unequal pupils, wet lid edge.
* **Perfect symmetry:** no. Lids, hair, covers, sleeves, laces and dirt all differ from side to side.
* **Detail spread evenly:** no. Coat and trousers are calm, detail sits at the arm, the head, the belt and the hem.
* **Belts, pouches, runes without a reason:** no. Every strap carries something.
* **Stretched textures, visible seams, blurry next to sharp:** no. Herringbone, nap and weave run on without stretching, and I found no
  layout seam. A little soft: the ribs of the braces in `plain_macro` 1 and the living hand (13).
* **Collapsing elbows, shoulders, knees:** no, as far as a rest pose can show it.
* **Reminds of an existing game:** no. Long dark coat and tall boots are close to the general wardrobe of *Bloodborne*, but the covers, the
  bare vellum arm and the chained book take her out of it. In tweed she is a type, not somebody else's character.

## Keep at all costs

**The right forearm as it is now:** the tidemark above the elbow, ruled lines and prick holes, the thick sewn rims, the dry tendons, and
the fact that it is the only large pale thing on the figure.

Also keep: the quiet, matt black of the coat around it, which must not get any noisier; the tweed with its flecks; the linen with the ink
spots on the cuff; the five bands on the back; the lead type in the hem; the two unequal eyes.

ABOVE MINOR: no
