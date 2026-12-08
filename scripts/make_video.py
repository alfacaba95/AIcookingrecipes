"""Generate the images and clips for a plan and assemble the English and Spanish videos.

Usage: python scripts/make_video.py plans/<slug>.json

Fixed structure: hook, ingredient card, cooking steps, plating build, recap with macros, end card.
Every image is made with the finished-dish photo as a reference, so the set and the food match.
Already generated files are reused, so a re-run only pays for what is missing.
"""

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from fitfork import assemble as A  # noqa: E402
from fitfork.generate import animate_image, generate_image, generate_music, keep_background  # noqa: E402
from fitfork.plan import VideoPlan  # noqa: E402

SET_REF = ("Match the reference photo's rustic wooden table, warm daylight, dishware and overhead camera exactly, "
           "but do not copy its food or its bowl: show only the items described next, nothing else on the table "
           "except the linen napkin and utensils. New scene: ")
NO_EXTRA = " No other plates, bowls, cups, bread or food anywhere on the table."
PROTEIN = {"en": "{} g protein", "es": "{} g de proteína"}
HOOK_S, CARD_S, STAGE_S, RECAP_S, END_S, COOKED_S = 3.0, 5.0, 1.3, 5.0, 3.5, 2.0


def clip_seconds(shown: float) -> int:
    """Generate a bit longer than shown, then speed it up (Tasty-style)."""
    return max(4, min(12, round(shown * 1.25)))


def make_media(plan: VideoPlan, d: Path) -> dict:
    img = d / "images"
    media = {}
    if plan.build:
        # The bowl is filled one element at a time, each image an edit of the one before,
        # so nothing jumps between stages. The last stage is the finished dish.
        base = prev = generate_image((plan.bowl_prompt or "An empty wide shallow cream stoneware bowl.") + NO_EXTRA,
                                     img / "build00.jpg")
        for i, b in enumerate(plan.build, start=1):
            prompt = (  # a finish stage turns the filling into the dish, e.g. rolls the burrito
                "Edit of the reference photo. Keep the plate, its position, the angle, the lighting, the countertop "
                f"and the utensils exactly the same. Now the dish on the plate looks like this: {b.add}. "
                "Same ingredients as before, nothing new." if b.finish else
                "Edit of the reference photo. Keep everything exactly the same: the bowl, its position, the angle, "
                "the lighting, the countertop, the utensils, and every food already in the bowl, unchanged and in place. "
                f"Add only this: {b.add}. Nothing else changes.")
            raw = generate_image(prompt, img / f"build{i:02d}_raw.jpg", [prev])
            out = img / f"build{i:02d}.jpg"
            prev = media[f"build{i}"] = out if out.exists() else keep_background(base, raw, out)
        media["build0"] = img / "build00.jpg"
        hero = prev
    else:
        hero = generate_image(plan.hero_prompt, img / "hero.jpg")
    media["hero"] = hero
    jobs = {"flatlay": (SET_REF + plan.flatlay_prompt, [hero])}
    for i, s in enumerate(plan.shots):
        jobs[f"shot{i}"] = (SET_REF + s.image_prompt + NO_EXTRA, [hero])
    with ThreadPoolExecutor(6) as pool:
        futures = {k: pool.submit(generate_image, p, img / f"{k}.jpg", r) for k, (p, r) in jobs.items()}
        media.update({k: f.result() for k, f in futures.items()})
    with ThreadPoolExecutor(6) as pool:
        futures = {}
        for i, s in enumerate(plan.shots):
            if s.end_prompt:  # the end state of a mix, so the clip always finishes fully blended
                futures[f"shot{i}_end"] = pool.submit(
                    generate_image,
                    "Edit of the reference photo: the exact same bowl, utensil, napkin, table and position, but now "
                    + s.end_prompt + ". Nothing else changes.", img / f"shot{i}_end.jpg", [media[f"shot{i}"]])
            if s.kind != "cook":
                continue
            futures[f"shot{i}_into"] = pool.submit(
                generate_image,
                "The same pan with the same food as the reference photo, unchanged. New scene: " + s.image_into_prompt,
                img / f"shot{i}_into.jpg", [media[f"shot{i}"]], "9:16", False)
            if s.image_after_prompt:
                futures[f"shot{i}_after"] = pool.submit(
                    generate_image,
                    "Edit of the reference photo: the exact same pan or tray, in the same position; add nothing that is not described (no parchment or foil unless described). " + s.image_after_prompt + NO_EXTRA,
                    img / f"shot{i}_after.jpg", [media[f"shot{i}"]])
        media.update({k: f.result() for k, f in futures.items()})
    with ThreadPoolExecutor(6) as pool:
        # Cost: Veo (about $0.10/s, $0.15 with sound) only for cooking; Seedance ($0.036/s) for mixes and the hero;
        # every other shot is a photo with a slow zoom.
        futures = {}
        for i, s in enumerate(plan.shots):
            clip = d / "clips" / f"clip{i}.mp4"
            if s.kind == "clip":  # a mix; ends on the forced end frame (added in build_video)
                futures[f"clip{i}"] = pool.submit(animate_image, media[f"shot{i}"], s.motion_prompt, clip,
                                                  clip_seconds(s.seconds), model="seedance")
            elif s.kind == "still" and clip.exists():  # an older, already paid animation
                media[f"clip{i}"] = clip
            elif s.kind == "cook":  # one clip of the food going onto the heat
                futures[f"clip{i}"] = pool.submit(animate_image, media[f"shot{i}_into"], s.motion_prompt, clip,
                                                  clip_seconds(s.seconds), sound=s.sound)
        if plan.hero_motion_prompt:
            futures["hero_clip"] = pool.submit(animate_image, media["hero"], plan.hero_motion_prompt,
                                               d / "clips" / "hero.mp4", 6, model="seedance",
                                               hands="hand" in plan.hero_motion_prompt.lower() and "no hand" not in plan.hero_motion_prompt.lower())
        media.update({k: f.result() for k, f in futures.items()})
    return media


