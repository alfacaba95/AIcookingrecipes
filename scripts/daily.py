"""Daily run: take the next recipe from the queue sheet, plan it with Claude, make the EN + ES videos.

Needs ANTHROPIC_API_KEY and TREG_TOKEN in the environment. Posts nothing.
Writes the new plan to plans/<slug>.json, appends the URL to plans/done.txt,
and prints the slug as the last line of output.
"""

import csv
import io
import re
import subprocess
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from fitfork.plan import plan_video  # noqa: E402
from fitfork.recipe import fetch_recipe  # noqa: E402

SHEET_ID = "15gY7KW040sHnvOIIVi3IwqfN0y3Fh8YJGPEMSqaugJs"
DONE = ROOT / "plans" / "done.txt"


def queue() -> list[dict]:
    url = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv"
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    if "text/csv" not in resp.headers.get("content-type", ""):
        raise RuntimeError("The Recipe Queue sheet is not shared as 'Anyone with the link can view'.")
    return list(csv.DictReader(io.StringIO(resp.text)))


def next_recipe(rows: list[dict]) -> dict | None:
    done = set(DONE.read_text().split()) if DONE.exists() else set()
    for row in rows:
        link = (row.get("Recipe Link (you)") or "").strip()
        if link.startswith("http") and link not in done:
            return row
    return None


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:50]


def main() -> None:
    row = next_recipe(queue())
    if not row:
        print("No new recipe in the queue.")
        return
    url = row["Recipe Link (you)"].strip()
    recipe = fetch_recipe(url)
    notes = {k: row.get(k, "") for k in ("Category (you)", "Country / Cuisine (you)", "Notes for this video (you)")}
    plan = plan_video(recipe, notes=notes)
    slug = slugify(plan.title_en)
    plan_path = ROOT / "plans" / f"{slug}.json"
    plan_path.write_text(plan.model_dump_json(indent=1))
    subprocess.run([sys.executable, str(ROOT / "scripts" / "make_video.py"), str(plan_path)], check=True)
    with DONE.open("a") as f:
        f.write(url + "\n")
    print(slug)


if __name__ == "__main__":
    main()
