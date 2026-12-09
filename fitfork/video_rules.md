# Fit Fork / Tenedor Fit video rules

This file is the single source of truth for how every video is made.
`fitfork/plan.py` sends it to Claude each time a recipe is planned, so a change here applies to every future video.
When the owner gives feedback, update the rules here and add a line to the feedback log at the bottom.

## Channels
- Fit Fork (English) and Tenedor Fit (Spanish, neutral Latin American).
- Quick, healthy, high-protein recipes, sometimes from different countries.

## Structure (always the same, in this order)
1. **Hook, 3 s.** The finished dish, the dish name only (e.g. "Harissa Chicken Bowl") and a protein badge.
   No prep time in the hook.
2. **Ingredient card, 5 s.** Flat-lay of the ingredients, the list (8 to 12 short lines), servings, total time,
   and a "Save this" / "Guárdala" button.
3. **Steps, 2 to 5 s each.** Cooking steps, then quick prep of every topping, then a shot of the ready-made toppings.
4. **Plating build, in phases.** Starts from the empty bowl or plate, then: the base (e.g. rice and greens),
   the main protein, all the toppings together, the dressing, then any extra (e.g. a garnish). Smooth cross-fades.
   Sauces and toppings go beside the main element, never on it: an egg yolk or the protein always stays visible.
   Wraps, burritos, tacos and sandwiches build on the open tortilla or bread on a round plate, then a last
   `finish` stage shows it rolled or closed and cut in half, the filling visible: that is the hero.
5. **Recipe recap, 5 s.** Dish name, macros per serving (calories, protein, carbs, fat), servings and total time.
6. **End card, 3.5 s.** Logo, brand name and four call-to-action buttons: Like, Save, Share, Follow
   (ES: Like, Guarda, Comparte, Síguenos), Follow highlighted. Follows, saves and shares are what grow the
   accounts toward monetization.
Target 50 to 60 seconds.

## Shots
- Camera directly overhead on the same rustic, warm, vintage wooden table (weathered honey-brown planks),
  warm daylight from the left, cream stoneware dishes, vintage wooden utensils, a linen napkin.
  Every image is generated from the finished dish as a reference.
- Images have no hands and no text. Animated clips show only hands and forearms, never a face or body:
  frame side views (e.g. the oven) tightly so no person fits in the shot.
- All text is added by our code, never drawn by the AI.
- Every mix (sauce, dressing, marinade, batter, coating) must visibly end FULLY mixed: one even colour,
  no streaks, every piece coated. The plan gives the end state (end_prompt) and the clip is forced to end on it.
- Marinating or coating: about 5 s. Start with the plain raw food and the sauce poured over it, not yet mixed,
  so the viewer sees it go from uncoated to fully coated.
- Any cooking (oven, grill, griddle, pan): ONE clip of the food going into or onto it (e.g. hands in oven mitts
  sliding the pan into the oven, chicken sizzling in the skillet). Never a second clip of the same pan.
  The next shot shows the cooked protein (e.g. a whole cooked piece next to it sliced).
  This is the one shot that may leave the overhead view. Cooked food is evenly golden and caramelized, never burnt.
  Never flip or lift the food in a clip: the AI turns it into a different cut (a flank steak became a ribeye).
  Avoid actions that add new pieces to a pan: the AI duplicates or deforms them. Start the clip with the food
  already on the heat (sizzling, being pressed or slid in), and keep the pan centered and fully in frame.
- Step photos never copy the finished bowl or add extra dishes: only what the step needs, the napkin and utensils.
- Never show cutting cooked meat: show one whole cooked piece next to the cubed pieces.
- Show every topping: for each cut ingredient, a photo of the whole ingredient next to it already cut
  (no knife action), about 2 s each; then one shot of the ready toppings (pickled onion, hummus, cheese...).
- Shots that only show a result (rice in the pot, the cubed chicken) are photos with a slow zoom.
- Each image shows only what the step needs: no extra bowls or plated dishes in the background.

## Realism
- Photos look like real phone photos of home cooking: slightly imperfect, natural drips, real browning,
  true colors, not over-saturated, no studio styling. 2K images (Nano Banana Pro).
- The finished-dish clip (hook and recap) only shows gentle life: steam, a slow drizzle of the sauce. Never break
  an egg yolk, cut into the food or take a bite: it looks messy.
- Cost: Veo (1080p) only for the cooking clips; Seedance (cheaper) for mixes and the finished dish in the hook and
  recap; every other shot is a photo with a slow zoom (no animated stills). Mix clips end on the forced end frame.
  Add sound only to sizzling (pan, grill); about $1.50 to $2 per video.
- Cooking clips keep their natural sound (the sizzle) under the music.
- The whole video gets one gentle colour grade and light film grain, so all shots look like one camera.

## Music
- One track per meal: breakfast (bright morning acoustic), lunch (upbeat acoustic), dinner (cozy jazzy evening),
  snack (playful ukulele).
  The plan sets `meal`; the track is the same for every video of that meal, so each meal has its own sound.

