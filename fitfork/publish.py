"""Post finished videos to the brand accounts through treg.

Facebook works: each page has its own treg connection (facebook = FitFork, facebook-2 = TenedorFit).
Instagram is blocked on treg's side for now (Meta refuses publishing for its app).
"""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

from . import treg

FACEBOOK = {"en": ("facebook", "1501774129681875"), "es": ("facebook-2", "1503803789485192")}


def _call(conn: str, path: str, *args: str) -> dict:
    r = subprocess.run(["treg", "call", conn, path, *args], capture_output=True, text=True, timeout=600)
    data = json.loads(r.stdout or "{}")
    if "error" in data:
        raise RuntimeError(f"{conn} {path}: {data['error']}")
    return data


def post_facebook(video: Path, caption: str, lang: str, wait: bool = True) -> str:
    """Upload a Reel to the language's Facebook page and return its URL."""
    conn, page = FACEBOOK[lang]
    url = treg.host(video)  # must be under 30 MB
    vid = _call(conn, f"{page}/videos", "--method", "POST",
                "--data", json.dumps({"file_url": url, "description": caption}))["id"]
    while wait:
        status = _call(conn, vid, "-p", "fields=status")["status"]
        if status["video_status"] == "error":
            raise RuntimeError(f"Facebook could not process video {vid}: {status}")
        if status["video_status"] == "ready" and status["publishing_phase"]["status"] == "complete":
            break
        time.sleep(15)
    return f"https://www.facebook.com/reel/{vid}"
