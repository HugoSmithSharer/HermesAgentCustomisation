---
name: azure-static-web-app
description: Manage Azure Static Web Apps using Python and Azure ARM REST APIs. Supports list, get, create, update, and delete operations with safe validation and async polling guidance.
version: "1.0.0"
domain: azure.static_web_app
compatibility: [python3, azure-arm]
---

# Azure Static Web App Skill

This skill enables Hermes Agent to manage **Azure Static Web Apps** by calling the **Azure Resource Manager (ARM) REST API** directly from **Python**.

It is intended for full resource lifecycle management:

- List static web apps
- Get a static web app by name
- Create a static web app
- Update an existing static web app
- Delete a static web app

This skill must use **Python + Azure authentication + HTTPS requests to ARM** as the implementation approach.

---

# When to use this skill

Use this skill when the user asks to:

- Create an Azure Static Web App
- Inspect existing Static Web Apps
- Update repository, branch, SKU, tags, or selected configuration
- Delete a Static Web App
- Reconcile desired state for a Static Web App resource

Do **not** use this skill for:

- Azure App Service
- Azure Functions deployment orchestration
- AKS / Kubernetes
- Storage accounts
- Front Door, CDN, or unrelated Azure services
- Azure CLI-based automation when REST-based resource management is required

---

# Required inputs

Collect or infer the following before executing operations:

- `subscription_id`
- `resource_group`
- `name`
- `api_version` = `2024-04-01`

Additional fields used for create/update:

- `location`
- `sku.name` and `sku.tier`
- `repository_url`
- `branch`
- `repository_token` only when explicitly required and securely supplied
- `tags` (optional)
- `allow_config_file_updates` (optional)
- `provider` (optional, for source control provider metadata when needed)

If required values are missing, Hermes Agent should ask for them before proceeding.

---

# Authentication

Use `DefaultAzureCredential` and request a token for ARM.

```python
from azure.identity import DefaultAzureCredential

credential = DefaultAzureCredential()
token = credential.get_token("https://management.azure.com/.default").token
```

The skill should prefer the existing Azure login/session available to the runtime environment. Do not invoke Azure CLI commands inside this skill.

Hermes-specific note: in some Hermes environments, `execute_code` may not inherit Azure environment variables even when `printenv` in the terminal shows `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, and `AZURE_CLIENT_SECRET`. If token requests fail with missing env vars or an invalid tenant such as `none`, run the Python ARM workflow through `terminal` instead of `execute_code` so the Azure credentials are available.

---

# Base REST endpoint

All requests target Azure Resource Manager:

```text
https://management.azure.com
```

Static Web App resource path:

```text
/subscriptions/{subscriptionId}/resourceGroups/{resourceGroup}/providers/Microsoft.Web/staticSites/{name}
```

API version:

```text
2024-04-01
```

---

# Python implementation pattern

Use `requests` with a bearer token and standard JSON ARM semantics.

```python
import json
import re
import time
from typing import Any, Dict, Optional

import requests
from azure.identity import DefaultAzureCredential

ARM_BASE = "https://management.azure.com"
API_VERSION = "2024-04-01"


def get_access_token() -> str:
    credential = DefaultAzureCredential()
    return credential.get_token("https://management.azure.com/.default").token


def build_headers() -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {get_access_token()}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def build_resource_id(subscription_id: str, resource_group: str, name: str) -> str:
    return (
        f"/subscriptions/{subscription_id}"
        f"/resourceGroups/{resource_group}"
        f"/providers/Microsoft.Web/staticSites/{name}"
    )


def build_url(path: str, api_version: str = API_VERSION) -> str:
    return f"{ARM_BASE}{path}?api-version={api_version}"


def validate_static_web_app_name(name: str) -> None:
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


def arm_request(method: str, path: str, body: Optional[Dict[str, Any]] = None) -> requests.Response:
    response = requests.request(
        method=method,
        url=build_url(path),
        headers=build_headers(),
        json=body,
        timeout=120,
    )
    return response


def poll_long_running_operation(response: requests.Response, timeout_seconds: int = 900) -> Dict[str, Any]:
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
```

---

# Operations

## 1. List Static Web Apps

List all Static Web Apps in a subscription or, when a resource group is supplied, only within that resource group.

### Subscription scope

```http
GET /subscriptions/{subscriptionId}/providers/Microsoft.Web/staticSites
```

### Resource group scope

```http
GET /subscriptions/{subscriptionId}/resourceGroups/{resourceGroup}/providers/Microsoft.Web/staticSites
```

### Python example

```python
def list_static_web_apps(subscription_id: str, resource_group: Optional[str] = None) -> Dict[str, Any]:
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
```

Expected result shape:

```json
{
  "value": [
    {
      "id": "/subscriptions/.../staticSites/site-a",
      "name": "site-a",
      "type": "Microsoft.Web/staticSites",
      "location": "eastasia",
      "properties": {
        "defaultHostname": "site-a.azurestaticapps.net"
      }
    }
  ]
}
```

---

## 2. Get Static Web App by name

Retrieve a specific Static Web App.

```http
GET /subscriptions/{subscriptionId}/resourceGroups/{resourceGroup}/providers/Microsoft.Web/staticSites/{name}
```

### Python example

```python
def get_static_web_app(subscription_id: str, resource_group: str, name: str) -> Dict[str, Any]:
    validate_static_web_app_name(name)
    path = build_resource_id(subscription_id, resource_group, name)
    response = arm_request("GET", path)

    if response.status_code == 404:
        return {"exists": False, "name": name, "resourceGroup": resource_group}

    response.raise_for_status()
    payload = response.json()
    payload["exists"] = True
    return payload
