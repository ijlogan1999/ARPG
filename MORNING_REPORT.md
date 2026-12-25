# Morning report

**2026-12-25, 4:20 AM New York.** The art direction is locked and the Occult Scholar is finished by your rule: model, textures, skeleton, seven animations and a
small Unity scene in which you can steer her have each passed a fresh reviewer with nothing above "minor". Finished does not mean faultless: the last review
still lists ten minor faults, and the weak points below are real.

## Look at this first

1. **Unity:** open `Assets/Scenes/HeroStage.unity` and press Play. WASD walks, Shift runs, Space rolls, left mouse casts, right mouse strikes with the
   chained book, C brings the camera close, 1 to 5 take single pieces off and on, 0 leaves her in shirt and trousers, 9 gives her everything back, H lists all keys.
2. **Films and pictures:** `renders/gameplay.mp4`, two turntables, eight portraits, close-ups, game camera.
3. **Blender:** `hero/occult_scholar.blend`, with the moving coat, all clips and three lighter versions of each piece. The game file is `hero/occult_scholar_hero.fbx`.

## Where each step stands

| | Reviews | Last result |
|---|---|---|
| Art bible, twelve silhouettes, three designs, turnaround, three sanity stages, Gunfighter and Zealot sheets | seen by the art director only | |
| 3 Blockout | 10 | nothing above minor |
| 4 Fine model, game mesh, bakes (about 110,000 triangles with everything on, a tenth over your 100,000; the hair took the rest) | 7 | nothing above minor |
| 5 Textures, 7 sheets at 4K | 5 | nothing above minor |
| 6 Skeleton, 130 bones, Unity Humanoid | 3 | nothing above minor |
| 7 Animation, seven clips | 3 | nothing above minor |
| 8 Unity scene and pictures | 33 | nothing above minor (ten minor) |

**Your two changes:** everything worn is an item over a complete body (17 pieces, two full sets, any mix works), and the player chooses the body, not the class.

## Still weak, and why

* **Her hair from close by** is the weakest part. It alone kept the last nine reviews before this one from passing. It has a parting with scalp now and follows the skull, but the reviewer
  who passed it still finds the fringe slightly like a hairpiece, and it looks lighter from behind than from the front.
* **Her boots hold the wet ground weakly** in some pictures, and the spell's glow is a flat green patch from the game camera.
* **The coat hangs on 38 swinging bones, not on a cloth simulation.** It gives way to legs, floor and book and is cheap, but folds that are painted on stay where they are.
* **She cannot talk yet.** Blinking, gaze and an opening mouth work; there are no mouth shapes for speech and no other expressions.
* **Clothes fit this one body.** The skeleton is ready for other heights and builds, but no second body exists, so that is not proven.
* **The scene is heavy for its size:** 59 pictures a second at 1080p on your card; more than a quarter of that is the mirror in the puddles. It is a test yard, not a level.
* **Two sanity stages are drawings** with a plan, as you asked, not models.
* **Small faults are left** and listed at the end of each review in `reviews/`.

## What I would do next

1. Put her into the real game in place of the stand-in figure, with the real controls.
2. Build a second body with another height, build and gait, and dress it in the same items. That proves your idea.
3. Then the two lost stages of sanity on this body.

## Questions for you

1. How many bodies should the player choose from?
2. Is a mark like the changed right arm there from the start, or does it come during the game? It is a separate piece, so both work.
3. Please delete `C:\hero` by hand: 76 test pictures, written there by my mistake. I may not remove folders at the top of the drive.
