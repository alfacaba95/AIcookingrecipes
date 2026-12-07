---
name: recipe-video
description: Make, review or change a Fit Fork / Tenedor Fit recipe video, or apply the owner's feedback on one. Use whenever the owner comments on a video (timing, a shot, text, structure) or asks for a new recipe video.
---

# Recipe videos

The rules for every video live in `fitfork/video_rules.md`. Claude's planner reads that file for each recipe,
so it is how feedback reaches every future video.

## Making a video
1. `python scripts/make_video.py plans/<slug>.json` (the daily GitHub run does this from the Recipe Queue sheet).
2. Check the images before showing the owner: make a contact sheet of `output/<slug>/images/` and frames from
   `output/<slug>/clips/`. Regenerate any image that breaks the rules (extra objects, burnt food, deformed pieces)
   by deleting the file and re-running: existing files are reused, so only what was deleted is paid for again.
3. Send both videos for review. Never post without the owner's approval.
4. Post through Postiz with `output/<slug>/cover_<lang>.jpg` as the thumbnail on every platform
   (upload it with uploadFromUrlTool, then `{path, thumbnail}` in the attachment; YouTube also takes it in settings).

## Applying the owner's feedback
For every comment, do all three:
1. **Rule:** change `fitfork/video_rules.md` so the rule is general (not just this recipe), and add a dated line
   to its feedback log.
2. **Template:** if it changes timing, layout or a card, change `scripts/make_video.py` or `fitfork/assemble.py`
   so it happens automatically.
3. **This video:** update its plan in `plans/`, delete only the affected images or clips, re-run, check, re-send.

## Cost
About $1.50 to $2 per recipe (both languages): images $0.03 each (about 18), Veo $0.10/s ($0.15/s with sound) only
for cooking, Seedance $0.036/s for mixes and the hero, everything else a photo with zoom. Music is reused per meal
from `brand/music-<meal>.mp3`.
