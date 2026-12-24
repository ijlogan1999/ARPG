# Job: the finished hero in the Unity stage: planted feet, right colours, hair and eyes

You built the test scene (`Assets/Scenes/HeroStage.unity`, `stage/README.md`). The real model with all zones, items, textures, LODs and clips is in it since 1:54 AM. The first pictures are in `hero/work/stage/r1/` (list: `hero/work/stage/shots/r1.json`). Look at all of them first. Rules: `C:/Users/ijlog/AppData/Local/Temp/claude/s/358667208288/scratchpad/briefs/common.md`. Art: `ART_BIBLE.md` sections 2, 4, 5, 6, 10.

## What is yours for this job
* `Assets/Scripts/Game/HeroStage/`, `Assets/Scripts/Editor/HeroStage/`, `Assets/Shaders/HeroStage/`, `Assets/Settings/HeroStage/`, `Assets/Scenes/HeroStage.unity`, `Assets/Art/HeroStage/`, `Assets/Art/Characters/occult_scholar_hero/`, `tools/blender/hero/stage/`. The lead does not touch these while you work, and nobody else starts Unity.
* **Do not run `deliver.sh`**: the lead is rebuilding the meshes and textures in `hero/work/` right now, they are half finished at times. Work with the model and textures that are already in `Assets/Art/Characters/occult_scholar_hero/`. Colours that are wrong in the texture itself: measure, write down the wanted value, and tell the lead; do not repaint.
* Scratch: `C:/Users/ijlog/AppData/Local/Temp/claude/s/358667208288/scratchpad/unity2/`. Pictures: `hero/work/stage/r2/` and so on.

## What the lead changed since your last report (compiled and run once: HeroData, HeroSprings, HeroStage, HeroAnimator, first version of HeroFeet; not compiled yet: the rest)
* `HeroData/HeroSprings`: cloth that never lets a leg through (`over`, `Side`).
* `HeroAnimator`: she sets off at phase 0.72, left foot already in the air.
* `HeroFeet.cs` (new): keeps a bearing foot on its spot with a two-bone leg, lowers the hips a little when a leg gets too short, steps of its own. The newest version (not compiled): a foot that is held back more than 20 cm takes a quick step (0.17 s, 6 cm high) instead of dragging; when she stops, a foot in the air goes straight to its place.
* `HeroStage.cs`: wind 0.7/0.35 lowered to 0.24/0.12 m/s in code. The scene still has the old numbers saved until it is rebuilt.
* `HeroMaterials.cs`: HDRP's fabric gives rough cloth only `lerp(1, 0.5, roughness)` of the diffuse light, about 0.6; all cloth therefore gets base colour x 1.6 (`Matte`). Sheen and fuzz of wool, twill and tweed lowered.

## What has to be true at the end, most important first
1. **Feet.** `python C:/Users/ijlog/Documents/ARPG/tools/blender/hero/run/slide.py <csv>` prints how far each foot slides while its toe is on the ground. In `r1/startstop.csv` she slid 49 cm when she stopped from a run and 14 cm when she stopped from a walk. Goal: less than 3 cm in every stand while walking and running straight on, at most 6 cm at start, stop and turns, no jump of a foot faster than about 4 m/s near the ground, knees never locked or snapping. Test: walk start and stop, run start and stop, turn by 90 and 180 degrees while walking, stop right after one step, strike and cast right after a run, roll and stop. Look at close pictures of the legs too (camera orbit, `every` small), not only at numbers: no hopping, no doubled little steps, no foot through the other leg.
2. **Colours.** In the gas light and in the shade: her shirt must read as old bone linen (now it is dark olive green), her coat as black wool that stays cooler and darker than everything leather (now it turns the same red-brown as belt, boots and book covers), trousers slate grey, belt and boots tobacco brown and not red, only the book's leather oxblood, paper edges yellowed bone and not green. Check what comes from the lamp (2650 K, saturation), from ACES, from the fabric shader and from the texture. Compare with the neutral pictures from Blender in `hero/work/t/look_S1.png`, `look_S3.png`, `mix_a.png`. A calm, wet, dark mood stays; no bright day.
3. **She must be found at once from the game camera.** At 1080p and the normal distance her outline has to stand out from the wet stones on the dark side of the yard too: a faint cold rim or the light on the ground behind her, not a glow. The pale arm stays the brightest thing on her, the face comes second.
4. **Hair, eyes, skin.** Hair: nearly black with grey only at the temples and along the parting; now it has light brown and grey stripes, the parting is a bright white line, single cards show as flat ribbons. The outline of cheek and temple shows a dotted pattern (`r1/face.jpg`). Eyes: grey-green and tired, now bright turquoise. Known from before: black gap at the inner corner of the eye from about 45 degrees, dark red patch under both ear lobes.
5. **Wind.** The coat's hem moves a few centimetres in the wind when she stands, no tail flying sideways (`r1/front.jpg`).
6. **Small:** a white triangle lies in the puddle by the iron grate (`r1/game.jpg`, x 655, y 300).

Rebuild with `HeroStageBuild.All`, picture lists with `HeroCapture.Run` as in your README. Open every picture you make. If your notes in `stage/README.md` are no longer right, correct them.

Take at most 45 minutes. Report in at most 300 words: what you changed (files), numbers for the feet before and after, picture files that show each point, colours the lead should repaint (part, now, wanted, as sRGB hex), what is still not right.
