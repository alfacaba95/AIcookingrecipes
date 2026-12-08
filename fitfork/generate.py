"""Generate clips and music through treg.to, billed to the treg team balance."""

from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import treg

VEO_TOOL = "openrouter.x.google-veo-3-1-lite"
VEO_MODEL = "google/veo-3.1-lite"
STATUS_TOOL = "openrouter.video-gen.task.status"
RESULT_TOOL = "openrouter.video-gen.result.retrieve"
MUSIC_TOOL = "google-ai.music-gen.lyria-3-5"

STYLE = ("Vertical 9:16 food video, photorealistic, shot on a rustic warm wooden table in soft "
         "natural daylight, matte white ceramic dishes, hands with short natural nails, no faces, "
         "no text, no logos, appetizing close detail, gentle slow camera movement. ")


def generate_clip(prompt: str, out: Path, seconds: int = 8, resolution: str = "1080p") -> Path:
    """Text-to-video with Veo 3.1 Lite, silent (music is added at assembly). About $0.40 per 8 s clip."""
    if out.exists() and out.stat().st_size > 100_000:
        return out  # already generated; don't pay twice
    body = {"model": VEO_MODEL, "prompt": STYLE + prompt, "duration": seconds,
            "resolution": resolution, "aspect_ratio": "9:16", "generate_audio": False}
    task = treg.call(VEO_TOOL, "POST", json=body).json()
    task = treg.await_task(STATUS_TOOL, task["id"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(treg.call(RESULT_TOOL, params={"id": task["id"]}, timeout=600).content)
    return out


def generate_clips(prompts: list[str], out_dir: Path, workers: int = 5) -> list[Path]:
    paths = [out_dir / f"shot{i:02d}.mp4" for i in range(len(prompts))]
    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(generate_clip, prompts, paths))


MEALS = {
    "breakfast": ("Bright and fresh morning feel, 100 BPM, light acoustic guitar picking, glockenspiel, soft shaker "
                  "and gentle hand claps, sunny and optimistic, like a calm sunrise kitchen."),
    "lunch": ("Upbeat, feel-good, 112 BPM, bright acoustic guitar, light hand percussion and claps, warm bass, "
              "playful plucked melody."),
    "snack": ("Playful and light, 118 BPM, bouncy ukulele, pizzicato strings, finger snaps and a little whistle melody, "
              "fun and snappy."),
    "dinner": ("Cozy and warm evening feel, 90 BPM, smooth jazzy electric guitar, soft brushed drums, warm upright bass, "
               "mellow Rhodes piano, relaxed and inviting."),
}


def generate_music(meal: str, out: Path, extra: str = "") -> Path:
    """An instrumental track with Lyria 3.5 (about $0.08)."""
    if out.exists():
        return out
    prompt = (f"Instrumental only, no vocals. Background music for a cooking video. {MEALS[meal]} "
              f"{extra} Steady energy throughout, clean ending.")
    data = treg.call(MUSIC_TOOL, "POST", params={"model": "lyria-3.5"},
                     json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=600).json()
    for part in data["candidates"][0]["content"]["parts"]:
        if "inlineData" in part:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(base64.b64decode(part["inlineData"]["data"]))
            return out
    raise RuntimeError("no audio in music response")


IMAGE_TOOL = "reapi.image-gen.gemini-3-pro-image"  # Nano Banana Pro, 2K, about $0.03 per image
IMAGE_STATUS = "reapi.tasks.get"
I2V_STATUS = "replicate.predictions.get"

PHOTO_STYLE = ("Candid real photo taken with a phone held directly above the table, looking straight down. "
               "Rustic weathered wooden kitchen table with honey-brown planks and real grain, natural window light "
               "from the left, soft real shadows. Cream stoneware dishes, vintage cutlery, a linen napkin. "
               "Real home cooking, slightly imperfect: natural drips and smudges, uneven cuts, real browning, "
               "true-to-life colors, not over-saturated, no studio styling, realistic texture. "
               "No people, no hands, no text, no labels, no logos. ")


def generate_image(prompt: str, out: Path, refs: list[Path] = (), aspect: str = "9:16",
                   overhead: bool = True) -> Path:
    """One 2K image with Nano Banana Pro (about $0.03). refs keep the set and the food consistent."""
    if out.exists():
        return out
    style = PHOTO_STYLE if overhead else (
        "Candid real photo in a cozy rustic kitchen with warm wood tones and natural window light, true-to-life "
        "colors, realistic texture, no studio styling. No people, no faces, no text, no labels, no logos. ")
    body = {"model": "gemini-3-pro-image-preview", "prompt": style + prompt, "size": aspect, "resolution": "2K"}
    if refs:
        body["image_urls"] = [treg.host(r, max_side=1536) for r in refs]
    task = treg.call(IMAGE_TOOL, "POST", json=body).json()
    task = treg.await_task(IMAGE_STATUS, task["id"], every=5)
    import requests
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(requests.get(task["output"]["image_urls"][0], timeout=300).content)
    return out


I2V_MODELS = {
    # name: (treg tool, extra input fields, allowed durations)
    "veo": ("replicate.video-gen.veo-3.1-fast", {"resolution": "1080p"}, (4, 6, 8)),
    "seedance": ("replicate.video-gen.seedance-1-lite", {"resolution": "720p"}, tuple(range(4, 13))),
}
I2V_DEFAULT = "veo"  # better motion and food realism; about $0.10/s at 720p or 1080p. Seedance 720p is $0.036/s.


def animate_image(image: Path, prompt: str, out: Path, seconds: int = 4, model: str = I2V_DEFAULT,
                  sound: bool = False, last_frame: Path | None = None, hands: bool = True) -> Path:
    """Image-to-video: the first frame is the image, so the food matches the stills.
    sound=True keeps Veo's own audio (e.g. a sizzle); about $0.15/s instead of $0.10/s.
    last_frame forces how the clip ends (e.g. a sauce fully mixed); Veo only."""
    if out.exists() and out.stat().st_size > 50_000:
        return out
    tool, extra, allowed = I2V_MODELS[model]
    seconds = min(allowed, key=lambda d: (d < seconds, abs(d - seconds)))
    uri = treg.host(image, max_side=1920)
    if model == "veo":
        extra = {**extra, "generate_audio": sound}
        if last_frame:
            extra["last_frame"] = treg.host(last_frame, max_side=1920)
    body = {"input": {"prompt": prompt + " Camera locked, no zoom, no cuts. "
                      + ("Only hands and forearms enter the frame from the edge; no head, no face, no body. No text. " if hands
                         else "No people, no hands, no arms, no utensils moving: only the food itself. No text. ")
                      + ("Natural kitchen sound only, no music, no voices." if sound else ""),
                      "image": uri, "duration": seconds, "aspect_ratio": "9:16", **extra}}
    task = treg.call(tool, "POST", json=body).json()
    task = treg.await_task(I2V_STATUS, task["id"], every=5)
    url = task["output"] if isinstance(task["output"], str) else task["output"][0]
    import requests
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(requests.get(url, timeout=300).content)
    return out

def _find_bowl(path: Path):
    """Center and radius of the serving bowl, seen from overhead (largest circle)."""
    import cv2
    gray = cv2.medianBlur(cv2.imread(str(path), cv2.IMREAD_GRAYSCALE), 7)
    w = gray.shape[1]
    c = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, dp=1.5, minDist=w, param1=80, param2=60,
                         minRadius=int(w * 0.2), maxRadius=int(w * 0.5))
    return None if c is None else c[0][0]


def keep_background(base: Path, stage: Path, out: Path) -> Path:
    """Paste the bowl from an edited stage onto the clean first image.

    Each edit re-draws the whole picture, so after many edits the counter degrades.
    Keeping only the bowl from each edit stops that, and pins the bowl's size and position.
    """
    from PIL import Image, ImageDraw, ImageFilter
    b, s = _find_bowl(base), _find_bowl(stage)
    if b is None or s is None:
        out.write_bytes(stage.read_bytes())
        return out
    bg = Image.open(base).convert("RGB")
    fg = Image.open(stage).convert("RGB")
    scale = b[2] / s[2]
    fg = fg.resize((round(fg.width * scale), round(fg.height * scale)), Image.LANCZOS)
    off = (round(b[0] - s[0] * scale), round(b[1] - s[1] * scale))
    layer = bg.copy()
    layer.paste(fg, off)
    r = b[2] * 1.04
    mask = Image.new("L", bg.size, 0)
    ImageDraw.Draw(mask).ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=255)
    bg.paste(layer, (0, 0), mask.filter(ImageFilter.GaussianBlur(4)))
    bg.save(out, quality=95)
    return out
