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


MOODS = {
    "upbeat": "Upbeat, feel-good, 112 BPM, bright acoustic guitar, light hand percussion and claps, warm bass, playful plucked melody.",
    "chill": "Chill lo-fi, 85 BPM, warm electric piano, soft drums, mellow bass.",
    "cozy": "Cozy and warm, 95 BPM, acoustic guitar and ukulele, gentle shaker, soft piano.",
    "energetic": "Energetic pop-funk, 120 BPM, punchy drums, slap bass, bright synth stabs.",
}


def generate_music(mood: str, out: Path, extra: str = "") -> Path:
    """An instrumental track with Lyria 3.5 (about $0.08)."""
    if out.exists():
        return out
    prompt = (f"Instrumental only, no vocals. Background music for a cooking video. {MOODS[mood]} "
              f"{extra} Steady energy throughout, clean ending.")
    data = treg.call(MUSIC_TOOL, "POST", params={"model": "lyria-3.5"},
                     json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=600).json()
    for part in data["candidates"][0]["content"]["parts"]:
        if "inlineData" in part:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(base64.b64decode(part["inlineData"]["data"]))
            return out
    raise RuntimeError("no audio in music response")


IMAGE_TOOL = "google-ai.image-gen.gemini-3-1-flash-lite-image"
I2V_STATUS = "replicate.predictions.get"

PHOTO_STYLE = ("Photorealistic overhead food photo, camera directly above, looking straight down. "
               "Rustic warm wooden table: weathered planks of honey-brown wood with visible grain, vintage and cozy. "
               "Warm soft natural daylight from the left. Cream stoneware dishes, vintage wooden utensils, "
               "a folded linen napkin at the edge. Appetizing, vibrant, sharp focus. No people, no hands, "
               "no text, no labels, no logos. ")


def generate_image(prompt: str, out: Path, refs: list[Path] = (), aspect: str = "9:16",
                   overhead: bool = True) -> Path:
    """One 1K image with Gemini Flash Lite Image (about $0.04). refs keep the set consistent."""
    if out.exists():
        return out
    style = PHOTO_STYLE if overhead else (
        "Photorealistic food photo, cozy rustic kitchen with warm wood tones and soft natural daylight, appetizing, sharp focus. "
        "No people, no faces, no text, no labels, no logos. ")
    parts = [{"text": style + prompt}]
    for r in refs:
        mime = "image/png" if r.suffix == ".png" else "image/jpeg"
        parts.append({"inlineData": {"mimeType": mime, "data": base64.b64encode(r.read_bytes()).decode()}})
    data = treg.call(IMAGE_TOOL, "POST", params={
        "model": "gemini-3.1-flash-lite-image",
        "fields": "candidates(content(parts(text,inlineData)),finishReason),usageMetadata"},
        json={"contents": [{"parts": parts}],
              "generationConfig": {"responseModalities": ["IMAGE"],
                                   "imageConfig": {"imageSize": "1K", "aspectRatio": aspect}}},
        timeout=300).json()
    for part in data["candidates"][0]["content"]["parts"]:
        if "inlineData" in part:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(base64.b64decode(part["inlineData"]["data"]))
            return out
    raise RuntimeError(f"no image returned: {str(data)[:300]}")


I2V_MODELS = {
    # name: (treg tool, extra input fields, allowed durations)
    "veo": ("replicate.video-gen.veo-3.1-fast", {"generate_audio": False, "resolution": "720p"}, (4, 6, 8)),
    "seedance": ("replicate.video-gen.seedance-1-lite", {"resolution": "720p"}, tuple(range(4, 13))),
}
I2V_DEFAULT = "veo"  # better motion and food realism; about $0.10/s. Seedance is about $0.036/s.


def animate_image(image: Path, prompt: str, out: Path, seconds: int = 4, model: str = I2V_DEFAULT) -> Path:
    """Image-to-video: the first frame is the image, so the food matches the stills."""
    if out.exists() and out.stat().st_size > 50_000:
        return out
    tool, extra, allowed = I2V_MODELS[model]
    seconds = min(allowed, key=lambda d: (d < seconds, abs(d - seconds)))
    mime = "image/png" if image.suffix == ".png" else "image/jpeg"
    uri = f"data:{mime};base64," + base64.b64encode(image.read_bytes()).decode()
    body = {"input": {"prompt": prompt + " Camera locked, no zoom, no cuts. "
                      "Only hands and forearms enter the frame from the edge; no head, no face, no body. No text.",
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
