# Review, step 8, round 28

## First impression

A tall, damaged woman with a torn book behind her head and one pale arm she does not want near her. That is an idea, and it reads from the
game camera, from behind and in the dark. The yard is a believable place, and the light is slate and tobacco as the bible asks. The full
figure answers "who made this?". Near the head the answer weakens: the hair changes colour inside one picture and looks like painted slabs,
and under the lamp the face turns to wax and loses its fifty-two years. Both sit exactly where a portrait is looked at first.

Pixel positions are approximate and refer to the picture as delivered.

## Faults, worst first

### 1. MAJOR: the hair is two colours on one head and lies in slabs
* **Where:** `faces`, right panel: light taupe from the parting to her right temple (1600, 180), nearly black directly beside it (1760, 170), with a hard
  border along the parting. The left panel shows the same, weaker (260, 180 against 420, 170). In the middle panel and in `beauty_6_bust`
  (700, 430) all of it is almost black. `close`, lower left (330, 780): a smooth gray-brown cap behind, black at the side (400, 740).
* **What is wrong:** within one head it looks like two wigs or a dye job, and between two spots in the yard she changes her hair colour. In
  `beauty_6_bust` the mass over the forehead (620 to 1000, 380 to 500) is made of broad, flat, overlapping strokes with little light in them; the
  fine strands exist only at the edge. It looks painted beside skin with pores.
* **Fix:** bring the two sides together. Lower the broad sheen on the lit side, lift the shaded side to a readable dark brown, and let the change run over
  several locks instead of along one line. Break the wide strokes on the crown into narrower ones with varied value. Check the three `faces` places
  side by side: it has to be the same dark brown with gray at the temples in each.

### 2. MAJOR: under the lamp, skin turns to wax and the face loses its age
* **Where:** `beauty_4_cast`, cheek, jaw and neck (720, 340); `beauty_2_corner`, face (650, 225); `beauty_5_strike`, face and neck (865, 210);
  first frames of `play_run` and `play_roll`.
* **What is wrong:** the cheek is one smooth peach surface without pores, folds or a clear shaded side, and the eye sits in an orange rim. She looks like
  a young man made of wax. The woman of `faces` and of the shade panel in `lights` (upper right), with bags, folds and a history, is gone. In
  `beauty_4_cast`, the most dramatic portrait, that is the first thing seen. It is the plastic look the brief forbids.
* **Fix:** less lamp on the face in these cameras, and a real shaded side. Reduce the orange glow through the skin, keep roughness and fine
  relief visible at this distance, and keep the folds beside the mouth and under the eyes. The shade panel of `lights` is the target for her age.

### 3. MINOR: the bust is lit from a place the picture does not explain
* **Where:** `beauty_6_bust`, underside of the jaw and neck (850, 970), collarbone (800, 1180), eyelids (650, 600 and 830, 575), against the
  blue-gray nose and mouth (740, 700).
* **What is wrong:** the warmest and brightest skin is under the chin, the middle of the face is cold and flat. The neck seems to glow from inside and
  pulls the eye below the face.
* **Fix:** lower the warm light from below by about a third, take the red out of the neck and lids, and give the lamp-side cheekbone the brightest value.

### 4. MINOR: the vellum arm burns out in the lamp
* **Where:** `beauty_1_lamp`, forearm and hand (465, 430); `beauty_4_cast`, back of the hand and elbow (310, 390 and 500, 560); `beauty_5_strike` (760, 370);
  `game_far` (912, 540).
* **What is wrong:** the first read is right, but ruling, pricking and follicle dots vanish in a cream-yellow surface. It looks like a rubber glove
  instead of parchment. `close`, upper left, shows what is lost.
* **Fix:** hold the arm slightly below its present brightness under the lamp and let the ruled lines and the yellowing at the edges survive.

### 5. MINOR: weak shadow and contact under the lamp in the portraits
* **Where:** `beauty_2_corner`, both boots (590, 940 and 715, 945); `beauty_1_lamp` (640, 940); `sets`, top row, first panel (210, 390).
* **What is wrong:** she is lit strongly from one side, but on the stones there is only a soft dark patch around the feet, no shadow with her shape. In
  `game_lamp` the long shadow (1050, 680) is there and ties her to the ground at once.
* **Fix:** let the lamp's shadow show in the portraits as it does in `game_lamp`, and keep a narrow, darker contact line under the soles.

### 6. MINOR: in the game picture the stones are brighter than the hero
* **Where:** `game_lamp`, highlights (830, 700) beside her dark coat and turned-away face (965, 540); `game_far`, highlights (560, 800).
* **What is wrong:** collar and arm keep her readable, but the largest bright area is the wet ground, and the eye goes there first. Coat, skirt and boots run
  together into one brown-black shape.
* **Fix:** take the peak off the wet highlights within a few metres of the lamp and give the coat's shoulder and hem a little more edge light.

### 7. MINOR: the roll loses the figure for a moment
* **Where:** `play_roll`, second row, panels 2 to 4: a dark bundle (680, 680), then a gray shape lying across the back of her head (1630, 550).
* **What is wrong:** the board of the collar seems to cover or touch the head as she comes up. Blur hides most of it.
* **Fix:** check this moment as a still without blur and turn the boards a little away from the head there.

### 8. MINOR: stencils that read as wrong letters
* **Where:** `game_lamp`, crates (1080, 220 and 150, 815); `actions`, crate in every panel (300, 60); `beauty_4_cast` (590, 855).
* **What is wrong:** SALT FISH and COFFIN & SONS read as "8OLT FI6H" and "GOFFIN & 8ONS". Beside a clean sign on the wall this looks like garbled lettering.
* **Fix:** narrower bridges in S, A, C and H, placed as a stencil cutter would place them.

## Automatic fails of the brief

* **Floating, unconnected, going through something:** no certain case. Straps, chain, book and collar are fastened. One moment to check: `play_roll`, row 2, panel 4.
* **Primitive shapes, plastic-looking surfaces:** yes, for the skin under the lamp: `beauty_4_cast` (720, 340), `beauty_2_corner` (650, 225). No primitive shapes.
* **Bad anatomy:** no. Hands have proper fingers, collarbones and neck tendons are there, the eyes are alive in `faces`. The long arm is intended.
* **Perfect symmetry:** no. Face, collar, coat and wear differ from side to side.
* **Detail spread evenly:** no. The arm is first, head and collar second, the coat stays calm.
* **Things without a reason:** no.
* **Stretched textures, visible seams, blurry next to sharp:** no stretching or open seams. The broad hair strokes beside the detailed skin in `beauty_6_bust` come close, see fault 1.
* **Collapsing joints:** no. The left sleeve is full at the elbow in `beauty_4_cast` (1150, 620), but it reads as a coat that is too big.
* **Reminds of an existing game character:** no. The long coat is common property of the genre; book collar and arm make her somebody else.

**Who or what made this?** "Who", for the figure, the clothes and the yard. "What", for the hair in the near pictures and the face in `beauty_4_cast`.

## Keep at all costs

* The outline: torn covers behind the head, the pale arm held away, the hem running to a point. It works in every direction of `turn`.
* The face in `faces` and in the shade panel of `lights`: uneven eyes, bent nose, tired folds.
* `beauty_8_masts`: the best picture, with cold light, masts, wet stones and one small loud colour. `beauty_3_back` is close behind.
* The Hue, small and inside the holes only.
* Leather, wool, brass and paper in `close`, and the clothes in every mix of `sets`.
* The yard: right sizes, a trade, a name on the wall.

Count: 0 blocker, 2 major, 6 minor.

ABOVE MINOR: yes
