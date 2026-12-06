import json

import pytest

from fitfork.recipe import RecipeNotFound, parse_recipe_html


def page(data) -> str:
    return f'<html><head><script type="application/ld+json">{json.dumps(data)}</script></head></html>'


def test_reads_recipe_inside_graph_with_sections():
    data = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": "ignore me"},
        {"@type": ["Recipe"], "name": "Chicken &amp; Rice Bowl",
         "recipeIngredient": ["1 lb chicken", " 1 cup <b>rice</b> "],
         "recipeYield": ["4", "4 bowls"], "totalTime": "PT1H5M",
         "recipeCuisine": ["Mexican"], "nutrition": {"proteinContent": "42 g"},
         "recipeInstructions": [
             {"@type": "HowToSection", "name": "Chicken", "itemListElement": [
                 {"@type": "HowToStep", "text": "Dice the chicken."}]},
             {"@type": "HowToStep", "text": "Cook the rice."}]},
    ]}
    r = parse_recipe_html(page(data), "https://example.com/bowl")
    assert r.name == "Chicken & Rice Bowl"
    assert r.ingredients == ["1 lb chicken", "1 cup rice"]
    assert r.steps == ["Dice the chicken.", "Cook the rice."]
    assert r.servings == "4"
    assert r.total_time == "65 min"
    assert r.cuisine == "Mexican"
    assert r.protein == "42 g"


def test_string_instructions_and_list_root():
    data = [{"@type": "Recipe", "name": "Toast", "recipeIngredient": ["bread"],
             "recipeInstructions": "Toast the bread.\nButter it."}]
    r = parse_recipe_html(page(data), "u")
    assert r.steps == ["Toast the bread.", "Butter it."]


def test_no_recipe_raises():
    with pytest.raises(RecipeNotFound):
        parse_recipe_html("<html><body>nothing</body></html>", "u")
