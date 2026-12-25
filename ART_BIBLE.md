# Art bible: Project Drowned Star

This file decides how everything in the game looks. Names, story, engine and folders come from `design/CANON.md`. Where the older
`design/art/ART_DIRECTION.md` says something different about looks, this file wins; its technical parts (light units, file names,
bone names, budgets per zone) still apply.

## 1. The one question

Look at a finished picture and ask what a stranger would say.

* "**Who** made this?" Good. Somebody chose that hem.
* "**What** made this?" Start again. Nobody chose anything.

Every shape in the game answers a second question: **what did it cost, and who paid?** In this world magic is never free, and the
bill is always visible.

## 2. Pillars

1. **Designed silhouettes.** A figure works as solid black first. Slightly heroic, slightly wrong. If two characters can be mixed
   up in black, one of them is redesigned.
2. **Costume as biography.** Everything worn was bought, issued, stolen, repaired or inherited, and you can say when. An item
   without an answer comes off.
3. **The exchange.** Nothing from Outside is a gift. Where a person gained something, something of theirs is missing, and the hole
   is in plain sight. This is the idea that ties every player character together.
4. **Oppressive industry.** Canneries, gasworks, foundries, church iron, wet brick. Machines built like altars, altars built like
   machines. Iron is always too heavy for its job.
5. **Murk with one colour that lies.** The whole world lives between tar and bone. One colour does not belong, and it is not
   willing to say which colour it is.
6. **Realistic surfaces on designed forms.** The wool is real wool, the leather is real leather. The coat they are cut into was
   drawn by somebody with an opinion.

![Palette](concepts/00_palette.png)

## 3. Shape language

**Long verticals, sharp tapers.** Weight sits at the shoulders and at the hem, never at the waist.

| Rule | Number |
|---|---|
| Height of a player character | every body its own, in shoes and in its stance: 1.88 m, 1.83 m and 1.64 m for the three drawn so far |
| Shoulders to waist, dressed | at least 1.7 : 1 |
| A hem is a blade | it runs at 20 to 45 degrees and ends in a point; a level hem means a uniform, a servant or a corpse |
| Big, medium, small shapes | about 70 : 25 : 5 of the surface |
| Calm area | at least half the figure carries nothing smaller than a hand |
| Focal points | one first read, one second read, nothing else competes |
| One side is heavier | always, and the figure stands as if it knows |
| Straight lines | allowed on anything made by a machine or a carpenter; never on cloth or skin |

**Symmetry is a lie people tell with uniforms.** Faces, clothes, wear and repairs are never mirrored.

**How it is drawn from above.** The game camera looks down at 50 degrees and shows a figure about 150 pixels tall. From there a
player sees, in this order: head and collar, shoulders, hands, hem. The body decides shoulders, stance and hands. What is worn decides
head, collar and hem, and may change with every item. So a body has to be readable from its shoulders, its stance and its hands alone, in any class and any gear.

## 4. Colour

| Name | Hex | Where | Share of a figure |
|---|---|---|---|
| Tar black | `#1E1F21` | dyed wool, iron, wet hair | 35 to 50 % |
| Wet slate | `#3A4147` | trousers, roofs, sea, stone | 10 to 20 % |
| Tobacco brown | `#4A382A` | waistcoats, straps, timber, old blood | 10 to 20 % |
| Bone | `#B9AD92` | linen, paper, vellum, skin in cold light | 5 to 15 % |
| Oxidised brass | `#8A7440`, green in the creases `#4F6B5C` | buckles, studs, fittings | under 3 % |
| Oxblood calf | `#4A261C` | book leather only | under 5 % |
| **The Hue** | from `#B8FF2E` to `#E040FF` | only where Outside has touched | under 1 % of a figure, under 3 % of a picture |

No albedo darker than `#1C1C1C` or brighter than `#D8CDB4`. "Black" clothes are dark grey clothes that are wet.

**The Hue.**
* Seen straight on it is sick green. Seen at a grazing angle it is magenta. It never rests between them on a flat surface; it
  slides as you walk around it.
* It is always *inside* something: under skin, in a crack, behind a stitch. It is never painted on, never a glowing outline, never
  a rune floating in the air.
