# Known problems

## Not finished
- All art, animation and sound is made with code or simple Blender scripts and stands in for final work. There are no recorded voices.
- No person has listened to the sounds yet. Volumes and some sounds may be wrong.
- The planned fonts are not in; the text uses Unity's default font.
- Rare and unique monsters only differ by a coloured edge and their size. They have no models of their own.
- The visitors in the restored museum only stand and look. There are two different bodies for all of them.
- Ctrl+H cannot be changed in Settings.

## Balance
- The ruined museum may be too easy or too short for a person: a bot with only the first weapon never died in 9 rounds and needed
  3.4 to 4.1 minutes without looking around. The plan was 5 to 7 minutes for a person.
- On the way through the Star-Cistern a test bot died about twice per run with the Zealot and once with the others. This was
  measured before the bot learned to step aside from bolts and before Hearers became weaker, so it is probably better now.
- The test bot won 35 of 36 boss fights. The last boss was made much easier so that every class can win. He may now be too easy
  for a person, and the Zealot beats him about a minute faster than the others.
- The Lantern-Deacon takes 70 to 160 seconds. The plan was 45 to 75.
- The numbers come from a bot, which plays worse than a person in some ways and better in others.

## Technical
- Measured on one PC only (RTX 4070 Ti SUPER, 1920x1080). Standing still, every area ran at 224 fps or more. Busy fights were
  measured in the Unity editor: 9 to 12 ms per frame. A mid-range PC has not been tried.
- The Windows version was checked by a tour of all areas and by the automated tests in the editor. Nobody has played it from start to
  end yet.
- Windows may warn about an unknown publisher at the first start, because the program is not signed.
