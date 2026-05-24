from __future__ import annotations

from pathlib import Path
import sys
from typing import Any, Dict, Optional

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from utils.arm import arm_request, build_resource_id, extract_arm_error
from utils.polling import poll_long_running_operation
from utils.validators import (
    validate_patch_body,
    validate_required_value,
    validate_resource_group_for_delete,
    validate_static_web_app_name,
)


def list_static_web_apps(subscription_id: str, resource_group: Optional[str] = None) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)

    if resource_group:
        path = (
            f"/subscriptions/{subscription_id}"
            f"/resourceGroups/{resource_group}"
            f"/providers/Microsoft.Web/staticSites"
        )
    else:
        path = f"/subscriptions/{subscription_id}/providers/Microsoft.Web/staticSites"

    response = arm_request("GET", path)
    response.raise_for_status()
    return response.json()


def get_static_web_app(subscription_id: str, resource_group: str, name: str) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)
    validate_required_value("resource_group", resource_group)
    validate_static_web_app_name(name)

    path = build_resource_id(subscription_id, resource_group, name)
    response = arm_request("GET", path)

    if response.status_code == 404:
        return {"exists": False, "name": name, "resourceGroup": resource_group}

    response.raise_for_status()
    payload = response.json()
    payload["exists"] = True
    return payload


def create_or_update_static_web_app(
    subscription_id: str,
    resource_group: str,
    name: str,
    location: str,
    repository_url: str,
    branch: str,
    sku_name: str = "Free",
    sku_tier: str = "Free",
    tags: Optional[Dict[str, str]] = None,
    repository_token: Optional[str] = None,
    provider: Optional[str] = None,
    allow_config_file_updates: Optional[bool] = None,
) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)
    validate_required_value("resource_group", resource_group)
    validate_required_value("location", location)
    validate_required_value("repository_url", repository_url)
    validate_required_value("branch", branch)
    validate_static_web_app_name(name)

    body: Dict[str, Any] = {
        "location": location,
        "sku": {"name": sku_name, "tier": sku_tier},
        "properties": {
            "repositoryUrl": repository_url,
            "branch": branch,
        },
    }

    if tags:
        body["tags"] = tags
    if repository_token:
        body["properties"]["repositoryToken"] = repository_token
    if provider:
        body["properties"]["provider"] = provider
    if allow_config_file_updates is not None:
        body["properties"]["allowConfigFileUpdates"] = allow_config_file_updates

    path = build_resource_id(subscription_id, resource_group, name)
    response = arm_request("PUT", path, body)

    if response.status_code in (200, 201):
        return response.json()
    if response.status_code == 202:
        poll_long_running_operation(response)
        return get_static_web_app(subscription_id, resource_group, name)
    if response.status_code == 409:
        return {"status": "Conflict", "error": extract_arm_error(response)}

    response.raise_for_status()
    return response.json()


def update_static_web_app(
    subscription_id: str,
    resource_group: str,
    name: str,
    patch_properties: Optional[Dict[str, Any]] = None,
    tags: Optional[Dict[str, str]] = None,
    sku: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)
    validate_required_value("resource_group", resource_group)
    validate_static_web_app_name(name)
    validate_patch_body(patch_properties, tags, sku)

    existing = get_static_web_app(subscription_id, resource_group, name)
    if not existing.get("exists", True):
        raise FileNotFoundError(
            f"Static Web App '{name}' was not found in resource group '{resource_group}'."
        )

    body: Dict[str, Any] = {}
    if patch_properties:
        body["properties"] = patch_properties
    if tags is not None:
        body["tags"] = tags
    if sku is not None:
        body["sku"] = sku

    path = build_resource_id(subscription_id, resource_group, name)
    response = arm_request("PATCH", path, body)

    if response.status_code in (200, 201):
        return response.json()
    if response.status_code == 202:
        poll_long_running_operation(response)
        return get_static_web_app(subscription_id, resource_group, name)

    response.raise_for_status()
    return response.json()


def delete_static_web_app(
    subscription_id: str,
    resource_group: str,
    name: str,
    confirm: bool = False,
) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)
    validate_required_value("resource_group", resource_group)
    validate_static_web_app_name(name)
    validate_resource_group_for_delete(resource_group)

    if not confirm:
        raise PermissionError("Deletion requires explicit confirmation.")

    existing = get_static_web_app(subscription_id, resource_group, name)
    if not existing.get("exists", True):
        return {
            "deleted": False,
            "reason": "ResourceNotFound",
            "name": name,
            "resourceGroup": resource_group,
        }

    path = build_resource_id(subscription_id, resource_group, name)
    response = arm_request("DELETE", path)

    if response.status_code in (200, 202, 204):
        if response.status_code == 202:
            poll_long_running_operation(response)
        return {
            "deleted": True,
            "name": name,
            "resourceGroup": resource_group,
        }

    response.raise_for_status()
    return {"deleted": False, "details": response.text}


__all__ = [
    "list_static_web_apps",
    "get_static_web_app",
    "create_or_update_static_web_app",
    "update_static_web_app",
    "delete_static_web_app",
]