* The light it throws has the wrong colour, violet `#7B3CFF`, and it is weak. It cannot light a room.
* It ignores fog and dirt. Everything else in the picture gets duller with distance; the Hue does not.
* If a picture works without it, take it out.

## 5. Materials

Each material has a story of use. Wear appears where hands, straps, weather and furniture touch, and nowhere else.

| Material | Look | Roughness | Wears by |
|---|---|---|---|
| Greatcoat wool (melton) | dense, matt, short nap; soaks water from the hem upward | 0.80 to 0.95, wet 0.45 | nap rubbed flat and shiny at elbows, cuffs, seat, under straps |
| Dye | home-dyed black over olive; uneven, olive shows at seams, under flaps, in folds | as the cloth | fades on shoulders first |
| Linen | thin, yellowed, soft creases that stay | 0.70 to 0.85 | grey at collar and cuff |
| Strap leather | hard, cracked across the bend, dark at the holes | 0.35 to 0.60 | pale edges, buckle scars |
| Book calf | thin, scuffed to red suede at corners, traces of gold | 0.40 to 0.65 | corners bump and open like cardboard |
| Brass | brown, bright only where a thumb goes every day | 0.25 to 0.55 | green in the creases |
| Iron | brown-black, pitted, oiled by somebody who cares | 0.45 to 0.75 | orange only where it is wet daily |
| Skin | pores, veins, uneven redness, dry lips, wet eyes | 0.35 to 0.60, varied | |
| Vellum skin | translucent, faint follicle dots, yellowing to the edges, no redness | 0.30 to 0.45 | cockles near heat, tears along the grain |

* Seams, hems and stitches are real: cloth has thickness, a turned edge and a lining.
* Two different materials never meet without a reason that holds them together: a stitch, a rivet, a buckle, a knot.
* Hand repairs are visible and slightly wrong. The person who did them was good with books, not with coats.

## 6. Light

* The base is overcast or night: soft, cold, from above. One warm lamp gives the shape. The Hue is third and smallest.
* Lamps are safety. A figure turns its human side to the lamp and its changed side to the dark.
* Side light from low and behind. Never flat light from the camera.
* Wet ground carries the reflections; that is where the picture gets its brightness, not from the sky.
* The darkest third of the picture still has shapes in it.
* No light without a source you could switch off, blow out or bury.

**The same rules as numbers.** They come from the hero's test yard in Unity (`Assets/Scenes/HeroStage.unity`) and are a starting point for every
outdoor scene at night:

* Fixed exposure of 1.85 EV, so that a dark place stays dark. ACES, saturation -14, white balance -10 / -1, vignette 0.25, grain 0.15, bloom 0.15.
* The night comes from above and slightly from behind: 13 lux, 5600 K. One gas lamp: 6000 lm, 4200 K, tobacco and not orange. The two are close
  enough in colour that a black coat stays black on both sides. The lamp has a tin back: it lights people, not the wall it hangs on. The lit wall
  and the lit stones give a little back (380 and 260 lm, 3700 K).
* Whoever matters stands with the lamp before or beside them. Cover up the wall in a picture: if you can still tell where the lamp hangs, the light is right.
* Fog that lets you see about 34 m, up to 9 m high. The sky behind a figure is never the lightest thing in the picture.
* A cold edge light stands behind the player's figure as the camera sees it, and takes the lamp's colour near a lamp. Without it a black coat sinks
  into the wet stones. It fades when the camera comes close.
* A close camera under the lamp gets up to one stop darker, as an eye would. The game's camera never does.
* Water is clear and shows what lies under it, mirrors about a tenth of what stands above it, softly and broken by ripples, and its line follows the stones.
  No puddle in the light of a lamp: from the game's camera it mirrors the dark wall and becomes a stain.

## 7. Horror

1. **Specific beats much.** A wedding ring sunk into swollen flesh is worth more than a bucket of blood.
2. **Corruption follows anatomy.** Gills open where the neck allows them. An extra joint has muscles that pull it. Ask a doctor,
   then ask a tailor how the person dresses around it.
3. **It is somebody's.** Every change happened to a person who hides it, treats it or has got used to it: a bandage, a longer
   sleeve, a cushion on the chair.
4. **Restraint first.** One wrong thing per figure while the player is calm. The second one appears later and means something.
5. **Pain has a history.** Old wounds are healed badly, new ones are dressed. Fresh blood means something happened in the last hour.
6. **It is never decoration.** No tentacle, eye or tooth as an ornament.

