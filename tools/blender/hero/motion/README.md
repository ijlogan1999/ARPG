# Movement clips of the Occult Scholar

Seven clips on the hero's skeleton (`hero/work/rig/skeleton.json`): idle, idle_restless, walk, run, roll, cast, strike.
Three start from motion capture, idle uses a little of it, three are key poses made by hand in code.

## Make them again

Python 3.12 with numpy, Blender 5.3 and ffmpeg for the pictures. Nothing else is needed; `-I` keeps Python from loading foreign modules.

```
cd tools/blender/hero/motion
python -I clips.py                    all seven clips, about 10 seconds (or: python -I clips.py walk run)
python -I check.py                    the numbers: sliding, soles, joint speeds, elbows, knees, wrists, touching (coat, covers, book, legs), loop seam
python -I clip.py                     table of the clips and a test of load()
python -I look.py walk                three contact sheets: front, side, game camera
python -I look.py walk film           the same as mp4
python -I look.py walk "sheet:front:0-15:8:360:1.0:mytag"     any frames, any view (see view.py)
```

In the roll `left hand in skirt` means nothing: the test skirt is a stiff cone and she is curled up there.

Pictures go to `hero/work/anim/look/`. `COAT=1` before `look.py` adds the finished coat (stiff, only to see where hands go), `NOPROPS=1` leaves book and covers away.

The capture files are read from `hero/work/anim/mocap/` (or from the folder in `HERO_MOCAP`). `hero/work/` is not in the repository. To fetch them again:
`cmu/07_08.bvh`, `cmu/16_45.bvh`, `cmu/128_11.bvh` from `raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/<subject, three digits>/<name>.bvh`;
`style100/Neutral_ID.bvh` and `style100/Frame_Cuts.csv` out of `100STYLE.zip` (zenodo.org/records/8127870).

## Use them

```python
import clip                      # needs only numpy, works inside Blender too
w = clip.load("walk")            # w.fps, w.n, w.seconds, w.loop, w.events, w.travel (way of one round)
p = w.at(0.40)                   # any time in seconds; a loop goes on and keeps travelling, a one-shot stops at its ends
p.R[i], p.P[i] + p.root          # rotation of bone i against the rest pose, place of its joint; names in clip.NAMES
```

`hero/work/anim/<clip>.npz`: `fps`, `bones`, `R` (frames, bones, 3, 3; world rotation against the rest frame), `hips` (in place), `root` (travel on the ground, forward is -Y), `loop`, `contact` (left heel, left ball, right heel, right ball), `events` (JSON, seconds).

* A loop's last frame leads into its first one: one round lasts n / fps, not (n - 1) / fps.
* The travel is even in walk and run, but **not in roll and strike**: play the `root` curve, a constant speed makes the feet slide.
* `strike.npz` also has `folio_R` and `folio_P`: the book's rotation and the place of its middle, in place like `hips`. In the rest pose the middle is (.226, 0, .868). In all other clips the book hangs on the hips.
* `LowerArm_Twist` carries half of the hand's twist.
* idle_restless, cast and strike begin and end exactly in frame 0 of idle; roll ends a little lower, with the feet where idle has them.
* Best places to enter a loop with a cross-fade of .15 to .2 s: walk at .33 s, run at .20 s (from idle and from roll). Best places to leave it for idle: walk at .33 s, run at .20 s.
* There is no starting or stopping step. A plain fade from standing into walk drags one foot by about .4 m, into run by about .45 m: the game needs foot IK there, or a step of its own. Roll into idle is clean (under 1 mm per frame).
* Walk and run mixed by phase put the soles up to 24 mm into the ground halfway, so go through the mix quickly or correct the feet.
* On the stored frames no sole is more than 1 mm under the ground. Between them, at a higher frame rate, it dips up to 6 mm in the run and 7 mm in the roll, for about a hundredth of a second.

## Sources

| Clip | Source |
|---|---|
| idle | hand-made; the small sway is 100STYLE `Neutral_ID`, damped |
| idle_restless | hand-made |
| walk | CMU 07_08 (slow walk, long stride), both halves made even |
| run | CMU 16_45 (run), both halves made even |
| roll | CMU 128_11 (roll), mirrored, so that she goes over the left shoulder |
| cast | hand-made |
| strike | hand-made |

100STYLE: Ian Mason, Sebastian Starke, Taku Komura, CC BY 4.0, must be credited.
CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu, free for use in products; the BVH files come from github.com/una-dinosauria/cmu-mocap. The captures themselves are not to be passed on as captures.

## Decisions by hand

