from __future__ import annotations

import json
import time
from typing import Any, Dict

from utils.auth import build_headers


def poll_long_running_operation(
    response: Any, timeout_seconds: int = 900
) -> Dict[str, Any]:
    try:
        import requests
    except ImportError as exc:
        raise RuntimeError(
            "requests is required to poll Azure ARM operations. Install dependencies from requirements.txt."
        ) from exc

    if response.status_code not in (200, 201, 202, 204):
        raise requests.HTTPError(response.text, response=response)

    async_url = response.headers.get("Azure-AsyncOperation") or response.headers.get("Location")
    if response.status_code != 202 and not async_url:
        if response.text:
            return response.json()
        return {"status": "Succeeded"}

    if not async_url:
        return {"status": "Accepted"}

    headers = build_headers()
    delay = 2
    started = time.time()

    while True:
        poll_response = requests.get(async_url, headers=headers, timeout=120)
        poll_response.raise_for_status()
        payload = poll_response.json() if poll_response.text else {"status": "Succeeded"}
        status = str(payload.get("status", "Succeeded"))

        if status.lower() in {"succeeded", "success"}:
            return payload
        if status.lower() in {"failed", "canceled", "cancelled"}:
            raise RuntimeError(f"Azure async operation failed: {json.dumps(payload)}")

        if time.time() - started > timeout_seconds:
            raise TimeoutError("Azure async operation timed out.")

        time.sleep(delay)
        delay = min(delay * 2, 30)
