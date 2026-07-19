from __future__ import annotations

from pathlib import Path
import sys
from typing import Any, Dict, List, Optional

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from utils.arm import arm_request, build_resource_id, extract_arm_error
from utils.polling import poll_long_running_operation
from utils.validators import (
    normalize_locations,
    validate_cosmos_db_account_name,
    validate_patch_body,
    validate_required_value,
    validate_resource_group_for_delete,
)


def list_cosmos_db_accounts(
    subscription_id: str, resource_group: Optional[str] = None
) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)

    if resource_group:
        path = (
            f"/subscriptions/{subscription_id}"
            f"/resourceGroups/{resource_group}"
            f"/providers/Microsoft.DocumentDB/databaseAccounts"
        )
    else:
        path = (
            f"/subscriptions/{subscription_id}"
            f"/providers/Microsoft.DocumentDB/databaseAccounts"
        )

    response = arm_request("GET", path)
    response.raise_for_status()
    return response.json()


def get_cosmos_db_account(
    subscription_id: str, resource_group: str, name: str
) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)
    validate_required_value("resource_group", resource_group)
    validate_cosmos_db_account_name(name)

    path = build_resource_id(subscription_id, resource_group, name)
    response = arm_request("GET", path)

    if response.status_code == 404:
        return {"exists": False, "name": name, "resourceGroup": resource_group}

    response.raise_for_status()
    payload = response.json()
    payload["exists"] = True
    return payload


def create_or_update_cosmos_db_account(
    subscription_id: str,
    resource_group: str,
    name: str,
    location: str,
    locations: Optional[List[Dict[str, Any]]] = None,
    database_account_offer_type: str = "Standard",
    kind: str = "GlobalDocumentDB",
    tags: Optional[Dict[str, str]] = None,
    public_network_access: Optional[str] = None,
    enable_automatic_failover: Optional[bool] = None,
    enable_free_tier: Optional[bool] = None,
    enable_multiple_write_locations: Optional[bool] = None,
    disable_local_auth: Optional[bool] = None,
    capabilities: Optional[List[Dict[str, Any]]] = None,
    consistency_policy: Optional[Dict[str, Any]] = None,
    backup_policy: Optional[Dict[str, Any]] = None,
    ip_rules: Optional[List[Dict[str, Any]]] = None,
    virtual_network_rules: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)
    validate_required_value("resource_group", resource_group)
    validate_required_value("location", location)
    validate_required_value(
        "database_account_offer_type", database_account_offer_type
    )
    validate_cosmos_db_account_name(name)

    properties: Dict[str, Any] = {
        "databaseAccountOfferType": database_account_offer_type,
        "locations": normalize_locations(location, locations),
    }
    if public_network_access is not None:
        properties["publicNetworkAccess"] = public_network_access
    if enable_automatic_failover is not None:
        properties["enableAutomaticFailover"] = enable_automatic_failover
    if enable_free_tier is not None:
        properties["enableFreeTier"] = enable_free_tier
    if enable_multiple_write_locations is not None:
        properties["enableMultipleWriteLocations"] = (
            enable_multiple_write_locations
        )
    if disable_local_auth is not None:
        properties["disableLocalAuth"] = disable_local_auth
    if capabilities is not None:
        properties["capabilities"] = capabilities
    if consistency_policy is not None:
        properties["consistencyPolicy"] = consistency_policy
    if backup_policy is not None:
        properties["backupPolicy"] = backup_policy
    if ip_rules is not None:
        properties["ipRules"] = ip_rules
    if virtual_network_rules is not None:
        properties["virtualNetworkRules"] = virtual_network_rules

    body: Dict[str, Any] = {
        "location": location,
        "kind": kind,
        "properties": properties,
    }
    if tags:
        body["tags"] = tags

    path = build_resource_id(subscription_id, resource_group, name)
    response = arm_request("PUT", path, body)

    if response.status_code in (200, 201):
        return response.json()
    if response.status_code == 202:
        poll_long_running_operation(response)
        return get_cosmos_db_account(subscription_id, resource_group, name)
    if response.status_code == 409:
        return {"status": "Conflict", "error": extract_arm_error(response)}

    response.raise_for_status()
    return response.json()


def update_cosmos_db_account(
    subscription_id: str,
    resource_group: str,
    name: str,
    patch_properties: Optional[Dict[str, Any]] = None,
    tags: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)
    validate_required_value("resource_group", resource_group)
    validate_cosmos_db_account_name(name)
    validate_patch_body(patch_properties, tags)

    existing = get_cosmos_db_account(subscription_id, resource_group, name)
    if not existing.get("exists", True):
        raise FileNotFoundError(
            f"Cosmos DB account '{name}' was not found in resource group '{resource_group}'."
        )

    body: Dict[str, Any] = {}
    if patch_properties:
        body["properties"] = patch_properties
    if tags is not None:
        body["tags"] = tags

    path = build_resource_id(subscription_id, resource_group, name)
    response = arm_request("PATCH", path, body)

    if response.status_code in (200, 201):
        return response.json()
    if response.status_code == 202:
        poll_long_running_operation(response)
        return get_cosmos_db_account(subscription_id, resource_group, name)

    response.raise_for_status()
    return response.json()


def delete_cosmos_db_account(
    subscription_id: str,
    resource_group: str,
    name: str,
    confirm: bool = False,
) -> Dict[str, Any]:
    validate_required_value("subscription_id", subscription_id)
    validate_required_value("resource_group", resource_group)
    validate_cosmos_db_account_name(name)
    validate_resource_group_for_delete(resource_group)

    if not confirm:
        raise PermissionError("Deletion requires explicit confirmation.")

    existing = get_cosmos_db_account(subscription_id, resource_group, name)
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
    "list_cosmos_db_accounts",
    "get_cosmos_db_account",
    "create_or_update_cosmos_db_account",
    "update_cosmos_db_account",
    "delete_cosmos_db_account",
]