All clips
* Limb directions are taken over, not joint angles, because the captured skeletons have other rest poses.
* The capture is scaled by leg length, so her long legs keep the person's way of moving, not his size.
* Planted feet stand on the real sole mesh and roll over heel, ball and toe, so nothing slides.
* The left hand lies over the upper front corner of the finished book: it keeps five kilos quiet and the wrist stays nearly straight.
* The right arm hangs 15 cm further out than it would by itself, palm turned away, fingers half open, and follows the body late on a spring.
* The eyes go first, the head after them, the trunk last.
* Curves are made at 120 Hz and thinned out to 30, so that fast moves have true in-between places.

idle
* The captured sway is cut down to 7 mm and about 1 degree, more looked like a boat.
* Two breaths in 7.2 s, the second deeper and later, so that the loop is not noticed.
* Three small jumps of the eyes; the head follows by 2 to 3 degrees.

idle_restless
* The look over the left shoulder takes .2 s: faster than anybody turns who only wants to see something.
* The trunk turns with the head by 23 degrees, otherwise the neck would do it alone and the game camera would not see it.
* The fingers close one after the other .15 s apart, twice; the second time the grip stops them.
* The left hand closes 7 cm above the wrist joint, on the forearm, and the arm goes back with it, not after it.
* The grip is fitted to the skin of the arm: fingers and thumb lie on it, a few points go in by up to 5 mm while it holds and up to 10 mm for a frame while it closes. The first one had the little finger going through the arm.
* The elbow of the gripping arm looks forward, otherwise it goes into the ribs. The price is a wrist bent by 56 degrees.
* On its way home the hand goes round in front of the coat and comes down on the book from above, so that it does not cut through the cloth.
* The right shoulder goes forward instead of up while she looks round: lifted, it touched the book cover above it.

walk
* 1.36 m per stride in 31 frames, 1.32 m/s.
* The captured bounce is replaced by a plain wave of 3.3 cm, lowest just after the heel comes down: a full glass.
* The hips are 3 cm lower than standing, the price for long steps with planted feet and a level head. A stride of 1.45 m was tried: it needed knees bent by 30 degrees and looked like creeping, now they stand at about 20.
* 30 % of the difference between left and right step is kept, all of it looked like a limp, none like a machine.

run
* 2.80 m per stride in 20 frames, 4.20 m/s.
* Heels kept low and trunk only 6 to 7 degrees forward, the runner of the capture is a young athlete.
* The trailing leg bends along a drawn curve, the captured one snapped on her longer legs.
* The swinging foot is carried 7 cm higher while it passes the other one, before that it skimmed the floor.
* The left hand makes 1 cm of room on the book while the left thigh comes up, before that a fingertip went into the leg.

roll
* She goes down in .4 s and comes up in .5 s.
* The right arm is hand-made and stays in front of the chest, at least 3.5 cm off the ground, the hand 16 cm. Its elbow turns out while the right knee comes past.
* At the start the left hand goes up and over the lifted thigh, the straight way from the book went through it.
* While she is on her back the body is laid on the ground frame by frame; before and after that the hips move in one swing.
* The right knee is led round the outside when she gets up, a plain blend flipped it over.
* The end is a slight crouch with the feet at the places of idle, so that a cross-fade does not slide.
* The open book covers on her back go into the ground in frames 9 to 13, 16 cm at the deepest. Without that her back would have to hover; the game can fold them for the roll.

cast
* The elbow goes up first; two short strokes across, one long stroke down, `release` at .95 s.
* The short strokes come from the forearm and the elbow stays almost where it is, before that it was thrown about with the hand.
* The last stroke also goes away from her, straight down it could not be read from the game camera.
* Weight back while she writes, forward with the last stroke.
* The left hand leaves the book for balance and is back on it when the weight comes forward.

strike
* The hand grips the chain by .19 s, then hips (.35 s), trunk (.48 s), hand (.50 s) and book (`hit`, .55 s) one after the other.
* The way of the chain is drawn, not simulated: a free pendulum hit her legs or missed the height of the waist.
* The weight pulls her .34 m forward; the right foot opens the way, the left one is pulled after.
* On the way home the book goes out round the leg and gets slower and slower; the hand opens and closes in on it in one curve, without a corner, until it lies on the book again.
* She ends in the idle pose at the new place, so the game has to keep the travel.
* The strap stays on the belt; only the book flies.

## Files

`clips.py` the seven clips; `gait.py` strides, planted feet, steps; `body.py` torso, arms, hands, fingers, contact with coat and book; `source.py` and `bvh.py` capture files; `core.py` skeleton, rotations, curves; `check.py` numbers; `clip.py` loader; `look.py` and `view.py` pictures.
