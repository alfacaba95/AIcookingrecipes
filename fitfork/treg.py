"""Minimal treg.to HTTP client.

In the cloud environment the network proxy injects the real X-Treg-Token for treg.to,
so the value here is a placeholder. Elsewhere, set TREG_TOKEN.
"""

from __future__ import annotations

import os
import time

import requests

BASE = "https://treg.to/call/"


def _headers() -> dict:
    return {"X-Treg-Token": os.environ.get("TREG_TOKEN", "placeholder")}


def call(tool: str, method: str = "GET", params: dict | None = None, json: dict | None = None,
         timeout: float = 300) -> requests.Response:
    for attempt in range(8):
        resp = requests.request(method, BASE + tool, params=params, json=json,
                                headers=_headers(), timeout=timeout)
        if resp.status_code != 429:
            break
        time.sleep(5 * (attempt + 1))  # the provider's rate limit; wait and retry
    if resp.status_code >= 400:
        raise RuntimeError(f"treg {tool} -> HTTP {resp.status_code}: {resp.text[:500]}")
    return resp


def await_task(status_tool: str, task_id: str, every: float = 20, limit: float = 1200) -> dict:
    deadline = time.time() + limit
    while time.time() < deadline:
        task = call(status_tool, params={"id": task_id}).json()
        status = task.get("status")
        if status in ("completed", "succeeded"):
            return task
        if status in ("failed", "cancelled", "canceled", "expired"):
            raise RuntimeError(f"task {task_id} {status}: {task}")
        time.sleep(every)
    raise TimeoutError(f"task {task_id} still running after {limit}s")


def host(path, max_side: int | None = None) -> str:
    """Publish a local image/audio/video at a public URL for 7 days (free), for tools that take image_urls.

    treg allows about 300 MB of hosting a day, so each file is hosted once (URLs are cached for 6 days,
    keyed by its content) and references can be shrunk first with max_side (e.g. 1280 px).
    """
    import hashlib
    import io
    import json
    import time
    from pathlib import Path
    path = Path(path)
    data = path.read_bytes()
    ctype = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
             ".mp4": "video/mp4", ".mp3": "audio/mpeg"}[path.suffix.lower()]
    if max_side and ctype.startswith("image/"):
        from PIL import Image
        im = Image.open(io.BytesIO(data)).convert("RGB")
        im.thumbnail((max_side, max_side))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=88)
        data, ctype = buf.getvalue(), "image/jpeg"
    key = hashlib.sha256(data).hexdigest()
    cache_file = Path(__file__).resolve().parent.parent / "output" / ".hosted.json"
    cache = json.loads(cache_file.read_text()) if cache_file.exists() else {}
    hit = cache.get(key)
    if hit and time.time() - hit["at"] < 6 * 86400:
        return hit["url"]
    resp = requests.post("https://treg.to/media", data=data,
                         headers={**_headers(), "Content-Type": ctype}, timeout=300)
    if resp.status_code >= 400:
        raise RuntimeError(f"treg host -> HTTP {resp.status_code}: {resp.text[:300]}")
    url = resp.json()["url"]
    cache[key] = {"url": url, "at": time.time()}
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(cache))
    return url
