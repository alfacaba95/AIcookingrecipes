"""Assemble generated clips into a finished 9:16 recipe video with FFmpeg."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "brand" / "fonts"
ICON = ROOT / "brand" / "fitfork-icon.png"

W, H, FPS = 1080, 1920, 30
GREEN, CREAM, ORANGE = (30, 122, 76), (255, 246, 233), (255, 138, 61)

BRANDS = {
    "en": {"name": "Fit Fork", "follow": "A new high-protein recipe every day",
           "cta": ["Like", "Save", "Share", "Follow"]},
    "es": {"name": "Tenedor Fit", "follow": "Una receta alta en proteína cada día",
           "cta": ["Like", "Guarda", "Comparte", "Síguenos"]},
}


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


def _cta_icon(d: ImageDraw.ImageDraw, kind: int, cx: float, cy: float, r: float, color) -> None:
    """Simple line icons: heart (like), bookmark (save), arrow (share), plus (follow)."""
    w = 9
    if kind == 0:
        d.ellipse([cx - r, cy - r * 0.75, cx, cy + r * 0.2], fill=color)
        d.ellipse([cx, cy - r * 0.75, cx + r, cy + r * 0.2], fill=color)
        d.polygon([(cx - r * 0.97, cy - r * 0.1), (cx + r * 0.97, cy - r * 0.1), (cx, cy + r * 0.95)], fill=color)
    elif kind == 1:
        d.polygon([(cx - r * 0.6, cy - r), (cx + r * 0.6, cy - r), (cx + r * 0.6, cy + r),
                   (cx, cy + r * 0.45), (cx - r * 0.6, cy + r)], fill=color)
    elif kind == 2:
        d.polygon([(cx + r, cy - r * 0.1), (cx + r * 0.05, cy - r * 0.9), (cx + r * 0.05, cy + r * 0.7)], fill=color)
        d.line([(cx - r * 0.9, cy + r * 0.85), (cx - r * 0.9, cy + r * 0.25), (cx - r * 0.5, cy - r * 0.1),
                (cx + r * 0.2, cy - r * 0.1)], fill=color, width=w * 2, joint="curve")
    else:
        d.rounded_rectangle([cx - w * 1.2, cy - r, cx + w * 1.2, cy + r], radius=w, fill=color)
        d.rounded_rectangle([cx - r, cy - w * 1.2, cx + r, cy + w * 1.2], radius=w, fill=color)


def render_end_card(lang: str, out: Path) -> Path:
    """Logo, brand name, then the call to action: like, save, share, follow."""
    brand = BRANDS[lang]
    img = Image.new("RGB", (W, H), GREEN)
    icon = Image.open(ICON).convert("RGB").resize((420, 420))
    mask = Image.new("L", icon.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 419, 419], fill=255)
    ring = Image.new("RGB", (456, 456), CREAM)
    rmask = Image.new("L", ring.size, 0)
    ImageDraw.Draw(rmask).ellipse([0, 0, 455, 455], fill=255)
    img.paste(ring, ((W - 456) // 2, 330), rmask)
    img.paste(icon, ((W - 420) // 2, 348), mask)
    d = ImageDraw.Draw(img)
    name_font = _font("InterDisplay-Black.otf", 120)
    sub_font = _font("Inter-SemiBold.otf", 50)
    nw = d.textlength(brand["name"], font=name_font)
    d.text(((W - nw) / 2, 840), brand["name"], font=name_font, fill=CREAM)
    for i, l in enumerate(_wrap(d, brand["follow"], sub_font, 900)):
        lw = d.textlength(l, font=sub_font)
        d.text(((W - lw) / 2, 1000 + i * 64), l, font=sub_font, fill=CREAM)
    # Four call-to-action buttons in a row, the last one (follow) highlighted.
    label_font = _font("Inter-Bold.otf", 40)
    n, gap, top = len(brand["cta"]), 24, 1180
    bw = (W - 2 * 70 - gap * (n - 1)) / n
    for i, label in enumerate(brand["cta"]):
        x0 = 70 + i * (bw + gap)
        bg, fg = (ORANGE, CREAM) if i == n - 1 else (CREAM, GREEN)
        d.rounded_rectangle([x0, top, x0 + bw, top + 230], radius=36, fill=bg)
        _cta_icon(d, i, x0 + bw / 2, top + 82, 44, fg)
        lw = d.textlength(label, font=label_font)
        d.text((x0 + (bw - lw) / 2, top + 150), label, font=label_font, fill=fg)
    img.save(out)
    return out


def render_cover(image: Path, hook_png: Path, out: Path, lang: str = "en") -> Path:
    """Thumbnail for every platform: the hook (finished dish, dish name, protein badge) plus a "Save this" button,
    kept inside the 3:4 area that Instagram's profile grid shows."""
    im = _compose(image, hook_png).convert("RGBA")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _save_button(ImageDraw.Draw(layer), 1470, LABELS[lang]["save"])
    im.alpha_composite(layer)
    im.convert("RGB").save(out, quality=92)
    return out


