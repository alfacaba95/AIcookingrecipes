"""Turn a recipe into a shot-by-shot video plan (English + Spanish) with Claude."""

from __future__ import annotations

from typing import Literal

import anthropic
from pydantic import BaseModel, Field

from .recipe import Recipe

MODEL = "claude-opus-5-5"


class Shot(BaseModel):
    duration_s: float = Field(description="6 to 8 seconds; Veo clips are 8 s, so never more than 8.")
    image_prompt: str = Field(description="Prompt for the first-frame still image (English).")
    motion_prompt: str = Field(description="Prompt for animating that image into a video clip (English).")
    overlay_en: str = Field(description="Short on-screen text, max ~6 words, e.g. '2 cups Greek yogurt'.")
    overlay_es: str = Field(description="Same on-screen text in neutral Latin American Spanish.")
    voiceover_en: str = Field(description="One spoken line for this shot, fits in the shot's duration.")
    voiceover_es: str = Field(description="Same spoken line in neutral Latin American Spanish.")


class PlatformCopy(BaseModel):
    youtube_title: str
    youtube_description: str
    instagram_caption: str
    tiktok_caption: str
    facebook_caption: str
    hashtags: list[str]


class VideoPlan(BaseModel):
    title_en: str
    title_es: str
    hook_en: str = Field(description="Text shown over the first shot, max ~6 words.")
    hook_es: str
    ingredients_en: list[str]
    ingredients_es: list[str]
    steps_en: list[str] = Field(description="Steps rewritten in our own words, not copied from the source.")
    steps_es: list[str]
    shots: list[Shot]
    copy_en: PlatformCopy
    copy_es: PlatformCopy
    music_mood: Literal["upbeat", "chill", "cozy", "energetic"]


SYSTEM = """You plan short vertical recipe videos for the Fit Fork (English) and Tenedor Fit (Spanish) channels.

Brand: quick, healthy, high-protein recipes, sometimes from different countries.
Look: overhead "hands only" cooking shots on a clean light countertop, natural daylight, appetizing close-ups. No faces. Same countertop, bowls and hand style in every shot so the clips match.

Video rules:
- Total length 60 to 75 seconds, made of 9 to 11 shots of 6 to 8 seconds each.
- Shot 1 shows the finished dish, the most appetizing angle, with the hook over it. The hook gives a reason to watch (speed, protein, few ingredients, a twist), not just the dish name.
- Then ingredients, then each cooking step, then a final reveal/bite shot.
- On-screen text is short and readable on a phone: ingredient amounts, key steps, protein per serving when known.
- Vary hooks, angles and phrasing from video to video; never fall into a fixed template.

Recipe rules:
- Rewrite the steps in your own words. Keep amounts accurate. Do not copy the source's text.
- If a step is unsafe or the amounts look wrong, fix it and keep the dish faithful.
- Spanish is neutral Latin American: use common ingredient names understood across Mexico, the US and South America.

Prompt rules for image_prompt and motion_prompt:
- Describe the scene concretely: ingredients, vessel, action, camera (top-down or 45 degrees), lighting.
- Vertical 9:16 framing. Photorealistic. No text, logos, or watermarks in the image.
- motion_prompt describes one simple continuous action that fits in the shot (pouring, stirring, sprinkling, slicing).

Captions: credit the original recipe with "Inspired by" and the source site's name. Mention the AI-made visuals only if asked; platform AI labels are set separately. 5 to 10 relevant hashtags per language."""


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
