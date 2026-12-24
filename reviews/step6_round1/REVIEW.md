# Review, step 6, round 1: how the skeleton moves skin and clothes

## First impression

Standing, turning, striding and crouching she is one person. Hips and knees keep their mass, the belt stays where it is, the long
skirt falls with real weight, and the right hand looks like bone under thin skin. I believe this body from the waist down and from the
elbow to the fingertips.

It comes apart in two places. At the left hip the book and the skirt know nothing of each other: as soon as the left thigh goes
forward, the cloth runs through the middle of the book. And when the arms go up, the shoulders stop being shoulders: the arm stands in
the clothes like a pole in a bucket, in all three outfits. Elbows, wrists and sleeves keep their volume, but they bend like hoses, not
like joints with a bone and a fold.

**0 BLOCKER, 2 MAJOR, 9 MINOR.**

## Faults, worst first

### 1. MAJOR: the book goes through the skirt

* **Where:** `a_legs` row 2 col 1 and `a_poses` row 2 col 1 (crouch, from behind left); `a_legs` col 3, both rows (knee up); `a_legs`
  col 2, both rows (stride). Left hip and left half of the skirt.
* **Wrong:** In the crouch the book disappears into the coat at the left hip, and only its lower end sticks out again at the back,
  through cloth that has no opening there. With the knee up it hangs *inside* the skirt when seen from the front (row 1 col 3, its
  shadow falls on the lining) and *outside* the same cloth when seen from behind (row 2 col 3). In the stride it hangs outside from
  behind, while a corner of book and chain shows under the crotch from the front. A thing cannot be on both sides of a cloth. Running
  and crouching are everyday poses, and in the crouch it is visible at full figure size.
* **Fix:** The book is always the outermost layer: thigh, then cloth, then book. Give the book a box collider slightly larger than
  itself that the skirt at the left hip may not enter. Weight the strip of skirt under the book (the dent) to the book's own bone, so
  both travel together. Let that bone swing out and back with the left thigh from about 30 degrees of bend. Test: from her front right
  no part of the book may be seen through the open front of the coat in crouch, stride and knee up.

### 2. MAJOR: with raised arms the shoulders collapse, in all three outfits

* **Where:** `plain_arms` row 1 col 1 (right shoulder) and row 2 col 1 (left shoulder); `set2_arms` row 2 col 1 (left shoulder);
  `a_shoulders` row 1 col 1 (both shoulders) and row 2 col 1 (left armpit from behind).
* **Wrong:** In the plain shirt a black slot runs round the arm on top of the shoulder, as if the sleeve had been cut off and stuck
  back in. A sewn sleeve has no slot. In the tweed jacket the left shoulder stays behind as a square box corner beside the head and the
  sleeve comes up out of it. In her coat the right shoulder turns into a flat shelf with the arm standing in it, and the left sleeve
  enters the body at a hard ring. Everywhere the outline steps inwards from body to arm; on a person that line runs from the ribs into
  the upper arm without a step. The chest opens like a funnel (in the plain shirt to about twice the width of the waist) without one
  pull fold. From behind, the left armpit of the coat is creased into a knife-sharp V with smeared streaks beside it.
* **Why not minor:** It shows at full figure size, not only close by. Arms straight out (col 2 of the same pictures) are clean, so the
  break lies between there and straight up, which is where a cast and a blow from above happen, and the game camera looks down on
  exactly this spot.
* **Fix:** From about 100 degrees on, lift the collarbone another 25 to 30 degrees and pull it towards the neck. Hand the top of the
  shoulder over from the chest to a helper bone that takes half of the arm's turn. Add corrective shapes at about 130 and 170 degrees
  for every body item: the slot closes into two or three soft folds between shoulder and neck, the armpit line runs unbroken from ribs
  to upper arm, long pull folds go from belt to armpit. Jacket: tip the pad in towards the neck so that it lies against the arm. Then
  show one arm raised to 130 degrees, as in a cast, in all three outfits.

### 3. MINOR: the nape falls to pieces when both arms are up