def _pill(d: ImageDraw.ImageDraw, x: float, y: float, text: str, bg, fg, clock: bool = False) -> float:
    """Draw a rounded badge; returns its width. clock=True adds a small clock icon."""
    font = _font("Inter-Bold.otf", 50)
    icon = 56 if clock else 0
    w = d.textlength(text, font=font) + 64 + icon
    d.rounded_rectangle([x, y, x + w, y + 84], radius=42, fill=bg)
    if clock:
        cx, cy, r = x + 32 + 21, y + 42, 21
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=fg, width=5)
        d.line([cx, cy, cx, cy - 13], fill=fg, width=5)
        d.line([cx, cy, cx + 10, cy], fill=fg, width=5)
    d.text((x + 32 + icon, y + 12), text, font=font, fill=fg)
    return w


def _badges(d: ImageDraw.ImageDraw, y: float, protein: str, time: str) -> None:
    font = _font("Inter-Bold.otf", 50)
    w1 = d.textlength(protein, font=font) + 64
    w2 = d.textlength(time, font=font) + 64 + 56
    x = (W - (w1 + 24 + w2)) / 2
    _pill(d, x, y, protein, ORANGE + (255,), CREAM)
    _pill(d, x + w1 + 24, y, time, CREAM + (245,), GREEN, clock=True)


def render_hook(title: str, protein: str, out: Path) -> Path:
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = _font("InterDisplay-Black.otf", 88)
    lines = _wrap(d, title, font, 880)
    line_h = int(font.size * 1.12)
    box_w = max(d.textlength(l, font=font) for l in lines) + 88
    box_h = line_h * len(lines) + 60
    x0, y0 = (W - box_w) / 2, 300
    d.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=36, fill=GREEN + (240,))
    for i, l in enumerate(lines):
        d.text(((W - d.textlength(l, font=font)) / 2, y0 + 30 + i * line_h - 7), l, font=font, fill=CREAM)
    font_b = _font("Inter-Bold.otf", 50)
    _pill(d, (W - d.textlength(protein, font=font_b) - 64) / 2, y0 + box_h + 28, protein, ORANGE + (255,), CREAM)
    img.save(out)
    return out


LABELS = {
    "en": {"ingredients": "Ingredients", "per": "Per serving", "kcal": "calories", "protein": "protein",
           "carbs": "carbs", "fat": "fat", "full": "Full recipe in the caption", "save": "Save this"},
    "es": {"ingredients": "Ingredientes", "per": "Por porción", "kcal": "calorías", "protein": "proteína",
           "carbs": "carbohidratos", "fat": "grasa", "full": "Receta completa en la descripción", "save": "Guárdala"},
}


def render_ingredient_card(lang: str, items: list[str], servings: str, time: str, out: Path) -> Path:
    """Cream card over the lower part of the flat-lay, clear of the platforms' buttons."""
    lab = LABELS[lang]
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    head = _font("InterDisplay-Black.otf", 72)
    meta = _font("Inter-Bold.otf", 40)
    size = 42 if len(items) <= 10 else 38
    body = _font("Inter-SemiBold.otf", size)
    lines = []
    for it in items:
        wrapped = _wrap(d, it, body, 820)
        lines += [("• " if i == 0 else "  ") + l for i, l in enumerate(wrapped)]
    line_h = int(size * 1.32)
    card_h = 70 + 80 + 64 + 30 + line_h * len(lines) + 50
    x0, x1 = 70, W - 70
    y0 = min(540, 1450 - card_h - 110)
    d.rounded_rectangle([x0, y0, x1, y0 + card_h], radius=40, fill=CREAM + (244,))
    d.text((x0 + 56, y0 + 50), lab["ingredients"], font=head, fill=GREEN)
    d.text((x0 + 56, y0 + 150), f"{servings}  ·  {time}", font=meta, fill=ORANGE)
    for i, l in enumerate(lines):
        d.text((x0 + 56, y0 + 244 + i * line_h), l, font=body, fill=(40, 52, 45))
    _save_button(d, y0 + card_h + 26, lab["save"])
    img.save(out)
    return out