## 8. Sanity on the body

Sanity is read from posture and outline first, from skin second. From the game camera a player must know the stage without an icon.

| Stage | One phrase | Outline from above | Body | Colour |
|---|---|---|---|---|
| Lucid | the closed book | narrow, upright, weight on one side | holds the change away from herself, controls it | a few points of the Hue |
| Fraying | the binding comes loose | tilted, straps hang, edges open | the changed part leads, the person follows | a line of it |
| Lost | the open book | wide, spread, off the ground at the heels | the changed part carries the person | surfaces of it, still under 5 % |

The stages are built from the same model: a second set of shapes on the same mesh, a second set of masks on the same textures, and
different idle and walk clips. Nothing pops in.

**Sanity belongs to the body, not to the outfit.** Posture, gait, hands, skin, hair and eyes carry the three stages, so they read in any
gear. Clothes only answer: straps slip, edges open, what grows out of her comes out between the buttons of whatever she has on. The
sheet below shows the stages in her own coat.

![Three stages of sanity](concepts/07_sanity_stages.png)

All three stages can be told apart in the small game camera pictures: upright, tilted, spread. The build plan for the later two is on
the sheet.

## 9. Bodies, classes and gear

**The player chooses a body at the start and keeps it for the whole game.** Its height, its build and the way it moves never change.
A class does not decide any of that: every body can grow into every class. **Everything worn is an item**, fits every body, and shows.
What the game does to a person may mark the body, but on the same bones and with the same walk. (Ian's decision of 23 December 2026. It
replaces the earlier rule that a class is a body.)

So the bodies must still be told apart when all of them wear the same plain shirt and trousers, or the same coat. Three are drawn so
far. They were made for the first three classes and carry their old names only until they get their own:

| The body | The narrow one (Occult Scholar) | The wedge (Gunfighter) | The block (Zealot) |
|---|---|---|---|
| Height, build | 1.83 m and the narrowest: long bones, long neck, no spare flesh | 1.88 m, the tallest, a wedge: wide flat shoulders, no hips, long legs | 1.64 m as he stands and by far the widest: barrel chest, thick neck, forearms like a docker |
| Outline from above | a thin upright stroke, one arm away from it | a triangle standing on its point, turned to one side | a block |
| Stands like | straight spine, head pushed forward, right arm carried away from her like something wet | weight on one leg, one hip out, chin down, gun hand loose and low | feet wide, knees bent, chest over the toes, hands half closed |
| Moves like | someone carrying a full glass: long even steps, the head stays level, the right arm does not swing | someone who counts exits: the hips lead, the shoulders roll, light feet, the head turns first | someone walking into the sea: short heavy steps, the whole block sways, the entire foot lands at once |
| The mark it is drawn with | skin turned to vellum, three holes in the right forearm | steel cut out of his flank, the wound never closed; half the face burned | slits at the side of the neck |
| Where the Hue lives | behind the holes in the forearm | in the wound | in the slits, seen when he breathes |

![Three bodies in the same clothes](concepts/10_class_bodies.png)

Not decided yet: how many bodies there will be, and whether a mark like the changed arm is there from the start or comes later. Until
then every mark is built as its own piece, so that the same body can be shown with it and without it.

### Gear

Every item is its own model on the shared skeleton, for the slots in the canon: head, body, hands, feet, belt, main hand, off hand.
Amulets, rings and charms are too small to read from the game camera and are shown in close-ups only.

* **Under everything** there is a complete body in a plain shirt and plain trousers. Taking an item off never leaves a hole.
* **One item, every fit.** An item is cut once and fitted to each body, the way a tailor would do it. It keeps its design; the body
  changes how it hangs.
* **An item brings its own weight.** Coat tails, chains and a hanging book have their own bones, which arrive with the item.
* **An item may hide what it covers** (a boot hides the foot, a tall boot takes in the trouser leg), never the mark of the body:
  the right forearm of the narrow one, the flank of the wedge, the neck of the block. On the narrow body every right sleeve therefore
  ends above the elbow, whatever is worn.
* **Every item obeys this bible**: a reason, an owner before you, one heavy side, a hem like a blade if it has one.

### Example outfits

These two sheets show two classes in one possible outfit each, on one of the bodies above. Body and outfit are separate choices.