def music_for(meal: str) -> Path:
    """One brand track per meal (breakfast, lunch, dinner), made once and reused."""
    return generate_music(meal, ROOT / "brand" / f"music-{meal}.mp3")


def build_video(plan: VideoPlan, media: dict, lang: str, d: Path, music: Path) -> Path:
    tmp = d / f"parts_{lang}"
    tmp.mkdir(parents=True, exist_ok=True)
    g = lambda name: getattr(plan, f"{name}_{lang}")  # noqa: E731
    protein = PROTEIN[lang].format(plan.macros.protein_g)
    hero_clip = media.get("hero_clip")
    hook_png = A.render_hook(g("hook"), protein, tmp / "hook.png")
    A.render_cover(media["hero"], hook_png, d / f"cover_{lang}.jpg", lang)  # the thumbnail on every platform
    parts = [
        A.clip_part(hero_clip, hook_png, HOOK_S, tmp / "00_hook.mp4", speed=False) if hero_clip
        else A.still_part(media["hero"], hook_png, HOOK_S, tmp / "00_hook.mp4"),
        A.still_part(media["flatlay"], A.render_ingredient_card(lang, g("ingredients"), g("servings"), g("time"),
                                                                tmp / "card.png"),
                     CARD_S, tmp / "01_card.mp4", zoom=0.04),
    ]
    sounds = []  # (part index, clip with audio, shown seconds)
    for i, s in enumerate(plan.shots):
        cap = A.render_overlay(getattr(s, f"overlay_{lang}"), tmp / f"cap{i}.png")
        out = tmp / f"10_shot{i:02d}.mp4"
        if s.kind == "clip" or f"clip{i}" in media and s.kind == "still":
            parts.append(A.clip_part(media[f"clip{i}"], cap, s.seconds, out))
            if f"shot{i}_end" in media:  # always finish on the fully mixed result
                parts.append(A.still_part(media[f"shot{i}_end"], cap, 0.8, tmp / f"10_shot{i:02d}z.mp4", zoom=0.01))
        elif s.kind == "still":
            parts.append(A.still_part(media[f"shot{i}"], cap, s.seconds, out))
        else:  # cook: one clip onto the heat, then (optionally) the cooked result as a photo
            parts.append(A.clip_part(media[f"clip{i}"], cap, s.seconds, tmp / f"10_shot{i:02d}a.mp4"))
            if s.sound:
                sounds.append((len(parts) - 1, media[f"clip{i}"], s.seconds))
            if f"shot{i}_after" in media:
                parts.append(A.still_part(media[f"shot{i}_after"], cap, COOKED_S, out))
    if plan.build:
        images = [media[f"build{i}"] for i in range(1, len(plan.build) + 1)]
        caps = [A.render_overlay(getattr(b, f"overlay_{lang}"), tmp / f"build{i}.png")
                for i, b in enumerate(plan.build)]
        images.insert(0, media["build0"])
        caps.insert(0, A.render_overlay("", tmp / "build_empty.png"))
        parts.append(A.build_part(images, caps, STAGE_S, tmp / "20_build.mp4"))
    recap = A.render_recap(lang, g("title").split(" (")[0], plan.macros.model_dump(), g("servings"), g("time"),
                           tmp / "recap.png")
    parts.append(A.clip_part(hero_clip, recap, RECAP_S, tmp / "30_recap.mp4", speed=False) if hero_clip
                 else A.still_part(media["hero"], recap, RECAP_S, tmp / "30_recap.mp4", zoom=0.03))
    parts.append(A.card_part(A.render_end_card(lang, tmp / "end.png"), END_S, tmp / "40_end.mp4"))
    starts, t = [], 0.0
    for p in parts:
        starts.append(t)
        t += A._duration(p)
    sfx = [(starts[k], clip, A._duration(clip) / shown) for k, clip, shown in sounds]
    return A.join(parts, d / f"{d.name}_{lang}.mp4", music, sfx)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    args = ap.parse_args()
    plan_path = Path(args.plan)
    plan = VideoPlan.model_validate(json.loads(plan_path.read_text()))
    d = ROOT / "output" / plan_path.stem
    media = make_media(plan, d)
    music = music_for(plan.meal)
    for lang in ("en", "es"):
        print("wrote", build_video(plan, media, lang, d, music))


if __name__ == "__main__":
    main()
