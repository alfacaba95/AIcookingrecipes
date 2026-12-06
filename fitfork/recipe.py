"""Read a recipe from a web page.

Most recipe sites embed the recipe as schema.org/Recipe JSON-LD for search
engines. We read that instead of scraping the visible page.
"""

from __future__ import annotations

import json
import re

import requests
from bs4 import BeautifulSoup
from pydantic import BaseModel

USER_AGENT = "Mozilla/5.0 (compatible; FitForkRecipeReader/1.0)"


class Recipe(BaseModel):
    source_url: str
    name: str
    ingredients: list[str]
    steps: list[str]
    servings: str | None = None
    total_time: str | None = None
    cuisine: str | None = None
    calories: str | None = None
    protein: str | None = None
    carbs: str | None = None
    fat: str | None = None


class RecipeNotFound(Exception):
    pass


def fetch_recipe(url: str, timeout: float = 20) -> Recipe:
    """Fetch directly; if the site or the network blocks that, fetch through treg's scraper."""
    try:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
        resp.raise_for_status()
        html = resp.text
    except requests.RequestException:
        from . import treg
        data = treg.call("crawl4ai.web.scrape", "POST",
                         json={"url": url, "format": "html", "timeout": 60}, timeout=120).json()
        html = data.get("html") or ""
    return parse_recipe_html(html, url)


def parse_recipe_html(html: str, url: str) -> Recipe:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or tag.get_text() or "")
        except json.JSONDecodeError:
            continue
        node = _find_recipe_node(data)
        if node:
            return _to_recipe(node, url)
    raise RecipeNotFound(f"No schema.org Recipe data found at {url}")


def _is_recipe(node: dict) -> bool:
    t = node.get("@type")
    return t == "Recipe" or (isinstance(t, list) and "Recipe" in t)


def _find_recipe_node(data) -> dict | None:
    if isinstance(data, list):
        for item in data:
            found = _find_recipe_node(item)
            if found:
                return found
    elif isinstance(data, dict):
        if _is_recipe(data):
            return data
        for key in ("@graph", "mainEntity", "itemListElement"):
            if key in data:
                found = _find_recipe_node(data[key])
                if found:
                    return found
    return None


def _clean(text) -> str:
    text = BeautifulSoup(str(text), "html.parser").get_text(" ")
    return re.sub(r"\s+", " ", text).strip()


def _steps(instructions) -> list[str]:
    if instructions is None:
        return []
    if isinstance(instructions, str):
        parts = re.split(r"\n+|(?<=\.)\s+(?=\d+\.)", instructions)
        return [_clean(p) for p in parts if _clean(p)]
    steps: list[str] = []
    for item in instructions:
        if isinstance(item, str):
            steps.append(_clean(item))
        elif isinstance(item, dict):
            if item.get("@type") == "HowToSection":
                steps.extend(_steps(item.get("itemListElement")))
            else:
                text = item.get("text") or item.get("name")
                if text:
                    steps.append(_clean(text))
    return [s for s in steps if s]


def _first(value):
    if isinstance(value, list):
        return value[0] if value else None
    return value


def _duration(iso: str | None) -> str | None:
    if not iso:
        return None
    m = re.fullmatch(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?", str(iso))
    if not m:
        return str(iso)
    hours, minutes = int(m.group(1) or 0), int(m.group(2) or 0)
    total = hours * 60 + minutes
    return f"{total} min" if total else None


def _to_recipe(node: dict, url: str) -> Recipe:
    nutrition = node.get("nutrition") or {}
    servings = _first(node.get("recipeYield"))
    cuisine = node.get("recipeCuisine")
    if isinstance(cuisine, list):
        cuisine = ", ".join(cuisine)
    return Recipe(
        source_url=url,
        name=_clean(node.get("name", "")),
        ingredients=[_clean(i) for i in node.get("recipeIngredient", []) if _clean(i)],
        steps=_steps(node.get("recipeInstructions")),
        servings=str(servings) if servings else None,
        total_time=_duration(node.get("totalTime") or node.get("cookTime")),
        cuisine=cuisine or None,
        calories=nutrition.get("calories"),
        protein=nutrition.get("proteinContent"),
        carbs=nutrition.get("carbohydrateContent"),
        fat=nutrition.get("fatContent"),
    )
