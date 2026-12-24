# Review: step 6, skeleton and skinning, round 3

All eleven pictures, 83 panels; the close pictures of shoulders, legs, hands and face at least twice. Rows count from the top, columns
from the left. "x 580, y 650" is the rough pixel position in the picture.

## First impression

She holds together. In the poses that come near the game (cast, arms to the front, stride, arms down) the shoulders stay shoulders, knees
and hips keep their flesh, and the greatcoat behaves like a heavy coat: in the stride its front slides off the thigh, the pleats open, and
the tail comes to rest on the back leg. I searched every panel for an arm in the coat, a leg through the skirt, the book in the thigh and a
cover in the head, and found none.

What is left: places where cloth behaves like a shell and not like cloth, and shapes that only come apart in poses she never takes. The
tweed jacket is the weakest of the three sets. It answers the body less than the greatcoat does.

Not shown, so not judged: closed eyelids, the roll, the game camera itself.

## Faults, worst first

BLOCKER 0, MAJOR 0, MINOR 13. If there is time for only three, take 1, 2 and 3: they sit in the poses closest to the game.

1. **MINOR. Tweed jacket, left side over the lifted thigh.**
   * Where: `set2_poses`, row 2, column 3 (x 1165, y 780) and row 1, column 3 (x 1290, y 300). The same stiffness in the crouch: row 2,
     column 1 (x 250, y 870) and row 1, column 1 (x 175, y 380).
   * What: in the stride the jacket wraps the thigh as one smooth egg with a round edge and hardly a fold; from the front its corner
     stands out as a stiff wedge. In the crouch the back hem becomes a level tray around the seat, and the satchel has turned with the
     hips instead of hanging, one ring nearly above the other.
   * Fix: let the side fall straight down from the highest point of the thigh instead of wrapping it, with two pull folds from the lowest
     closed button to the hip. In the crouch the back hem hangs from the seat. The satchel hangs with both rings level and leans on the
     thigh.
   * Why not worse: at 150 pixels it reads as a jacket that flares in the run.

2. **MINOR. Greatcoat, the lifted left front.**
   * Where: `a_poses2`, row 1, column 3 (x 1293, y 195); its inside at the upper edge of `a_legs`, row 1, column 3.
   * What: with one knee up the front rises in an arch about a hand's breadth above the thigh, with air under it. Cloth that hangs from a
     belt and lies on a knee sags between the two. This bulges upwards like bent sheet metal.
   * Fix: the front never rises above the straight line from the belt to the top of the knee. Lower the upper bones of the front until the
     lining touches the trousers along the thigh, and gather two or three short folds in the groin.
   * Why not worse: the pose is harder than the run, and from above the cloth itself hides the gap.

3. **MINOR. Right fist.**
   * Where: `a_hands`, row 2, column 2 (x 580, y 650); a slit of the same gap in row 1, column 2 (x 672, y 285).
   * What: from the thumb side the fist is hollow. A triangular gap stays open between index finger, thumb and palm, with another
     fingertip standing in it. The last two finger segments form one straight stick because the end joint does not bend, and the thumb
     hangs beside the fingertips instead of closing over them.
   * Fix: knuckles to about 90 degrees, middle joints to about 100, end joints to 60 or 70, until the fingertips press into the palm.
     Thumb across the middle segments of index and middle finger. Keep the present shape as the grip around a handle; for that it is right.
   * Why not worse: seen from the back of the hand it is a believable fist, and in the game it is about eight pixels tall.

4. **MINOR. Greatcoat, front edge of the left half.**
   * Where: `a_legs`, row 2, column 1 (x 60, y 800), row 2, column 2 (x 505, y 780), row 1, column 2 (x 930, y 330); still readable at full
     figure in `a_poses`, row 2, column 1 (x 120, y 880).
   * What: outer cloth and lining part along the edge, and a black slot shows between them, wide in the crouch, hair-thin in the stride.
     The edge reads as two shells, not as one turned hem.
   * Fix: the same weights for both layers within a hand's breadth of the edge, or a turned strip that closes it. The visible thickness
     stays at about 5 mm in every pose.
   * Why not worse: in the stride it is a thin dark line at the edge of a black coat.

