from __future__ import annotations

import re
from typing import Any, Dict, Optional


def validate_required_value(name: str, value: Optional[str]) -> None:
    if value is None or not str(value).strip():
        raise ValueError(f"'{name}' is required.")


def validate_static_web_app_name(name: str) -> None:
    validate_required_value("name", name)
    if not re.fullmatch(r"[a-zA-Z0-9-]{2,60}", name):
        raise ValueError(
            "Static Web App name must be 2-60 characters and contain only letters, numbers, and hyphens."
        )


def validate_resource_group_for_delete(resource_group: str) -> None:
    blocked_patterns = [r"^prod", r"production", r"live"]
    if any(re.search(pattern, resource_group, re.IGNORECASE) for pattern in blocked_patterns):
        raise ValueError(
            f"Deletion is blocked for protected resource group '{resource_group}'."
        )


def validate_patch_body(
    patch_properties: Optional[Dict[str, Any]] = None,
    tags: Optional[Dict[str, str]] = None,
    sku: Optional[Dict[str, str]] = None,
) -> None:
    if not any((patch_properties, tags is not None, sku is not None)):
        raise ValueError("At least one patch field must be supplied.")