* **Where:** `a_shoulders` row 2 col 1, `a_arms` row 2 col 1. Behind the neck, between and below the closed covers.
* **Wrong:** The covers shutting is right; what lies between them is not. The collar is blown up like a bag under the left cover. Torn
  spine and stubs are crushed into loose splinters with dark holes between them, and one piece hangs down like a tongue. The cross strap
  kinks like a hockey stick and its upper end reads as a cut end standing free beside the right cover. Only seen close by in the most
  extreme pose, therefore minor. If a cast with one arm shows it as well, it is major.
* **Fix:** Fasten the upper end of the strap to the top of the right shoulder and let it run on under the collar for another 10 cm, so
  that the slot never shows an end. Keep the spine one stiff piece on the right cover. Let the stubs follow the base of the neck and be
  pressed flat instead of crossing each other. Give the collar a middle bone, so that it folds along the nape instead of inflating.

### 4. MINOR: the fists do not close

* **Where:** `a_hands` row 3 col 2 (left hand, glove) and row 2 col 2 (right hand from the front).
* **Wrong:** The thumb of the glove bows out like the handle of a jug, nearly half as wide as the fist, and its tip vanishes in the
  palm; the fingers end in four short stubs. On the right hand the index finger makes an open triangle you can look into, and the thumb
  stands in that gap instead of lying across the fingers. From outside (row 1 col 2) the right fist is believable.
* **Fix:** Turn the root joint of the thumb inwards by 30 to 40 degrees first, then bend the two outer joints until the pad lies on the
  middle bones of index and middle finger. Fingers: about 85 degrees at the knuckle, 100 at the middle joint, 60 at the last, each finger
  a little different, until the tips touch the palm. Glove: a corrective shape that lays the web of the thumb flat.

### 5. MINOR: the point of the right tail stands up from the floor

* **Where:** `a_legs` row 2 col 1 (bottom right) and row 1 col 1 (bottom left); `a_poses` row 1 col 1 (dark tongue beside the right boot).
* **Wrong:** In the crouch the pointed end curls up like a wood shaving, about a hand high. Heavy wool folds over and lies down. From the
  front the tip also reaches as low as the sole of the nearer boot, although it lies farther away, so it is probably in the floor.
* **Fix:** Floor collision for the last bones of the tail, a limit of about 40 degrees of bend from bone to bone, and more weight than
  stiffness at the tip, so that it lies flat behind her.

### 6. MINOR: sleeves, trousers and waist bend without folds

* **Where:** `a_shoulders` row 2 col 3 and `a_legs` row 2 col 1 (left elbow of the coat); `plain_poses` row 2 col 1 (seat and hollow of
  the knee); `a_shoulders` row 1 col 4 (waist of the coat in the twist).
* **Wrong:** The volume is right, the cloth is not. The sleeve goes round the elbow like a filled hose, the trousers sit on the seat like
  a rubber skin, and the coat turns at the waist without one diagonal fold.
* **Fix:** Corrective shapes driven by the joint, coming in late and not evenly: from about 80 degrees three folds in the crook of the
  elbow and a flat pull over its tip; pull folds from crotch to hip and two folds behind the knee; two or three slanting folds at the
  waist in the twist.

### 7. MINOR: bare elbow and wrist bend like a hose

* **Where:** `a_shoulders` row 1 col 3 (right elbow); `a_hands` row 2 col 3 (right wrist).
* **Wrong:** This is the body with no spare flesh, yet the bent elbow is round and soft and has no bone at its tip. The wrist bends back
  in one even curve, without a crease and without an edge at the heel of the hand.
* **Fix:** Elbow: a corrective shape that pushes the tip of the bone out, flattens the skin beside it and sets one crease in the crook.
  Wrist: shorten the zone that bends to about 3 cm, keep the heel of the hand stiff, add two skin folds on the back.

### 8. MINOR: the open mouth is a black hole

* **Where:** `a_face` row 1 col 2 and row 2 col 2.
* **Wrong:** No teeth and no tongue, only flat black, and the cheeks hardly follow the jaw. It looks like a cut in a mask.
* **Fix:** Upper teeth and a tongue that catch some light; corners of the mouth down and slightly in; cheeks longer and hollower with the
  jaw; the lower lip lies against the teeth.

### 9. MINOR: head thrown back, throat and nape

