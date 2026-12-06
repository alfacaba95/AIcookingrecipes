"""Turn a recipe into a shot-by-shot video plan (English + Spanish) with Claude."""

from __future__ import annotations

from typing import Literal

import anthropic
from pydantic import BaseModel, Field

from .recipe import Recipe

MODEL = "claude-opus-5-5"


class Shot(BaseModel):
    kind: Literal["clip", "still", "pair"] = Field(description=(
        "clip: one short animated action (whisking, tossing, shaking). "
        "still: a single photo with a slow zoom (finished components, side-by-side results). "
        "pair: a quick before/after cut, e.g. raw on the pan then baked."))
    image_prompt: str = Field(description="Overhead photo of the first frame. Describe the food, vessel and props. English.")
    image_after_prompt: str | None = Field(None, description="pair only: the 'after' photo, same pan and position.")
    motion_prompt: str | None = Field(None, description="clip only: one simple continuous hand action, glossy appetizing result.")
    seconds: float = Field(description="clip and still: 2.5 to 3. pair: 3.5 total.")
    overlay_en: str = Field(description="Short on-screen text, max ~6 words: amounts, temperature or time.")
    overlay_es: str


class BuildStage(BaseModel):
    contents: str = Field(description="What is in the serving bowl at this stage, e.g. 'only brown rice'. "
                                      "The last stage is the finished dish: write 'finished'.")
    overlay_en: str
    overlay_es: str


class Macros(BaseModel):
    calories: int
    protein_g: int
    carbs_g: int
    fat_g: int


class PlatformCopy(BaseModel):
    youtube_title: str
    youtube_description: str
    instagram_caption: str
    tiktok_caption: str
    facebook_caption: str
    hashtags: list[str]


class VideoPlan(BaseModel):
    """Fixed Tasty-style structure: hook, ingredient card, steps, bowl build, recipe recap, end card."""
    title_en: str
    title_es: str
    hook_en: str = Field(description="Max ~6 words over the finished dish: why watch (speed, protein, a twist).")
    hook_es: str
    time_en: str = Field(description="Total time, e.g. '25 min' or '1 h 40 min'.")
    time_es: str
    servings_en: str = Field(description="e.g. 'Serves 4'.")
    servings_es: str = Field(description="e.g. '4 porciones'.")
    macros: Macros = Field(description="Per serving. Use the source's nutrition when given; otherwise estimate carefully.")
    ingredients_en: list[str] = Field(description="Ingredient card: 8 to 12 short lines, combine minor items.")
    ingredients_es: list[str]
    hero_prompt: str = Field(description="The finished dish, overhead. Used for the hook, the last build stage and the recap.")
    flatlay_prompt: str = Field(description="All raw ingredients in small bowls, overhead flat-lay.")
    shots: list[Shot] = Field(description="4 to 7 cooking steps. Show results, not slow prep like cutting.")
    build: list[BuildStage] = Field(description="3 to 5 plating stages ending with 'finished'; empty if not plated.")
    copy_en: PlatformCopy
    copy_es: PlatformCopy
    music_mood: Literal["upbeat", "chill", "cozy", "energetic"]


SYSTEM = """You plan short vertical recipe videos for the Fit Fork (English) and Tenedor Fit (Spanish) channels.

Brand: quick, healthy, high-protein recipes, sometimes from different countries.

Every video has the same structure, rendered by our template:
1. Hook (3 s): the finished dish, the hook text, protein and total-time badges.
2. Ingredient card (5 s): flat-lay of the ingredients with the list, servings and time.
3. Cooking steps (about 3 s each, 4 to 7 of them).
4. Plating build (stop-motion of the bowl or plate filling up), if the dish is plated.
5. Recipe recap with macros per serving (5 s), then the end card.
Target 35 to 50 seconds.

Shot rules:
- The camera is always directly overhead on the same white marble counter. Every image shares one look.
- Show results and the satisfying moments: glossy sauces being whisked, food going into and coming out of the oven.
- Never show slow prep like chopping or cutting. Show the result instead (for example a whole cooked piece next to the cubed pieces).
- Sauces, marinades and dressings must look smooth, glossy and fully blended.
- Images: no hands, no text. Motion prompts: hands only, no faces.
- On-screen text is short: amounts, temperatures, times.

Recipe rules:
- Rewrite the steps in your own words. Keep amounts accurate. Do not copy the source's text.
- If a step is unsafe or the amounts look wrong, fix it and keep the dish faithful.
- Spanish is neutral Latin American: common ingredient names understood across Mexico, the US and South America.
- Temperatures in both °F and °C.

Captions: credit the original recipe with "Inspired by" and the source site's name and link. 5 to 10 relevant hashtags per language."""


def plan_video(recipe: Recipe, client: anthropic.Anthropic | None = None,
               notes: dict | None = None) -> VideoPlan:
    client = client or anthropic.Anthropic()
    recipe_text = recipe.model_dump_json(indent=2)
    if notes:
        recipe_text += "\n\nOwner's notes for this video:\n" + "\n".join(
            f"- {k}: {v}" for k, v in notes.items() if v)
    response = client.beta.messages.parse(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        output_config={"effort": "medium"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{
            "role": "user",
            "content": f"Plan the video for this recipe:\n\n{recipe_text}",
        }],
        output_format=VideoPlan,
    )
    if response.stop_reason == "refusal":
        raise RuntimeError(f"Claude declined to plan this recipe: {response.stop_details}")
    if response.parsed_output is None:
        raise RuntimeError(f"No plan returned (stop_reason={response.stop_reason})")
    return response.parsed_output
