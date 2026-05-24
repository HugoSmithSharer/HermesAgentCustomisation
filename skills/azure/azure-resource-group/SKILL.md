---
name: azure-resource-group
description: Manage Azure Resource Groups using Python and Azure ARM REST APIs. Supports list, get, create, update, and delete operations with safe validation and async polling guidance.
version: "1.0.0"
domain: azure.resource_group
compatibility: [python3, azure-arm]
---

# Azure Resource Group Skill

This skill enables Hermes Agent to manage **Azure Resource Groups** by calling the **Azure Resource Manager (ARM) REST API** directly from **Python**.

It is intended for resource group lifecycle management:

- List resource groups in a subscription
- Get a resource group by name
- Create or reconcile a resource group
- Update resource group tags or `managedBy`
- Delete a resource group with explicit confirmation

This skill must use **Python + Azure authentication + HTTPS requests to ARM** as the implementation approach.

---

# When to use this skill

Use this skill when the user asks to:

- Create a new Azure Resource Group
- Inspect existing resource groups
- Update tags or management metadata on a resource group
- Delete a resource group
- Reconcile desired state for a resource group resource

Do **not** use this skill for:

- Managing resources *inside* a resource group unless the request is specifically about the resource group itself
- Azure policy, RBAC, locks, or management groups unless the task explicitly stays within resource group CRUD
- Azure CLI-based automation when REST-based resource management is required

---

# Required inputs

Collect or infer the following before executing operations:

- `subscription_id`
- `name` (resource group name)
- `api_version` = `2021-04-01`

If `subscription_id` is not provided but ARM credentials are available, infer it by listing subscriptions first:

```http
GET /subscriptions?api-version=2020-01-01
```

If multiple subscriptions are returned, either operate on all of them for read-only listing requests or ask the user which subscription to target for mutating operations.

Additional fields used for create/update:

- `location` (required for create)
- `tags` (optional)
- `managed_by` (optional)

If required values are missing, Hermes Agent should ask for them before proceeding.

---

# Authentication

Preferred path: use Azure credentials from the environment and request a token for ARM.

```python
from azure.identity import EnvironmentCredential

credential = EnvironmentCredential()
token = credential.get_token("https://management.azure.com/.default").token
```

Fallback path for minimal Hermes/container environments: when the Azure SDK is unavailable but `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, and `AZURE_CLIENT_SECRET` are present, request the token directly with standard-library HTTP.

```python
import json, os, urllib.parse, urllib.request

tenant = os.environ["AZURE_TENANT_ID"]
client_id = os.environ["AZURE_CLIENT_ID"]
client_secret = os.environ["AZURE_CLIENT_SECRET"]

url = f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"
data = urllib.parse.urlencode({
    "grant_type": "client_credentials",
    "client_id": client_id,
    "client_secret": client_secret,
    "scope": "https://management.azure.com/.default",
}).encode()
req = urllib.request.Request(
    url,
    data=data,
    headers={"Content-Type": "application/x-www-form-urlencoded"},
)
with urllib.request.urlopen(req, timeout=60) as resp:
    token = json.loads(resp.read().decode())["access_token"]
```

Do not invoke Azure CLI commands inside this skill.

Hermes-specific note: in some Hermes environments, `execute_code` may not inherit Azure environment variables even when `printenv` in the terminal shows `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, and `AZURE_CLIENT_SECRET`. If token requests fail with missing env vars or an invalid tenant such as `none`, run the Python ARM workflow through `terminal` instead of `execute_code` so the Azure credentials are available.

Note: some Hermes Python environments are externally managed and may lack `pip`, `ensurepip`, `python3-venv`, and the Azure SDK packages. In those cases, prefer the direct ARM REST fallback instead of attempting package installation first.

---

# Base REST endpoint

All requests target Azure Resource Manager:

```text
https://management.azure.com
```

Resource Group resource path:

```text
/subscriptions/{subscriptionId}/resourceGroups/{name}
```

List path:

```text
/subscriptions/{subscriptionId}/resourcegroups
```

API version:

```text
2021-04-01
```

---

# Operations

## 1. List Resource Groups

```http
GET /subscriptions/{subscriptionId}/resourcegroups
```

Returns the ARM list payload for all resource groups in the subscription.

## 2. Get Resource Group

```http
GET /subscriptions/{subscriptionId}/resourceGroups/{name}
```

Return a summary with `exists: false` when the resource group does not exist.

## 3. Create or Update Resource Group

```http
PUT /subscriptions/{subscriptionId}/resourceGroups/{name}
```

Minimum request body:

```json
{
  "location": "australiaeast"
}
```

Optional fields:

```json
{
  "tags": {
    "environment": "dev"
  },
  "managedBy": "/subscriptions/.../providers/Microsoft.Web/sites/example"
}
```

## 4. Update Resource Group Metadata

```http
PATCH /subscriptions/{subscriptionId}/resourceGroups/{name}
```

Use this to modify `tags` and/or `managedBy` without resupplying the full create body.

## 5. Delete Resource Group

```http
DELETE /subscriptions/{subscriptionId}/resourceGroups/{name}
```

Deletion must require explicit confirmation and should refuse obviously protected names such as production-like groups.

---

# Safety guidance

- Require `confirm=True` before delete operations.
- Block deletes for production-like names such as `prod`, `production`, or `live`.
- Validate required values before making requests.
- Poll long-running ARM operations when Azure returns `202 Accepted`.

---

# Expected exported functions

- `list_resource_groups(subscription_id)`
- `get_resource_group(subscription_id, name)`
- `create_or_update_resource_group(subscription_id, name, location, tags=None, managed_by=None)`
- `update_resource_group(subscription_id, name, tags=None, managed_by=None)`
- `delete_resource_group(subscription_id, name, confirm=False)`