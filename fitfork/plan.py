"""Turn a recipe into a shot-by-shot video plan (English + Spanish) with Claude."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import anthropic
from pydantic import BaseModel, Field

from .recipe import Recipe

MODEL = "claude-opus-5-5"


class Shot(BaseModel):
    kind: Literal["clip", "still", "cook"] = Field(description=(
        "clip: one short animated action (whisking, coating, stirring). "
        "still: a photo (a whole ingredient next to it cut, a finished component). With motion_prompt it is "
        "animated with a subtle action (steam rising, a fork lifting a slice); use that for the cooked protein. "
        "cook: any cooking (oven, grill, griddle, pan): one clip of the food going onto the heat; "
        "the next shot shows the cooked protein."))
    image_prompt: str = Field(description=("Overhead photo of the first frame. Describe the food, vessel and props. English. "
                                           "cook: the raw food ready in its pan; a reference, not shown."))
    image_into_prompt: str | None = Field(None, description=(
        "cook only: the same pan and food at the moment it goes onto or into the heat, e.g. at the open oven door."))
    image_after_prompt: str | None = Field(None, description=(
        "cook only, optional: the cooked result as a photo, same pan, overhead. Leave empty when the next shot "
        "already shows the cooked protein (e.g. whole next to sliced)."))
    motion_prompt: str | None = Field(None, description=(
        "clip: one simple continuous hand action. cook: hands putting the food into or onto the heat. "
        "still: optional subtle motion; never add new pieces of food."))
    end_prompt: str | None = Field(None, description=(
        "For any mixing, stirring, whisking or coating: how it must look at the end, e.g. 'one smooth, evenly "
        "pale orange sauce, no streaks left' or 'every piece fully coated in glossy red marinade'. "
        "The clip is forced to end exactly like this."))
    sound: bool = Field(False, description="Keep the clip's natural sound under the music (true for every cook shot).")
    seconds: float = Field(description="Usually 2 to 3. 5 for coating or mixing, 3 for cook.")
    overlay_en: str = Field(description="Short on-screen text, max ~6 words: amounts, temperature or time.")
    overlay_es: str


class BuildStage(BaseModel):
    add: str = Field(description="One element added to the bowl and where, e.g. 'brown rice in the lower-left section'.")
    finish: bool = Field(False, description=(
        "True only for a last stage that transforms the dish instead of adding to it, e.g. the filled tortilla rolled "
        "into a burrito and cut in half. 'add' then describes the new finished look on the same plate."))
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
    adaptations: list[str] = Field(default_factory=list, description=(
        "The Fit Fork adaptation changes made to the source recipe (at least 3), e.g. 'scaled to 2 servings'."))
    hook_en: str = Field(description="The dish name, short, e.g. 'Harissa Chicken Bowl'. A protein badge goes under it.")
    hook_es: str
    time_en: str = Field(description="Total time, e.g. '25 min' or '1 h 40 min'.")
    time_es: str
    servings_en: str = Field(description="e.g. 'Serves 4'.")
    servings_es: str = Field(description="e.g. '4 porciones'.")
    macros: Macros = Field(description="Per serving. Use the source's nutrition when given; otherwise estimate carefully.")
    ingredients_en: list[str] = Field(description="Ingredient card: 8 to 12 short lines, combine minor items.")
    ingredients_es: list[str]
    hero_prompt: str = Field(description="The finished dish, overhead. Used for the hook and recap when there is no build.")
    bowl_prompt: str | None = Field(None, description="The empty serving bowl or plate the build starts from.")
    hero_motion_prompt: str | None = Field(None, description=(
        "Subtle motion for the finished dish in the hook and recap, e.g. steam rising and a hand drizzling the sauce."))
    flatlay_prompt: str = Field(description="All raw ingredients in small bowls, overhead flat-lay.")
    shots: list[Shot] = Field(description="6 to 10 steps, including quick prep of every topping.")
    build: list[BuildStage] = Field(description="Plating, one element per stage, ending with the finished dish; empty if not plated.")
    copy_en: PlatformCopy
    copy_es: PlatformCopy
    meal: Literal["breakfast", "lunch", "dinner", "snack"] = Field(description="Picks the music track for the video.")


RULES = Path(__file__).with_name("video_rules.md")

SYSTEM = ("You plan short vertical recipe videos for the Fit Fork (English) and Tenedor Fit (Spanish) channels. "
          "Our template renders the structure; you fill in the plan. Follow these rules exactly:\n\n"
          + RULES.read_text())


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
