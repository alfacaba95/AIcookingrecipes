"""Generate video clips through treg.to (Veo 3.1 via OpenRouter), billed to the treg team balance."""

from __future__ import annotations

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VEO_TOOL = "openrouter.x.google-veo-3-1-lite"
VEO_MODEL = "google/veo-3.1-lite"
RESULT_TOOL = "openrouter.video-gen.result.retrieve"

STYLE = ("Vertical 9:16 food video, photorealistic, shot on a clean white marble countertop in soft "
         "natural daylight, matte white ceramic dishes, hands with short natural nails, no faces, "
         "no text, no logos, appetizing close detail, gentle slow camera movement. ")


def _treg(args: list[str], out_file: Path | None = None) -> str:
    res = subprocess.run(["treg", *args], capture_output=True, timeout=1200)
    if res.returncode != 0:
        raise RuntimeError(f"treg {' '.join(args[:2])} failed: {res.stderr.decode()[-800:]}")
    if out_file:
        out_file.write_bytes(res.stdout)
        return ""
    return res.stdout.decode()


def generate_clip(prompt: str, out: Path, seconds: int = 8, resolution: str = "1080p") -> Path:
    """Text-to-video with Veo 3.1 Lite, silent (music is added at assembly). About $0.05/s at 1080p."""
    if out.exists() and out.stat().st_size > 100_000:
        return out  # already generated; don't pay twice
    body = {"model": VEO_MODEL, "prompt": STYLE + prompt, "duration": seconds,
            "resolution": resolution, "aspect_ratio": "9:16", "generate_audio": False}
    task = json.loads(_treg(["call", VEO_TOOL, "--method", "POST", "--data", json.dumps(body),
                             "--await", "--timeout", "900"]))
    if task.get("status") != "completed":
        raise RuntimeError(f"video task did not complete: {task}")
    out.parent.mkdir(parents=True, exist_ok=True)
    _treg(["call", RESULT_TOOL, "-p", f"id={task['id']}"], out_file=out)
    return out


def generate_clips(prompts: list[str], out_dir: Path, workers: int = 5) -> list[Path]:
    paths = [out_dir / f"shot{i:02d}.mp4" for i in range(len(prompts))]
    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(generate_clip, prompts, paths))
