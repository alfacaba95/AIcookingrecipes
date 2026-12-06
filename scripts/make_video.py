"""Generate clips for a plan and assemble the English and Spanish videos.

Usage: python scripts/make_video.py plans/<slug>.json [--music path.mp3]
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from fitfork.assemble import Segment, assemble  # noqa: E402
from fitfork.generate import generate_clips, generate_music  # noqa: E402
from fitfork.plan import VideoPlan  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--music", type=Path)
    args = ap.parse_args()
    plan_path = Path(args.plan)
    plan = VideoPlan.model_validate(json.loads(plan_path.read_text()))
    out = ROOT / "output" / plan_path.stem
    clips = generate_clips([s.motion_prompt for s in plan.shots], out / "clips")
    music = args.music or generate_music(plan.music_mood, out / "music.mp3")
    for lang in ("en", "es"):
        segs = [Segment(c, getattr(s, f"overlay_{lang}"), s.duration_s) for c, s in zip(clips, plan.shots)]
        path = assemble(segs, lang, out / f"{plan_path.stem}_{lang}.mp4",
                        hook=getattr(plan, f"hook_{lang}"), music=music)
        print("wrote", path)


if __name__ == "__main__":
    main()