* **Where:** `a_face` row 1 col 4 (throat) and row 2 col 4 (nape).
* **Wrong:** Seen from the front the floor of the jaw runs into the throat almost without an edge, a smooth tube down to the collar. The
  same neck has a very good tendon when the head turns (row 1 col 5). At the nape the ends of the hair push into the stubs of the book.
* **Fix:** A corrective shape for the head back: edge of the jaw, larynx, two tight cords down to the collarbones. Let the stubs lean back
  a few degrees with the neck, or stop the hair in front of them.

### 10. MINOR: starting gear, jacket against satchel and thigh

* **Where:** `set2_poses` row 1 col 1 and row 2 col 1 (right hip, crouch); row 1 col 3 (left front of the jacket, stride).
* **Wrong:** In the crouch the front corner of the jacket cuts slantwise across the satchel that is worn over it and shows its dark
  inside; from behind the bag looks stuck to the hem. In the stride the left front corner stands out past the thigh like sheet metal
  instead of falling over it.
* **Fix:** The satchel is a collider for the right half of the jacket and slides back when she crouches. The left front corner gets more
  weight and rests on the thigh, so that its point hangs down on the outside.

### 11. MINOR: three small openings

* **Where and wrong:** `plain_poses` row 2 col 1, lower back: the lower edge of the shirt stands off the waistband with a dark gap.
  `a_legs` row 2 col 3 and `a_poses2` row 2 col 3: a keyhole opens at the top of the back vent. `a_shoulders` row 1 col 2, `a_poses` row 1
  col 4 and `a_poses2` row 1 col 4: a flat black wedge in the right armhole behind the arm.
* **Fix:** Let the shirt run 10 cm further down inside the trousers and move that part with the hips. Move the top 5 cm of the vent, both
  layers, with the same bone. Put a lining wall into the armhole, so that one looks at cloth and not into nothing.

## The automatic fails, one by one

1. **Floats, is not connected, goes through something else: yes.** The book goes through the skirt in crouch, stride and knee up (fault
   1). With both arms up the end of the cross strap also looks loose (fault 3). Belt, buckle and chain hold in every pose.
2. **Primitive shapes, plastic surfaces: no.** The nearest thing to it is the box corner of the tweed jacket with raised arms (fault 2).
   Surfaces cannot be judged in clay.
3. **Bad anatomy (mitten hands, finger lengths, collarbones, pipe neck, dead eyes): no.** Hands at rest are right in length, knuckles and
   tendons, the neck has a real tendon when it turns, the eyes look at something. The fists and the thrown-back throat are weaker, but not
   wrong enough to fail.
4. **Perfect symmetry: no.** Face, arms, coat and hem are different left and right, and stay so in every pose.
5. **Detail spread evenly: no.** Covers and bare arm lead, the skirt stays calm.
6. **Things without a reason: no.** Everything that hangs on her has a job, and in most poses it hangs like it.
7. **Stretched textures, visible seams, blurry next to sharp: no,** as far as clay can show it. The streaks at the left armpit with raised
   arms (`a_shoulders` row 2 col 1) say that a texture will stretch there; look again in colour.
8. **Elbows, shoulders, knees that collapse: yes, the shoulders with raised arms** (fault 2). Elbows and knees: no, they keep their volume
   in every pose, even in the crouch.
9. **Reminds of a character from an existing game: no.** The covers behind the head and the one bare arm are her own.

Who or what made this? Standing, striding and crouching: who. With raised arms: what.

## Keep at all costs

**The fall of the long skirt in the stride (`a_legs` col 2, both rows): it has weight, it opens over the lining, it lies on the legs
without sticking to them, and no repair of the book may make it stiffer.**

Also keep:

* the right hand at rest, with its tendons and its long fingers (`a_hands` row 1 col 1)
* the mass of hips and knees in crouch, stride and knee up, and the trouser legs over the boot tops
* the shoulders with the arms straight out (col 2 of the three `arms` pictures); this is the quality the raised arm has to reach
* the covers: clear of the head in crouch, twist and turn, and shutting like a book when the arms go up
* the neck with the head turned to the side (`a_face` row 1 col 5)

ABOVE MINOR: yes
