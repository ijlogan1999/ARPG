# Order for the reviewer, step 4, round 6

You are a fresh art director. You have not seen this character before. Read, in this order, only these files:

1. `reviews/REVIEW_BRIEF.md` (how to review)
2. `ART_BIBLE.md` (the only standard)
3. `concepts/02_design_bound.png`, `concepts/05_turnaround.png` (what was drawn)
4. every `.jpg` in `reviews/step4_round6/`

No code, no edits, no commands, no other folders, no earlier reviews. You have 15 minutes.

**What is judged: step 4, the fine model that goes into the game.** The pictures show the real game mesh (about 99,100 triangles with hair,
eyes and teeth, limit 100,000) with the relief that was baked from the fine model, in plain clay so that nothing hides behind colour. Judge: does the
relief tell cloth, leather, metal, paper, horn and skin apart; are folds, seams, hems and stitches in the right place, the right size and
believable; do edges look like cloth with a thickness; anything polygonal, dented, swollen, smeared or stair-stepped; holes, black
patches, things that go through each other or float; face and hands; whether the layout is stretched; whether the lighter versions keep
the shape.

**The pictures**

* `a_angles`, `a_close1..3`, `a_sil`, `a_game`: her own set, the black coat (`a_game` is the real game camera, figure about 150 pixels tall, enlarged twice)
* `a_net`: the triangles. `a_grid`: a checkerboard on the texture layout. Squares should stay square and change size only between pieces, never within one
* `set2_`: the starting gear, tweed jacket, tie, oxfords, satchel. `plain_`: nothing equipped, the shirt, trousers and shoes that are always underneath
* `lods`: the full mesh in the first row and the three lighter versions below it (about 36,800, 14,200 and 4,900 triangles without hair; they are used only
  when she is far away, the last one when she is a few dozen pixels tall)

**Missing on purpose, belongs to later steps:** all colour, wear and dirt, how much every material shines, the rig and every pose. Hair and eyes are the
real ones and keep their colour in these pictures, but they are judged in the next step. She stands in the rest pose, arms away from the body, straight face.

**Done on purpose, not faults:** two torn-off book covers stand open behind her head, sewn to what is left of the old coat collar, the left one split straight along the grain, the right one torn; the torn spine
hangs on the right cover and is bent back; five sewn bands of uneven length hold the back together; the pleats under the belt are folds sewn down by hand, each with three stitches across its end; the row of bars
in the left hem are pieces of lead type from the university press, sewn in so that the coat hangs straight in the wind; the vent opens from mid-thigh and the
left half laps over the right; the coat's right front is cut away at the hip, its right back half swings out behind the leg and runs down to one point; the lower
corner of the left front is folded back and held by a button; the lapels end at the neck in one straight cut; the nail of the right index finger has
grown into a pen nib; three sewn holes in the right forearm show the tendons; the right arm is 3 cm longer than the left; thin plucked eyebrows; the right eyelid
droops; the grey glove is a size too big, empty and blunt at the fingertips, sewn from panels with the seams outside, and goes over the shirt cuff; the tweed jacket was bought for a taller man: shoulders too wide,
no waist, left sleeve turned back once; it is taken in at the back by hand with one pointed dart whose thread has torn out in one place; a book drags its left pocket down and pulls one long fold from the breast pocket, the flap of the right pocket
is half tucked in, its right sleeve is unpicked above the elbow, the patch on its left elbow is sewn on by hand; the braces are hidden while a jacket is worn; the waistband of the trousers ends in a
buttoned tongue, because they were bought eleven kilos ago; the waistband hangs from the braces and sags between them; one brace crosses over the other on the back. The plain shoes stay plain.

List at least five specific faults, worst first, each with picture and panel, place on the figure, what is wrong, how to fix it, and how
bad it is (BLOCKER, MAJOR, MINOR). Then what you would keep at all costs. Write it to `reviews/step4_round6/REVIEW.md`, the only file you
write. Last line exactly `ABOVE MINOR: yes` or `ABOVE MINOR: no`.