```

---

## 3. Create or Update Static Web App

Use `PUT` for idempotent create-or-reconcile behavior.

```http
PUT /subscriptions/{subscriptionId}/resourceGroups/{resourceGroup}/providers/Microsoft.Web/staticSites/{name}
```

### Minimum request body

```json
{
  "location": "eastasia",
  "sku": {
    "name": "Free",
    "tier": "Free"
  },
  "properties": {
    "repositoryUrl": "https://github.com/example/repo",
    "branch": "main"
  }
}
```

### Common optional fields

```json
{
  "tags": {
    "environment": "dev"
  },
  "properties": {
    "repositoryToken": "<secure-token>",
    "provider": "GitHub",
    "allowConfigFileUpdates": true,
    "enterpriseGradeCdnStatus": "Disabled"
  }
}
```

### Python example

```python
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

    response.raise_for_status()
    return response.json()
```

### Create-or-update behavior rules

- Prefer `PUT` over a separate create API
- Treat the operation as declarative desired-state reconciliation
- If the resource already exists, `PUT` may update it in place
- Avoid overwriting unspecified properties unless explicitly requested
- If the user intends a partial change only, prefer `PATCH`

---

## 4. Update Static Web App

Use `PATCH` for partial updates when the resource already exists.

```http
PATCH /subscriptions/{subscriptionId}/resourceGroups/{resourceGroup}/providers/Microsoft.Web/staticSites/{name}
```

### Allowed update categories

- Repository URL
- Branch
- Tags
- Selected metadata/configuration fields
- Provider metadata
- Other supported ARM patchable properties returned by the current API version

### Python example

```python
def update_static_web_app(
    subscription_id: str,
    resource_group: str,
    name: str,
    patch_properties: Optional[Dict[str, Any]] = None,
    tags: Optional[Dict[str, str]] = None,
    sku: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    validate_static_web_app_name(name)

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

    if not body:
        raise ValueError("At least one patch field must be supplied.")

    path = build_resource_id(subscription_id, resource_group, name)
    response = arm_request("PATCH", path, body)

    if response.status_code in (200, 201):
        return response.json()
    if response.status_code == 202:
        poll_long_running_operation(response)
        return get_static_web_app(subscription_id, resource_group, name)

    response.raise_for_status()
    return response.json()
```

### Example patch body

```json
{
  "properties": {
    "repositoryUrl": "https://github.com/example/new-repo",
    "branch": "release"
  },
  "tags": {
    "environment": "staging"
  }
}
```

---

## 5. Delete Static Web App

Delete a Static Web App resource only after existence checks and safety validation.

```http
DELETE /subscriptions/{subscriptionId}/resourceGroups/{resourceGroup}/providers/Microsoft.Web/staticSites/{name}
```

### Python example

```python
def delete_static_web_app(
    subscription_id: str,
    resource_group: str,
    name: str,
    confirm: bool = False,
) -> Dict[str, Any]:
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
```

---

# Async handling

Some ARM operations may return:

```text
202 Accepted
```

When that happens:

1. Read `Azure-AsyncOperation` if present
2. Fall back to `Location` if needed
3. Poll until the operation reaches `Succeeded`, `Failed`, or `Canceled`
4. Use exponential backoff, for example: 2s, 4s, 8s, 16s, max 30s
5. After success, perform a final `GET` to return the canonical current resource state

Hermes Agent should report async progress clearly when a long-running operation is being polled.

---

# Error handling

| Status | Meaning | Action |
|--------|---------|--------|
| 200 | Success | Return payload |
| 201 | Created | Return payload |
| 202 | Async operation started | Poll until terminal state |
| 204 | No content / delete success | Return success summary |
| 400 | Bad request | Surface validation or payload issue to user |
| 401 / 403 | Auth or permission issue | Ask user to verify Azure identity and RBAC |
| 404 | Resource not found | Return not found response without crashing when appropriate |
| 409 | Conflict | Explain conflicting state and avoid unsafe overwrite |
| 429 | Throttled | Retry with backoff |
| 5xx | Service or transient error | Retry with backoff, then fail with context |

Suggested retry behavior:

- Retry transient `429` and `5xx` responses
- Do not blindly retry `4xx` validation failures
- Include ARM error code and message in the final failure output

Suggested error extraction:

```python
def extract_arm_error(response: requests.Response) -> Dict[str, Any]:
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
```

---

# Execution rules

- Use ARM REST API as the source of truth
- Do not use Azure CLI inside this skill
- Prefer `PUT` for create-or-reconcile operations
- Prefer `PATCH` for partial updates
- Always validate the target name before mutation
- Always check existence before deletion
- For destructive operations, require explicit confirmation
- Return structured JSON-like results whenever possible
- Re-read the resource after create/update completes so output reflects actual Azure state

---

# Safety and validation policy

Hermes Agent must apply the following controls:

- Block deletion of obviously production resource groups unless the user explicitly overrides through a separate approved workflow
- Require confirmation before delete operations
- Prevent accidental overwrite when the user intends only a partial change
- Validate resource naming conventions
- Avoid logging secrets such as repository tokens
- Do not echo bearer tokens, repository tokens, or sensitive headers in output
- Confirm subscription and resource group targets before destructive changes

Recommended naming validation:

- 2-60 characters
- letters, numbers, hyphens
- no spaces

---

# Suggested agent workflow

## For list

1. Confirm subscription ID
2. Optionally confirm resource group
3. Call list endpoint
4. Return concise summary plus raw identifiers when helpful

## For get

1. Confirm subscription ID, resource group, and app name
2. Call `GET`
3. Return resource metadata, default hostname, location, SKU, and repo configuration when available

## For create

1. Gather required fields: subscription, resource group, name, location
2. Gather desired repo and branch configuration
3. Validate naming and safe intent
4. Call `PUT`
5. Poll if async
6. Return the resulting resource state

## For update

1. Get the current resource first
2. Determine whether user wants full reconciliation (`PUT`) or partial update (`PATCH`)
3. Apply only requested changes
4. Poll if async
5. Return fresh `GET` result

## For delete

1. Confirm target resource and require explicit confirmation
2. Validate deletion policy
3. Check existence
4. Call `DELETE`
5. Poll if async
6. Return deletion summary

---

# Example payloads

## Create example

```json
{
  "location": "eastasia",
  "sku": {
    "name": "Free",
    "tier": "Free"
  },
  "tags": {
    "environment": "dev",
    "owner": "hermes"
  },
  "properties": {
    "repositoryUrl": "https://github.com/user/blog",
    "branch": "main",
    "provider": "GitHub",
    "allowConfigFileUpdates": true
  }
}
```

## Patch example

```json
{
  "properties": {
    "repositoryUrl": "https://github.com/user/blog-v2",
    "branch": "release"
  },
  "tags": {
    "environment": "staging"
  }
}
```

---

# Examples

## Create a static web app

```python
result = create_or_update_static_web_app(
    subscription_id="00000000-0000-0000-0000-000000000000",
    resource_group="rg-dev",
    name="blog-staging",
    location="eastasia",
    repository_url="https://github.com/user/blog",
    branch="main",
    sku_name="Free",
    sku_tier="Free",
    tags={"environment": "dev"},
    provider="GitHub",
)
```

## Get a static web app

```python
result = get_static_web_app(
    subscription_id="00000000-0000-0000-0000-000000000000",
    resource_group="rg-dev",
    name="blog-staging",
)
```

## List static web apps in a resource group

```python
result = list_static_web_apps(
    subscription_id="00000000-0000-0000-0000-000000000000",
    resource_group="rg-dev",
)
```

## Update repository branch

```python
result = update_static_web_app(
    subscription_id="00000000-0000-0000-0000-000000000000",
    resource_group="rg-dev",
    name="blog-staging",
    patch_properties={
        "branch": "release"
    },
)
```

## Delete a static web app

```python
result = delete_static_web_app(
    subscription_id="00000000-0000-0000-0000-000000000000",
    resource_group="rg-dev",
    name="blog-staging",
    confirm=True,
)
```

---

## Common Pitfalls

1. Location support for `Microsoft.Web/staticSites` is not the same as the resource group's region. A create request can fail with `LocationNotAvailableForResourceType` even when the resource group already exists in another Azure region. When that happens, read the supported-region list from the ARM error message and retry with one of those supported locations rather than assuming the resource group's location is valid.
2. Repository linkage for an existing Static Web App can often be done with a minimal `PATCH` body containing `properties.repositoryUrl`, `properties.branch`, `properties.provider`, and optionally `properties.allowConfigFileUpdates`. Re-check the resource after patching to confirm Azure persisted the repo metadata.

# Notes for Hermes Agent

- Treat this skill as a **resource management capability**
- Prefer declarative reconciliation over imperative command sequences
- When uncertain, `GET` the current resource before mutating it
- Use structured outputs so downstream agents can reason over results
- Keep secrets out of logs and user-visible output
- When the user asks to  create  but the resource may already exist, prefer idempotent `PUT`
- When the user asks for a targeted field change, prefer `PATCH`