5. **MINOR. Crook of the left elbow, bent hard.**
   * Where: `set2_poses`, row 2, column 4 (x 1648, y 657); `a_poses2`, row 2, column 2 (x 685, y 655); close in `a_shoulders`, row 2,
     column 3 (x 1120, y 825).
   * What: upper and lower sleeve do not meet. A deep pocket stays open, in the tweed as a black spot beside the leather patch, and the
     outside hangs as a round sack without the point of an elbow.
   * Fix: from about 100 degrees on, a shape in which both halves of the sleeve press against each other in two folds, with the elbow
     showing through the cloth. Check in the jacket whether the black spot is a fold or a real hole; there is no close picture of it.
   * Why not worse: with the elbow at about 90 degrees, as in the cast (`a_arms` and `set2_arms`, row 2, column 1), it is not there.

6. **MINOR. Tweed jacket, the body under raised arms.**
   * Where: `set2_arms`, all columns, clearest in row 2 (creases at the small of the back, y 1010; hem, y 1085).
   * What: hem, pocket and creases are the same in all three panels, whatever the arms do. The length the raised arms need comes out of the
     flank, which stretches smooth like rubber from armpit to pocket. A loose jacket without a belt would be pulled up.
   * Fix: lift the hem on the side of the raised arm, 4 to 6 cm in the cast and about 10 cm overhead, with pull folds from the armpit to the
     closed button.
   * Why not worse: from above nobody misses five centimetres of hem during a cast.

7. **MINOR. Nape and left armhole, both arms overhead.**
   * Where: `a_shoulders`, row 2, column 1; from further away `a_arms`, row 2, column 2 (x 990, y 868); the tweed in `set2_arms`, row 2,
     column 2 (x 933, y 877).
   * What: under the shut covers the torn scraps of the spine bunch up in a dark gap (x 345, y 620) and look like a broken mesh. The end of
     the old collar hangs beside them like a finger (x 262, y 650). The left sleeve enters the coat like a pipe in a socket, with one hard
     lip across the shoulder blade (x 210, y 655).
   * Fix: tuck the scraps between the covers when they shut and close the collar under them; lay the collar end flat on the shoulder; break
     the lip into two or three folds running towards the spine.
   * Why not worse: she never takes this pose. In the cast nothing of it can be seen at full figure; there is no close picture of that nape.

8. **MINOR. Deep crouch in her own set.**
   * Where and what: `a_legs`, row 2, column 1 (x 150, y 765), the left thigh presses a perfectly round ball into the skirt and no fold
     runs from it. `a_poses`, row 1, column 1 (x 145, y 440), the right tail lies on the ground as a straight narrow tongue, about a forearm
     long. `a_legs`, row 1, column 1 (x 285, y 220), the lower end of the cross strap reads as a cut tongue in front of the belly; its way
     to the belt cannot be seen.
   * Fix: two or three folds from the knee to belt and hem; let the tail buckle twice where it meets the ground; keep the end of the strap
     under the left front or show it running to the belt.
   * Why not worse: extreme pose, nothing goes through anything.

9. **MINOR. Open mouth.**
   * Where: `a_face`, row 1, column 2 (x 635, y 213) and row 2, column 2 (x 540, y 597).
   * What: the mouth opens as a small ragged hole. The corners are drawn together, the lips lose their thickness at the edge, the upper
     contour is jagged, and the cheeks stay as they are at rest.
   * Fix: corners as far apart as at rest; the lower lip goes with the jaw, the upper lip stays with the skull, both keep a rolled edge; the
     cheek lengthens between cheekbone and jaw.
   * Why not worse: it takes a picture this close to see it.

10. **MINOR. Throat, nape and hair when the head moves.**
    * Where: `a_face`, row 1, column 4 (x 1390, y 260), row 2, column 4 (x 1525, y 605), row 1, column 5 (x 1785, y 160).
    * What: with the head up the throat is a smooth column from chin to collar, without a larynx and with hardly an angle where the jaw
      ends. On a gaunt woman of fifty-two everything would show there. Behind, the nape hair comes down on the paper stubs; I cannot tell
      whether it rests on them or goes into them. With the head to the side a hole in the hair behind the right ear shows bright skin; I
      cannot tell whether it is there at rest too.
    * Fix: larynx and two cords above the pit of the throat in the head-up shape; nape hair stays a finger above the stubs; the hair behind
      the ear follows the head alone.
    * Why not worse: at rest and turned to the side the neck has its cords and looks right.