## On-screen text
- Short: amounts, temperatures (°F and °C), times. Max about 6 words.
- Spanish is neutral Latin American, with ingredient names understood across Mexico, the US and South America.

## Recipe choice
- Whole foods, healthy and high-protein (25 g or more per serving).
- Simple: about 12 ingredients or fewer and 30 minutes or less. The Harissa bowl (31 ingredients, 1 h 40 min)
  was rated 8/10 for complexity: too much. Aim for 5/10 or lower.

## Fit Fork adaptation (every recipe)
Every recipe is adapted so it is our own. Make at least 3 of these changes and list them in `adaptations`:
1. Always serves 2: scale every amount; macros are per serving.
2. Our own name, never the source's name.
3. At least 30 g of protein per serving; add a protein boost if needed (Greek yogurt, egg, beans, more lean meat).
4. Simplify to about 12 ingredients or fewer.
5. Our own method when it helps: cook the protein ourselves, one pan, air fryer, sheet pan.
6. Our signature sauce or twist (e.g. a Greek-yogurt-based sauce, a spice blend).
7. Our own instructions, with US and metric units.
Recalculate the macros per serving after the changes (count the cooking oil). An adapted recipe needs no credit.

## Recipe
- Rewrite the steps in our own words. Keep amounts accurate. Do not copy the source's text.
- Use the source's nutrition when it has it; otherwise estimate carefully.
- If a step is unsafe or the amounts look wrong, fix it and keep the dish faithful.

## Captions
- End with a call to action: save it, share it with someone who would cook it, follow for a new recipe every day.
- Include the full recipe (ingredients, steps, macros per serving): the video says it is in the caption.
- No credit for an adapted recipe. Credit only a recipe kept nearly as the source ("Inspired by" + site name).
- 5 to 10 relevant hashtags per language.

## Posting
- The thumbnail (cover) on every platform is always the hook: the finished dish with the dish name and protein
  badge, plus a "Save this" / "Guárdala" button (`output/<slug>/cover_<lang>.jpg`). Never let a platform pick a frame.
- YouTube: until the channels are phone-verified, send no cover at all (not in the attachment either), or Postiz
  marks the post ERROR even though the video uploaded. Set the cover by hand in YouTube Studio.
- AI label on Instagram and YouTube. Facebook has no AI label for videos posted through Postiz: set it by hand.

## Feedback log
- 2026-12-06: Same structure in every video; food must look identical across shots; ingredient card at the start;
  always show prep time; Tasty as the reference.
- 2026-12-06: Whisking 3 s and better-looking; no cutting of the chicken (whole + cubed instead);
  better dressing mix; no final drizzle/bite shot; recipe recap with macros before the end card.
- 2026-12-06: Hook = dish name + protein only, no time; "Save this" button on the ingredient card;
  coating the chicken 5 s; better baking shots; plating one element at a time, smoothly;
  show the prep of every topping (tomatoes, cucumber, olives, pickled onion, cheese, hummus).
- 2026-12-06: Toppings as whole + already cut, no cutting action; marinating must visibly coat the food;
  cooking shows the food going into the oven/grill/pan; plating in phases (base, protein, toppings, dressing, extras);
  rustic, warm, vintage wooden table as the background.
- 2026-12-06: Harissa bowl rated 8/10 for complexity (too many ingredients, too long). Prefer whole-food recipes
  with about 12 ingredients or fewer, ready in 30 minutes or less.
- 2026-12-06 (chicken bowl test): clips must not add new pieces; pans centered; no finished bowl in step photos.
- 2026-12-06: Only one pan/oven clip per cooking step, then the cooked protein. Clips moved to Veo 3.1 Fast for quality.
- 2026-12-06: Videos still looked fake: real-photo style, better image model, more Veo motion, sizzle sound, film finish.
- 2026-12-07: Sauce mixes must always end fully blended (yogurt + sriracha was still streaky). Clips now get a forced end frame.
- 2026-12-07: Music by meal: one track each for breakfast, lunch, dinner and snacks.
- 2026-12-07: Fit Fork adaptation: always 2 servings, our own name, 30 g+ protein, our method and sauce; adapted recipes need no credit.
- 2026-12-07: The thumbnail must always be the hook (dish name + protein on the finished dish); the chicken bowl
  got a plating frame. The thumbnail also shows "Save this". End card now asks to like, save, share and follow, to grow toward monetization.
- 2026-12-07: Cut cost: Veo only for cooking, Seedance for mixes and the hero, photos for everything else.
- 2026-12-08: Breaking the egg yolk in the hook looked ugly: the finished-dish clip never breaks, cuts or bites the food.
- 2026-12-09 (burrito): flipping the steak changed its cut, so cook clips never flip or lift the food. Wraps and
  burritos build on the open tortilla and finish rolled and cut, the halves large on the plate.
- 2026-12-09 (egg skillet): the yogurt dollops covered both eggs in the finished bowl; sauces now go beside the
  main element, never over it.
