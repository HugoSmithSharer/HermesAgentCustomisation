from __future__ import annotations

import time
from typing import Any, Dict, Optional

from utils.auth import build_headers


ARM_BASE = "https://management.azure.com"
API_VERSION = "2024-05-15"
TRANSIENT_STATUSES = {429, 500, 502, 503, 504}


def build_resource_id(subscription_id: str, resource_group: str, name: str) -> str:
    return (
        f"/subscriptions/{subscription_id}"
        f"/resourceGroups/{resource_group}"
        f"/providers/Microsoft.DocumentDB/databaseAccounts/{name}"
    )


def build_url(path: str, api_version: str = API_VERSION) -> str:
    return f"{ARM_BASE}{path}?api-version={api_version}"


def extract_arm_error(response: Any) -> Dict[str, Any]:
    try:
        payload = response.json()
    except ValueError:
        return {"status": response.status_code, "message": response.text}

    error = payload.get("error", {})
    return {
        "status": response.status_code,
        "code": error.get("code"),
        "message": error.get("message"),
        "details": error.get("details", []),
    }


def arm_request(
    method: str,
    path: str,
    body: Optional[Dict[str, Any]] = None,
    timeout: int = 120,
    max_retries: int = 3,
) -> Any:
    try:
        import requests
    except ImportError as exc:
        raise RuntimeError(
            "requests is required to call Azure ARM APIs. Install dependencies from requirements.txt."
        ) from exc

    last_response: Optional[Any] = None

    for attempt in range(max_retries + 1):
        response = requests.request(
            method=method,
            url=build_url(path),
            headers=build_headers(),
            json=body,
            timeout=timeout,
        )
        last_response = response

        if response.status_code not in TRANSIENT_STATUSES or attempt == max_retries:
            return response

        retry_after = response.headers.get("Retry-After")
        if retry_after and retry_after.isdigit():
            sleep_seconds = int(retry_after)
        else:
            sleep_seconds = min(2**attempt, 30)
        time.sleep(sleep_seconds)

    return last_response