def _save_button(d: ImageDraw.ImageDraw, y: float, text: str) -> None:
    """Orange 'Save this' pill with a bookmark icon."""
    font = _font("InterDisplay-Black.otf", 56)
    w = d.textlength(text, font=font) + 64 + 52
    x = (W - w) / 2
    d.rounded_rectangle([x, y, x + w, y + 96], radius=48, fill=ORANGE + (255,))
    bx, by = x + 34, y + 24
    d.polygon([(bx, by), (bx + 30, by), (bx + 30, by + 48), (bx + 15, by + 36), (bx, by + 48)], fill=CREAM)
    d.text((x + 32 + 52, y + 14), text, font=font, fill=CREAM)


def render_recap(lang: str, title: str, macros: dict, servings: str, time: str, out: Path) -> Path:
    """Recipe recap with macros per serving, over a dimmed shot of the finished dish."""
    lab = LABELS[lang]
    img = Image.new("RGBA", (W, H), (0, 0, 0, 110))
    d = ImageDraw.Draw(img)
    x0, x1, y0 = 80, W - 80, 380
    tfont = _font("InterDisplay-Black.otf", 66)
    tlines = _wrap(d, title, tfont, x1 - x0 - 100)
    card_h = 60 + len(tlines) * 76 + 30 + 60 + 2 * 230 + 20 + 110 + 50
    d.rounded_rectangle([x0, y0, x1, y0 + card_h], radius=44, fill=CREAM + (250,))
    y = y0 + 54
    for l in tlines:
        d.text(((W - d.textlength(l, font=tfont)) / 2, y), l, font=tfont, fill=GREEN)
        y += 76
    y += 24
    sfont = _font("Inter-Bold.otf", 42)
    sub = f"{lab['per']}  ·  {servings}  ·  {time}"
    d.text(((W - d.textlength(sub, font=sfont)) / 2, y), sub, font=sfont, fill=ORANGE)
    y += 80
    tiles = [(f"{macros['calories']}", lab["kcal"]), (f"{macros['protein_g']} g", lab["protein"]),
             (f"{macros['carbs_g']} g", lab["carbs"]), (f"{macros['fat_g']} g", lab["fat"])]
    tw, th, gap = (x1 - x0 - 100 - 30) / 2, 210, 30
    big, small = _font("InterDisplay-Black.otf", 84), _font("Inter-SemiBold.otf", 40)
    for i, (num, name) in enumerate(tiles):
        tx = x0 + 50 + (i % 2) * (tw + gap)
        ty = y + (i // 2) * (th + 20)
        fill = GREEN if i == 1 else (233, 242, 228)
        fg_num, fg_lab = (CREAM, CREAM) if i == 1 else (GREEN, (70, 90, 78))
        d.rounded_rectangle([tx, ty, tx + tw, ty + th], radius=30, fill=fill)
        d.text((tx + (tw - d.textlength(num, font=big)) / 2, ty + 28), num, font=big, fill=fg_num)
        d.text((tx + (tw - d.textlength(name, font=small)) / 2, ty + 138), name, font=small, fill=fg_lab)
    y += 2 * (th + 20) + 40
    ffont = _font("Inter-SemiBold.otf", 40)
    d.text(((W - d.textlength(lab["full"], font=ffont)) / 2, y), lab["full"], font=ffont, fill=(70, 90, 78))
    img.save(out)
    return out


def _run(args: list[str]) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def _duration(path: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                        str(path)], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


_ENCODE = ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS)]
_FIT = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"


def clip_part(clip: Path, overlay_png: Path, duration: float, out: Path, speed: bool = True) -> Path:
    """A generated clip with the overlay on top. speed=True speeds it up (Tasty-style) to fit the duration;
    speed=False plays it at real speed and cuts it (for steam and other slow, natural motion)."""
    factor = duration / _duration(clip) if speed else 1.0
    vf = f"[0:v]setpts={factor:.4f}*PTS,{_FIT},fps={FPS}[v];[v][1:v]overlay=0:0"
    _run(["-i", str(clip), "-i", str(overlay_png), "-filter_complex", vf,
          "-t", f"{duration:.2f}", "-an", *_ENCODE, str(out)])
    return out