![Gunfighter](concepts/08_gunfighter.png)

![Brawler / Zealot](concepts/09_zealot.png)

Both exist as sheets only. When the bodies are built, the table above is the brief for them, and these sheets are the brief for the clothes.

## 10. The Occult Scholar

*She has bound herself like a book, to keep what she read from getting out.*

![Twelve silhouettes](concepts/01_silhouettes.png)

Twelve outlines were tried. Three went to full design: [Bound](concepts/02_design_bound.png), [Slung](concepts/03_design_slung.png)
and [Gown](concepts/04_design_gown.png). Bound won, because it is the only one whose outline tells what happened without any colour.

![Turnaround](concepts/05_turnaround.png)

**Who.** Fifty-two. Lecturer in comparative antiquities until the university asked her to leave, then a dealer in rare books. Polite
for thirty years. She read the folio to the end, because she always reads to the end. She has not slept through a night since 1925.

**The exchange.** She cut the covers off the folio, because a book without covers cannot be closed and a thing that cannot be closed
cannot be opened either. That was her theory. The covers stand round her head now, spine at the nape. The folio was cold without
them, so it wears the sleeve she cut from her own coat. Both of them are worse off.

**Her body** is one of the bodies a player can choose: 1.83 m as she stands, gaunt, long forearms, long neck, the right arm changed from above the elbow down, the face
below. That stays, whatever she puts on.

**Her own things, and why.** This is her signature set, not her skin. Each block is an item for one slot: the coat with collar and
waistcoat (body), the glove (hands), the boots (feet), belt and cross strap (belt), the folio on its chain (off hand).

| Item | Where it is from | What it shows |
|---|---|---|
| Greatcoat | her brother's, US Army 1918, issued at Camp Devens where influenza killed him in the same month | too wide in the shoulder, dyed black in a bathtub; olive at the seams, inside, and in the turned-back cuff |
| Shoulder straps, pocket flaps, two rows of brass buttons | came with the coat | it was a uniform once. The right strap holds the cross strap in place. One button of the second row is missing: it is sewn lower down now and holds the front corner of the hem, which is folded back so that she can climb stairs. The lapels are broad and pressed flat, and end at the neck in one straight cut, where the old collar was taken off |
| Right sleeve and right front | cut off with bookbinder's shears, in short bites: the sleeve at the shoulder, the front level at the hip | the arm no longer bears cloth and the leg needs room. What is left of the right half hangs behind the leg: it swings out a hand's breadth past it, shows the olive lining, and runs in one cut from there down to a point |
| Skirt | an army greatcoat has cloth to spare: pleats sewn down under the belt, a vent from mid-thigh | it lies smoothly over the seat, falls outwards in a straight line and stands in two deep folds on her left; at the hem it is as wide as her shoulders. The left half laps a hand's breadth over the right one, so from behind it can never be mistaken for trousers |
| Lead in the left hem | type from the university press | the long side stays down in wind, and the folds stay deep |
| Back seam | opened over a strip of the olive lining and held by five bands, cut from the book's own spine and sewn on with bookbinder's thread | the coat was cut for a man; she took it in the way a spine is built |
| Collar | the folio's own covers: calf over oak board, combed paper inside, a middle grey of buff, slate and oxblood: from the front it has to stand off from her hair, or head and covers run together to a three-cornered hat, but it must never compete with the pale arm, brass on the corners. Sawn off at the foot, they stand behind her nape and lean outwards like an open book, up to the ear, so head and covers stay two shapes from the game camera. The torn spine with two raised bands hangs on the right board | whip-stitched to the old coat collar, which lies folded and sewn flat on the back and runs out on the shoulders, still olive where it was folded under in the dye bath; left board nearly whole, right one broken off on the side of the spine when she fell on it: one steep edge with short fibres, no spikes; the paper is torn back from the break. The running stitches leave a slot for the cross strap, tacked at both ends |
| Stubs behind the neck, a pale bar between the covers | what stays in a binding when the pages are cut out | she did it herself, and in a hurry |
| Belt and cross strap | an officer's, pawn shop, never asked whose | carries the book, holds up the shoulder that has no sleeve |
| Waistcoat, tobacco wool | her own, from the good years | its edge stands a finger's width off the shirt: she has lost eleven kilos |
| Shirt, linen, collar open | her own, turned once; the same shirt in every look | right sleeve rolled above the elbow and held by a brass garter, left cuff buttoned |
| Trousers, slate | her own, two pleats a side | tucked into the tall boots; in low shoes they fall to the instep |
| Grey glove, left hand | handling glove from the reading room, a size too big, empty at the fingertips | the right one does not fit any more |
| Tall boots, laced crosswise over a toecap | her own, resoled twice, folded at the ankle by years of walking | one lace is binder's cord |
| The folio | carried as a girdle book, the way monks carried theirs: wrapped in her sleeve, gathered, whipped with cord, hung in a leather frog on the belt. It lies against the thigh and dents the coat | the empty cuff hangs over the strap and still has its two buttons; the fore edge is swollen with damp, slips mark the places she must not read again |
| Chain | a reading room chain, cut from the desk | the book is not chained so that nobody steals it |

