from __future__ import annotations

import re
from typing import Any, Dict, List, Optional


def validate_required_value(name: str, value: Optional[str]) -> None:
    if value is None or not str(value).strip():
        raise ValueError(f"'{name}' is required.")


def validate_cosmos_db_account_name(name: str) -> None:
    validate_required_value("name", name)
    if not re.fullmatch(r"[a-z0-9-]{3,44}", name):
        raise ValueError(
            "Cosmos DB account name must be 3-44 characters and contain only lowercase letters, numbers, and hyphens."
        )


def validate_resource_group_for_delete(resource_group: str) -> None:
    blocked_patterns = [r"^prod", r"production", r"live"]
    if any(
        re.search(pattern, resource_group, re.IGNORECASE)
        for pattern in blocked_patterns
    ):
        raise ValueError(
            f"Deletion is blocked for protected resource group '{resource_group}'."
        )


def normalize_locations(
    primary_location: str, locations: Optional[List[Dict[str, Any]]] = None
) -> List[Dict[str, Any]]:
    validate_required_value("location", primary_location)

    if locations is None:
        return [{"locationName": primary_location, "failoverPriority": 0}]

    if not locations:
        raise ValueError("'locations' must contain at least one region definition.")

    seen_priorities = set()
    normalized: List[Dict[str, Any]] = []

    for item in locations:
        if not isinstance(item, dict):
            raise ValueError("Each item in 'locations' must be an object.")
        location_name = item.get("locationName")
        failover_priority = item.get("failoverPriority")
        validate_required_value("locationName", location_name)
        if not isinstance(failover_priority, int) or failover_priority < 0:
            raise ValueError(
                "Each location must define a non-negative integer 'failoverPriority'."
            )
        if failover_priority in seen_priorities:
            raise ValueError("Each location must use a unique 'failoverPriority'.")
        seen_priorities.add(failover_priority)
        normalized.append(dict(item))

    if 0 not in seen_priorities:
        raise ValueError("At least one location must have 'failoverPriority' set to 0.")

    return normalized


def validate_patch_body(
    patch_properties: Optional[Dict[str, Any]] = None,
    tags: Optional[Dict[str, str]] = None,
) -> None:
    if not any((patch_properties, tags is not None)):
        raise ValueError("At least one patch field must be supplied.")