def still_part(image: Path, overlay_png: Path | None, duration: float, out: Path,
               zoom: float = 0.07) -> Path:
    """A photo with a slow push-in, with an optional overlay on top."""
    n = max(1, round(duration * FPS))
    vf = (f"[0:v]scale={2 * W}:{2 * H}:force_original_aspect_ratio=increase,crop={2 * W}:{2 * H},"
          f"zoompan=z='1+{zoom}*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={FPS},"
          f"setsar=1[v]")
    inputs = ["-loop", "1", "-i", str(image)]
    if overlay_png:
        inputs += ["-i", str(overlay_png)]
        vf += ";[v][1:v]overlay=0:0[o]"
        last = "[o]"
    else:
        last = "[v]"
    _run([*inputs, "-filter_complex", vf, "-map", last, "-frames:v", str(n), "-an", *_ENCODE, str(out)])
    return out


def _compose(image: Path, overlay_png: Path) -> Image.Image:
    im = Image.open(image).convert("RGBA")
    scale = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    left, top = (im.width - W) // 2, (im.height - H) // 2
    im = im.crop((left, top, left + W, top + H))
    im.alpha_composite(Image.open(overlay_png).convert("RGBA"))
    return im.convert("RGB")


def build_part(images: list[Path], overlays: list[Path], per: float, out: Path, fade: float = 0.25) -> Path:
    """Plating stop-motion: a locked camera, each stage cross-fading into the next."""
    with tempfile.TemporaryDirectory() as tmp:
        frames = []
        for i, (im, ov) in enumerate(zip(images, overlays)):
            f = Path(tmp) / f"f{i}.png"
            _compose(im, ov).save(f)
            frames.append(f)
        last_hold = per + 0.6
        args, chain = [], ""
        for i, f in enumerate(frames):
            hold = (last_hold if i == len(frames) - 1 else per) + fade
            args += ["-loop", "1", "-t", f"{hold:.2f}", "-i", str(f)]
        prev = "[0:v]"
        for i in range(1, len(frames)):
            chain += f"{prev}[{i}:v]xfade=transition=fade:duration={fade}:offset={i * per:.2f}[x{i}];"
            prev = f"[x{i}]"
        chain += f"{prev}fps={FPS},setsar=1[out]"
        _run([*args, "-filter_complex", chain, "-map", "[out]", "-an", *_ENCODE, str(out)])
    return out


def card_part(png: Path, duration: float, out: Path) -> Path:
    _run(["-loop", "1", "-i", str(png), "-vf", f"scale={W}:{H},setsar=1",
          "-t", f"{duration:.2f}", "-an", *_ENCODE, str(out)])
    return out


FINISH = "eq=contrast=1.03:saturation=0.94,noise=alls=5:allf=t+u"  # one camera look: gentle grade + film grain


def join(parts: list[Path], out: Path, music: Path | None = None,
         sfx: list[tuple[float, Path, float]] = ()) -> Path:
    """Concatenate the parts, add the film finish, lay the music under them and mix in clip sounds.

    sfx: (start time in the video, clip with audio, speed factor) for sounds like a sizzle."""
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        listing = Path(tmp) / "list.txt"
        listing.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
        video = Path(tmp) / "video.mp4"
        _run(["-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(video)])
        total = _duration(video)
        if music:
            inputs = ["-stream_loop", "-1", "-i", str(music)]
            chain = f"[1:a]volume=0.55,afade=t=in:d=0.3,afade=t=out:st={total - 1.5:.2f}:d=1.5[m]"
        else:
            inputs = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            chain = "[1:a]anull[m]"
        mix = ["[m]"]
        for k, (start, clip, speed) in enumerate(sfx):
            inputs += ["-i", str(clip)]
            idx = k + 2
            tempo = min(max(speed, 0.5), 2.0)
            chain += (f";[{idx}:a]atempo={tempo:.3f},volume=1.4,afade=t=in:d=0.15,"
                      f"adelay={int(start * 1000)}:all=1[s{k}]")
            mix.append(f"[s{k}]")
        if len(mix) > 1:
            chain += f";{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=first[a]"
        else:
            chain += ";[m]anull[a]"
        _run(["-i", str(video), *inputs, "-filter_complex", chain + f";[0:v]{FINISH}[v]",
              "-map", "[v]", "-map", "[a]", *_ENCODE, "-c:a", "aac", "-b:a", "192k",
              "-t", f"{total:.2f}", "-movflags", "+faststart", str(out)])
    return out
