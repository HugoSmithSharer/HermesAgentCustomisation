from __future__ import annotations

from pathlib import Path
import sys
from typing import Any, Dict, Optional

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from utils.arm import arm_request, build_list_path, build_resource_id
from utils.polling import poll_long_running_operation
from utils.validators import (
    validate_required_value,
    validate_resource_group_name,
    validate_resource_group_name_for_delete,
    validate_update_body,
)


def list_resource_groups(subscription_id: str) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)

    response = arm_request("GET", build_list_path(subscription_id))
    response.raise_for_status()
    return response.json()


def get_resource_group(subscription_id: str, name: str) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)
    validate_resource_group_name(name)

    response = arm_request("GET", build_resource_id(subscription_id, name))

    if response.status_code == 404:
        return {"exists": False, "name": name}

    response.raise_for_status()
    payload = response.json()
    payload["exists"] = True
    return payload


def create_or_update_resource_group(
    subscription_id: str,
    name: str,
    location: str,
    tags: Optional[Dict[str, str]] = None,
    managed_by: Optional[str] = None,
) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)
    validate_resource_group_name(name)
    validate_required_value("location", location)

    body: Dict[str, Any] = {"location": location}
    if tags is not None:
        body["tags"] = tags
    if managed_by:
        body["managedBy"] = managed_by

    response = arm_request("PUT", build_resource_id(subscription_id, name), body)

    if response.status_code in (200, 201):
        return response.json()
    if response.status_code == 202:
        poll_long_running_operation(response)
        return get_resource_group(subscription_id, name)

    response.raise_for_status()
    return response.json()


def update_resource_group(
    subscription_id: str,
    name: str,
    tags: Optional[Dict[str, str]] = None,
    managed_by: Optional[str] = None,
) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)
    validate_resource_group_name(name)
    validate_update_body(tags=tags, managed_by=managed_by)

    existing = get_resource_group(subscription_id, name)
    if not existing.get("exists", True):
        raise FileNotFoundError(f"Resource Group '{name}' was not found.")

    body: Dict[str, Any] = {}
    if tags is not None:
        body["tags"] = tags
    if managed_by is not None:
        body["managedBy"] = managed_by

    response = arm_request("PATCH", build_resource_id(subscription_id, name), body)

    if response.status_code in (200, 201):
        return response.json()
    if response.status_code == 202:
        poll_long_running_operation(response)
        return get_resource_group(subscription_id, name)

    response.raise_for_status()
    return response.json()


def delete_resource_group(
    subscription_id: str,
    name: str,
    confirm: bool = False,
) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)
    validate_resource_group_name(name)
    validate_resource_group_name_for_delete(name)

    if not confirm:
        raise PermissionError("Deletion requires explicit confirmation.")

    existing = get_resource_group(subscription_id, name)
    if not existing.get("exists", True):
        return {
            "deleted": False,
            "reason": "ResourceNotFound",
            "name": name,
        }

    response = arm_request("DELETE", build_resource_id(subscription_id, name))

    if response.status_code in (200, 202, 204):
        if response.status_code == 202:
            poll_long_running_operation(response)
        return {"deleted": True, "name": name}

    response.raise_for_status()
    return {"deleted": False, "details": response.text}


__all__ = [
    "list_resource_groups",
    "get_resource_group",
    "create_or_update_resource_group",
    "update_resource_group",
    "delete_resource_group",
]