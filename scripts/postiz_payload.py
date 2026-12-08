"""Print the Postiz post list for a plan (for integrationSchedulePostTool).

Usage: python scripts/postiz_payload.py plans/<slug>.json VIDEO_EN VIDEO_ES COVER_EN COVER_ES [--skip ig-en]
VIDEO_* and COVER_* are Postiz media paths (uploadFromUrlTool). COVER_* may be given as id=path for YouTube.
"""
import argparse
import html
import json
from datetime import datetime, timezone

CHANNELS = {
    "en": {"facebook": "cmxdhqi8d00xspn08a1qzn8zk", "instagram": "cmxdhpz7w00xcpn08pbuxv39j", "youtube": "cmxdhnzzp00k0po07orx5d22p"},
    "es": {"facebook": "cmxdhs0jo00pynt07o369fn3s", "instagram": "cmxdhn51z00j9po07y8lr8wrr", "youtube": "cmxdhoewz00w5pn08b52t1839"},
}
SHORT = {"facebook": "fb", "instagram": "ig", "youtube": "yt"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("plan"); ap.add_argument("video_en"); ap.add_argument("video_es")
    ap.add_argument("cover_en"); ap.add_argument("cover_es")
    ap.add_argument("--skip", nargs="*", default=[], help="e.g. ig-en")
    a = ap.parse_args()
    p = json.load(open(a.plan))
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    h = lambda t: "".join(f"<p>{html.escape(l, quote=False)}</p>" for l in t.split("\n"))  # noqa: E731
    out = []
    for lang in ("en", "es"):
        c = p[f"copy_{lang}"]
        video = getattr(a, f"video_{lang}")
        cover_id, _, cover = getattr(a, f"cover_{lang}").rpartition("=")
        media = {"path": video, "thumbnail": cover}
        posts = {
            "facebook": (c["facebook_caption"], [{"key": "post_type", "value": "post"}, {"key": "title", "value": p[f"hook_{lang}"]}]),
            "instagram": (c["instagram_caption"], [{"key": "post_type", "value": "post"}, {"key": "made_with_ai", "value": True}]),
            "youtube": (c["youtube_description"], [{"key": "title", "value": c["youtube_title"]}, {"key": "type", "value": "public"},
                                                   {"key": "selfDeclaredMadeForKids", "value": "no"}, {"key": "made_with_ai", "value": True}]
                        + ([{"key": "thumbnail", "value": {"id": cover_id, "path": cover}}] if cover_id else [])),
        }
        for plat, (text, settings) in posts.items():
            if f"{SHORT[plat]}-{lang}" in a.skip:
                continue
            out.append({"integrationId": CHANNELS[lang][plat], "isPremium": False, "date": now, "shortLink": False,
                        "type": "now", "settings": settings,
                        # YouTube errors on any custom thumbnail until the channel is phone-verified: only send one with an id
                        "postsAndComments": [{"attachments": [media if plat != "youtube" or cover_id else {"path": video}],
                                              "content": h(text)}]})
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