**The same woman in her starting gear.** What she wore when she still taught, and what a new Scholar wears in the game. It has none
of the coat's shapes, and she is still recognizable: height, neck, arm, face.

| Item | Where it is from | What it shows |
|---|---|---|
| Tweed jacket (body) | cut for a taller man and bought in 1911, because it was half the price | shoulders sink a little, one tuck at the back takes it in, the left sleeve is turned back once and shows its lining, leather on the left elbow from twenty years of lecterns. She unpicked the right sleeve above the elbow, neatly, along the thread: then she still believed it would be sewn on again |
| One brass button among horn ones | from her brother's coat | she carried it before she wore the coat |
| Knitted tie | the reading room asked for one | pulled loose and never tied again |
| Oxfords (feet) | resoled twice | the left lace is binder's cord |
| Satchel (belt) | canvas and calf, twelve years of lecture notes | hangs on the right, under the arm that changed, so that nobody asks to see it |

**First read: the right forearm.** From two fingers above the elbow down, her skin has turned to vellum: thin, translucent, ruled
with faint lines, pricked along both edges by a scribe who was not there. Three holes have opened the way holes open in stretched
parchment, oval, with thick rims. She has stitched the edges so they do not run. Behind them are tendons, and behind the tendons is
the Hue. The nail and tip of the index finger have split like the nib of a pen, and the fingertips are black with ink that does not
wash off. That arm has grown: it is three centimetres longer than the other.

**Second read: the face.** Long, bony, no longer kind. The nose was broken on the ninth of August and she set it herself, to the
left. The right eyelid hangs and the right pupil is small, because the same nerve runs up from that arm. The mouth is uneven: one
half still says "please". Grown-out cropped hair, cut by herself without a mirror, dark, with single grey strands and a little grey at the temples. In her own set she wears no
hat, because the covers already frame the head.

![Details](concepts/06_details.png)

**How she stands.** Straight, because the book pulls her to the left and she does not allow it. The right arm is held away from the
coat, like a surgeon who has washed.

## 11. Never do this

* No belt, pouch, strap, buckle, chain, rune, skull, spike or tentacle without a job.
* No body that can only be told by its clothes.
* No perfect symmetry. No mirrored textures on faces, coats or wear.
* No detail spread evenly. Noise is not richness.
* No generic handsome face. No face without a history.
* No glow outlines, floating runes, magic circles or coloured smoke.
* No purple night, no orange-and-teal. The world is slate and tobacco.
* No clean metal, no plastic shine, no leather that never bent.
* No cloth without thickness, no hem without a turn, no strap that ends in nothing.
* No armour on people who would be arrested for wearing it.
* No tricorn, no short shoulder cape, no top hat with goggles, no plague mask. Other games own those pictures.
* Nothing taken from *Blood Omen 2* or any other game: no character, costume, symbol or name. We share a love of long coats and heavy
  shoulders, not a wardrobe.
* No monster that is only wet.
* No gore as a substitute for an idea.

## 12. How a picture gets approved

1. Black: is it still somebody?
2. Game camera, 150 pixels tall: which body, what is it wearing, which way is it facing, where are the hands? For a new body: ask it
   again with all bodies in the same clothes.
3. Grey clay: do the big shapes work without any texture?
4. Close: face, both hands, boots, collar, every place two materials meet.
5. Ask for the reason of three random details. One missing answer sends it back.
