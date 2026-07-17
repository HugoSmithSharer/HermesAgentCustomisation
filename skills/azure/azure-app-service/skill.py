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
    validate_app_service_name,
    validate_patch_body,
    validate_required_value,
    validate_resource_group_for_delete,
)


def list_app_services(subscription_id: str, resource_group: Optional[str] = None) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)

    if resource_group:
        path = (
            f"/subscriptions/{subscription_id}"
            f"/resourceGroups/{resource_group}"
            f"/providers/Microsoft.Web/sites"
        )
    else:
        path = f"/subscriptions/{subscription_id}/providers/Microsoft.Web/sites"

    response = arm_request("GET", path)
    response.raise_for_status()
    return response.json()


def get_app_service(subscription_id: str, resource_group: str, name: str) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)
    validate_required_value("resource_group", resource_group)
    validate_app_service_name(name)

    path = build_resource_id(subscription_id, resource_group, name)
    response = arm_request("GET", path)

    if response.status_code == 404:
        return {"exists": False, "name": name, "resourceGroup": resource_group}

    response.raise_for_status()
    payload = response.json()
    payload["exists"] = True
    return payload


def create_or_update_app_service(
    subscription_id: str,
    resource_group: str,
    name: str,
    location: str,
    server_farm_id: str,
    kind: Optional[str] = None,
    tags: Optional[Dict[str, str]] = None,
    https_only: Optional[bool] = None,
    client_affinity_enabled: Optional[bool] = None,
    site_config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)
    validate_required_value("resource_group", resource_group)
    validate_required_value("location", location)
    validate_required_value("server_farm_id", server_farm_id)
    validate_app_service_name(name)

    properties: Dict[str, Any] = {"serverFarmId": server_farm_id}
    if https_only is not None:
        properties["httpsOnly"] = https_only
    if client_affinity_enabled is not None:
        properties["clientAffinityEnabled"] = client_affinity_enabled
    if site_config is not None:
        properties["siteConfig"] = site_config

    body: Dict[str, Any] = {
        "location": location,
        "properties": properties,
    }

    if kind:
        body["kind"] = kind
    if tags:
        body["tags"] = tags

    path = build_resource_id(subscription_id, resource_group, name)
    response = arm_request("PUT", path, body)

    if response.status_code in (200, 201):
        return response.json()
    if response.status_code == 202:
        poll_long_running_operation(response)
        return get_app_service(subscription_id, resource_group, name)
    if response.status_code == 409:
        return {"status": "Conflict", "error": extract_arm_error(response)}

    response.raise_for_status()
    return response.json()


def update_app_service(
    subscription_id: str,
    resource_group: str,
    name: str,
    patch_properties: Optional[Dict[str, Any]] = None,
    tags: Optional[Dict[str, str]] = None,
    kind: Optional[str] = None,
) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)
    validate_required_value("resource_group", resource_group)
    validate_app_service_name(name)
    validate_patch_body(patch_properties, tags, kind)

    existing = get_app_service(subscription_id, resource_group, name)
    if not existing.get("exists", True):
        raise FileNotFoundError(
            f"App Service '{name}' was not found in resource group '{resource_group}'."
        )

    body: Dict[str, Any] = {}
    if patch_properties:
        body["properties"] = patch_properties
    if tags is not None:
        body["tags"] = tags
    if kind is not None:
        body["kind"] = kind

    path = build_resource_id(subscription_id, resource_group, name)
    response = arm_request("PATCH", path, body)

    if response.status_code in (200, 201):
        return response.json()
    if response.status_code == 202:
        poll_long_running_operation(response)
        return get_app_service(subscription_id, resource_group, name)

    response.raise_for_status()
    return response.json()


def delete_app_service(
    subscription_id: str,
    resource_group: str,
    name: str,
    confirm: bool = False,
) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)
    validate_required_value("resource_group", resource_group)
    validate_app_service_name(name)
    validate_resource_group_for_delete(resource_group)

    if not confirm:
        raise PermissionError("Deletion requires explicit confirmation.")

    existing = get_app_service(subscription_id, resource_group, name)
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
    "list_app_services",
    "get_app_service",
    "create_or_update_app_service",
    "update_app_service",
    "delete_app_service",
]
