"""Assemble generated clips into a finished 9:16 recipe video with FFmpeg."""

from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "brand" / "fonts"
ICON = ROOT / "brand" / "fitfork-icon.png"

W, H, FPS = 1080, 1920, 30
GREEN, CREAM, ORANGE = (30, 122, 76), (255, 246, 233), (255, 138, 61)

BRANDS = {
    "en": {"name": "Fit Fork", "follow": "Follow for a new recipe every day"},
    "es": {"name": "Tenedor Fit", "follow": "Síguenos: una receta nueva cada día"},
}


@dataclass
class Segment:
    clip: Path
    overlay: str
    duration: float


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), size)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= max_w or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def render_overlay(text: str, out: Path, hook: bool = False) -> Path:
    """Text card in the upper third, clear of the platforms' bottom and side buttons."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if text.strip():
        d = ImageDraw.Draw(img)
        font = _font("InterDisplay-Black.otf", 96 if hook else 68)
        lines = _wrap(d, text, font, 860)
        line_h = int(font.size * 1.15)
        pad_x, pad_y = 44, 30
        box_w = max(d.textlength(l, font=font) for l in lines) + 2 * pad_x
        box_h = line_h * len(lines) + 2 * pad_y
        x0, y0 = (W - box_w) / 2, 330
        bg, fg = (GREEN, CREAM) if hook else (CREAM, GREEN)
        d.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=36, fill=bg + (240,))
        for i, l in enumerate(lines):
            lw = d.textlength(l, font=font)
            d.text(((W - lw) / 2, y0 + pad_y + i * line_h - font.size * 0.08), l, font=font, fill=fg)
    img.save(out)
    return out


def render_end_card(lang: str, out: Path) -> Path:
    brand = BRANDS[lang]
    img = Image.new("RGB", (W, H), GREEN)
    icon = Image.open(ICON).convert("RGB").resize((520, 520))
    mask = Image.new("L", icon.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 519, 519], fill=255)
    ring = Image.new("RGB", (560, 560), CREAM)
    rmask = Image.new("L", ring.size, 0)
    ImageDraw.Draw(rmask).ellipse([0, 0, 559, 559], fill=255)
    img.paste(ring, ((W - 560) // 2, 520), rmask)
    img.paste(icon, ((W - 520) // 2, 540), mask)
    d = ImageDraw.Draw(img)
    name_font = _font("InterDisplay-Black.otf", 120)
    sub_font = _font("Inter-SemiBold.otf", 54)
    nw = d.textlength(brand["name"], font=name_font)
    d.text(((W - nw) / 2, 1160), brand["name"], font=name_font, fill=CREAM)
    for i, l in enumerate(_wrap(d, brand["follow"], sub_font, 900)):
        lw = d.textlength(l, font=sub_font)
        d.text(((W - lw) / 2, 1330 + i * 70), l, font=sub_font, fill=ORANGE)
    img.save(out)
    return out


def _run(args: list[str]) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


_ENCODE = ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS)]


def _clip_segment(clip: Path, overlay_png: Path, duration: float, out: Path) -> None:
    vf = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
          f"fps={FPS},setsar=1[v];[v][1:v]overlay=0:0")
    _run(["-i", str(clip), "-i", str(overlay_png), "-filter_complex", vf,
          "-t", f"{duration:.2f}", "-an", *_ENCODE, str(out)])


def _still_segment(png: Path, duration: float, out: Path) -> None:
    _run(["-loop", "1", "-i", str(png), "-vf", f"scale={W}:{H},setsar=1",
          "-t", f"{duration:.2f}", "-an", *_ENCODE, str(out)])


def assemble(segments: list[Segment], lang: str, out: Path,
             hook: str | None = None, music: Path | None = None,
             end_card_s: float = 3.0) -> Path:
    """Build the final video. The hook is drawn over the first segment."""
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        parts = []
        for i, seg in enumerate(segments):
            is_hook = i == 0 and bool(hook)
            png = render_overlay(hook if is_hook else seg.overlay, tmp / f"ov{i}.png", hook=is_hook)
            part = tmp / f"seg{i}.mp4"
            _clip_segment(seg.clip, png, seg.duration, part)
            parts.append(part)
        end = tmp / "end.mp4"
        _still_segment(render_end_card(lang, tmp / "end.png"), end_card_s, end)
        parts.append(end)

        listing = tmp / "list.txt"
        listing.write_text("".join(f"file '{p}'\n" for p in parts))
        video = tmp / "video.mp4"
        _run(["-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(video)])

        total = sum(s.duration for s in segments) + end_card_s
        if music:
            audio_in = ["-stream_loop", "-1", "-i", str(music)]
            af = f"volume=0.7,afade=t=in:d=0.5,afade=t=out:st={total - 2:.2f}:d=2"
        else:
            audio_in = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            af = "anull"
        _run(["-i", str(video), *audio_in, "-filter:a", af, "-map", "0:v", "-map", "1:a",
              "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.2f}",
              "-movflags", "+faststart", str(out)])
    return out