11. **MINOR. Left shoulder in the full twist.**
    * Where: `a_shoulders`, row 2, column 4 (x 1745, y 715).
    * What: with the arm back, the head of the sleeve sits under the end of the shoulder strap as a ball, cut off from the chest by one hard
      curved edge, like the joint of a doll.
    * Fix: spread the change from shoulder to upper arm over a hand's breadth at the front, and let the end of the shoulder strap lie on the
      sleeve.
    * Why not worse: extreme pose; with the arms down (`a_poses2`, row 2, column 1) this shoulder is clean.

12. **MINOR. Right brace in the plain clothes.**
    * Where: `plain_arms`, row 2, column 1 (x 354, y 880), worse in column 2 (x 998, y 890).
    * What: a brace under tension runs straight from the shoulder to the crossing. With the arm up this one swings out in a hook around the
      shoulder blade, and overhead it folds over in a loop.
    * Fix: weights from spine and collarbone only, none from shoulder blade or upper arm.
    * Why not worse: one thin line in the simplest clothes, and the cast is seen from above.

13. **MINOR. Right wrist, bent back.**
    * Where: `a_hands`, row 2, column 3 (x 1010, y 560).
    * What: the wrist keeps its thickness but bends like a hose, in one long even curve without a fold in the skin.
    * Fix: put the bend into 3 to 4 cm, two or three creases on the back of the wrist, the heel of the hand pressed out a little.
    * Why not worse: volume and direction are right, only the skin is missing its answer.

## The automatic fails, one by one

* **Floats, is not connected, goes through something: no.** No arm in the coat, no leg through the skirt, no book in the thigh, no cover in
  head or shoulder. Belt, chain and the stitches of the collar hold in every pose. Closest calls: two scraps under the right armpit with
  the arms to the front (`a_shoulders`, row 1, column 2, x 730, y 262), too small for me to see what holds them; the nape hair on the stubs
  (fault 10); the end of the cross strap in the crouch (fault 8).
* **Primitive shapes, plastic surfaces: no.** Surfaces cannot be judged in clay. The only shape that comes near a primitive is the ball over
  the thigh in the crouch (fault 8).
* **Bad anatomy: no.** The right hand has knuckles, tendons and correct finger lengths. The gloved fist is soft, as a glove a size too big
  should be, but it has four fingers and a thumb. The eyes look at something. The neck comes near a pipe only with the head up (fault 10).
* **Perfect symmetry: no.** Face, arms, sleeves, covers and hem differ left and right, in the plain clothes too.
* **Detail spread evenly: no.** In every pose the bare right arm and the covers are read first, and skirt and trousers stay calm.
* **Belts, pouches, spikes without a reason: no.** Strap, belt, chain, book and satchel carry or hold something in every pose.
* **Stretched textures, visible seams, blur: no, as far as clay can show it.** There are no textures in these pictures. The one stretch I see
  is in the shape of the jacket's flank (fault 6).
* **Elbows, shoulders, knees that collapse: no.** Elbows, knees, hips and the right shoulder keep their volume everywhere, also in the plain
  clothes, where nothing hides them (`plain_poses`, columns 1 and 3). Only the left shoulder, with the arm straight overhead, is swallowed
  by the sleeve (fault 7), and she never takes that pose.
* **Reminds of a character from an existing game: no.** I looked for a name and found none. The collar of book covers, the half coat and the
  one bare arm belong to her.

Would a stranger ask "who made this?" or "what made this?" Who.

## Keep at all costs

The right arm from the torn shoulder down to the split nail (`a_shoulders`, row 1, column 2; `a_hands`, row 1, column 1) and the greatcoat in
the wide stride (`a_legs`, row 1, column 2): whatever is repaired above, these two must not lose anything.

ABOVE MINOR: no
