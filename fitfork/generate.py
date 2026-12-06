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

STYLE = ("Vertical 9:16 food video, photorealistic, shot on a clean white marble countertop in soft "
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
