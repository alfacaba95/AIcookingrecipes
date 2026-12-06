# Fit Fork / Tenedor Fit – AI Recipe Video Pipeline

## Decisions so far

| Topic | Decision |
|---|---|
| Brand | **Fit Fork** (English) / **Tenedor Fit** (Spanish, neutral Latin American) |
| Niche | Quick & easy + healthy / high-protein, with recipes from different countries now and then |
| Volume | 1 recipe per day, published in both languages from day one |
| Platforms | YouTube Shorts, Instagram Reels, TikTok, Facebook Reels (one set of accounts per language) |
| Length | 60–75 seconds (qualifies for TikTok Creator Rewards, still a Short/Reel) |
| Style | Overhead "hands" cooking, finished dish in the first second, bold on-screen text. A/B test: music only vs. AI voiceover |
| Review | Approve every video for the first 2–3 weeks, then switch to automatic |
| Recipe input | Google Sheet "Fit Fork – Recipe Queue" (links pasted by owner) |
| Posting | treg.to (a tool gateway: free posting tools for YouTube, Instagram, Facebook, TikTok through connected accounts) |
| Generation | Veo 3.1 and image models, through treg.to or kie.ai (compare prices) |
| Writing | Claude API (recipe extraction, rewrite, shot list, prompts, captions, Spanish translation) |

## Pipeline

1. Read the next unprocessed row from the Recipe Queue sheet.
2. Fetch the recipe page and extract the schema.org Recipe data (ingredients, steps).
3. Rewrite the recipe in our own words (ingredient lists are fine; don't copy source text or photos). Credit the source in the caption.
4. Plan the video: hook, shot list, keyframe image prompts, Veo prompts, on-screen text, captions, hashtags (EN + ES).
5. Generate keyframe images, then image-to-video clips with Veo 3.1 (kie.ai).
6. Assemble with FFmpeg: 9:16, ingredient overlays, music or voiceover, intro/outro. One EN and one ES render.
7. Write previews back to the sheet and wait for approval.
8. On approval, post via treg.to to all platforms in both languages, with AI-content labels on.
9. After 7 days, pull view counts back into the sheet for analysis.

## Platform rules to respect

- Label realistic AI content on every platform.
- YouTube (July 2026 update): channels of generic, repetitive or template-based content are removed from the Partner Program. Vary hooks, angles and tips.
- TikTok Creator Rewards: 10K followers, 100K views in 30 days, videos of 60s+.
- No copyrighted music; use royalty-free or generated tracks.

## Code

| Path | What it does |
|---|---|
| `fitfork/recipe.py` | Reads a recipe page and pulls out ingredients, steps, time and nutrition from its schema.org data |
| `fitfork/plan.py` | Asks Claude for a shot-by-shot video plan in English and Spanish (image and motion prompts, on-screen text, voiceover lines, captions per platform) |
| `fitfork/assemble.py` | Builds the final 1080×1920 video with FFmpeg: hook over shot 1, branded text cards, end card, music |
| `scripts/demo_assemble.py` | Renders a demo with placeholder clips (`output/demo_en.mp4`, `output/demo_es.mp4`) |

Setup: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`, then `.venv/bin/python -m pytest`.

Still to build once keys are in: kie.ai image and video generation, music, Google Sheet queue, treg.to posting, daily schedule.

## treg.to connections (team fitforkint-s-team)

| Connection | Account | Status |
|---|---|---|
| facebook | Pages FitFork and TenedorFit | connected |
| instagram-fitfork | @fitforken | connected |
| instagram-tenedorfit | @tenedorfites | connected |
| youtube | one channel, not yet identified | connected, but treg's shared Google project is out of quota; needs our own Google Cloud OAuth client |
| tiktok | - | not yet (accounts not created) |
