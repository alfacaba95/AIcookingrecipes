"""Render a demo video with placeholder clips, to check the look without spending credits.

Usage: python scripts/demo_assemble.py
Writes output/demo_en.mp4 and output/demo_es.mp4.
"""

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fitfork.assemble import FONTS, H, W, Segment, _font, assemble  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "output"

# (overlay EN, overlay ES, placeholder color)
SHOTS = [
    ("", "", (184, 112, 64)),
    ("1 lb chicken breast, diced", "500 g de pechuga de pollo en cubos", (222, 170, 140)),
    ("1 cup brown rice", "1 taza de arroz integral", (205, 190, 160)),
    ("Black beans + corn", "Frijoles negros + maíz", (70, 60, 55)),
    ("Season: cumin, paprika, garlic", "Sazona: comino, pimentón, ajo", (170, 70, 40)),
    ("Sear 6–7 min until golden", "Dora 6–7 min", (150, 95, 50)),
    ("Quick pico de gallo", "Pico de gallo rápido", (200, 60, 50)),
    ("Build the bowl", "Arma el bowl", (120, 150, 80)),
    ("Greek yogurt 'sour cream'", "'Crema' de yogur griego", (240, 238, 230)),
    ("42 g protein per bowl", "42 g de proteína por bowl", (184, 112, 64)),
]
HOOK = {"en": "42 g protein in 20 minutes", "es": "42 g de proteína en 20 minutos"}


def placeholder_clip(i: int, color, out: Path, seconds: float = 7.0) -> Path:
    img = Image.new("RGB", (W, H), color)
    d = ImageDraw.Draw(img)
    font = _font("Inter-SemiBold.otf", 56)
    label = f"Shot {i + 1}: AI clip goes here"
    d.text(((W - d.textlength(label, font=font)) / 2, H * 0.62), label, font=font, fill=(255, 255, 255))
    png = out.with_suffix(".png")
    img.save(png)
    # slow zoom so the placeholder moves like a real clip
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(png),
                    "-vf", f"zoompan=z='1+0.0008*on':d={int(seconds * 30)}:s={W}x{H}:fps=30",
                    "-t", str(seconds), "-pix_fmt", "yuv420p", str(out)], check=True)
    return out


def main() -> None:
    clips_dir = OUT / "demo_clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    clips = [placeholder_clip(i, c, clips_dir / f"shot{i}.mp4") for i, (_, _, c) in enumerate(SHOTS)]
    for lang, idx in (("en", 0), ("es", 1)):
        segs = [Segment(clip, shot[idx], 6.5) for clip, shot in zip(clips, SHOTS)]
        path = assemble(segs, lang, OUT / f"demo_{lang}.mp4", hook=HOOK[lang])
        print("wrote", path)


if __name__ == "__main__":
    assert FONTS.exists()
    main()
