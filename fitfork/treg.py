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
