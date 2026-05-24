from __future__ import annotations

import re
from typing import Dict, Optional


def validate_required_value(name: str, value: Optional[str]) -> None:
    if value is None or not str(value).strip():
        raise ValueError(f"'{name}' is required.")


def validate_resource_group_name(name: str) -> None:
    validate_required_value("name", name)
    if not re.fullmatch(r"[A-Za-z0-9_\-\.\(\)]{1,90}", name):
        raise ValueError(
            "Resource Group name must be 1-90 characters and contain only letters, numbers, underscores, periods, parentheses, and hyphens."
        )


def validate_resource_group_name_for_delete(name: str) -> None:
    blocked_patterns = [r"^prod", r"production", r"live"]
    if any(re.search(pattern, name, re.IGNORECASE) for pattern in blocked_patterns):
        raise ValueError(
            f"Deletion is blocked for protected resource group '{name}'."
        )


def validate_update_body(
    tags: Optional[Dict[str, str]] = None,
    managed_by: Optional[str] = None,
) -> None:
    if tags is None and managed_by is None:
        raise ValueError("At least one patch field must be supplied.")