---
name: azure-app-service
description: Manage Azure App Services using Python and Azure ARM REST APIs. Supports list, get, create, update, and delete operations with safe validation and async polling guidance.
version: "1.0.0"
domain: azure.app_service
compatibility: [python3, azure-arm]
---

# Azure App Service Skill

This skill enables Hermes Agent to manage **Azure App Services** by calling the **Azure Resource Manager (ARM) REST API** directly from **Python**.

It is intended for full resource lifecycle management:

- List app services
- Get an app service by name
- Create an app service
- Update an existing app service
- Delete an app service

This skill must use **Python + Azure authentication + HTTPS requests to ARM** as the implementation approach.

---

# When to use this skill

Use this skill when the user asks to:

- Create an Azure App Service / Web App
- Inspect existing App Services
- Update tags or selected App Service properties
- Delete an App Service
- Reconcile desired state for an App Service resource

Do **not** use this skill for:

- Azure Static Web Apps
- App Service Plan creation beyond supplying an existing `serverFarmId`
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
- `server_farm_id` (the App Service Plan resource ID)
- `kind` (optional, for example `app,linux`)
- `tags` (optional)
- `https_only` (optional)
- `client_affinity_enabled` (optional)
- `site_config` (optional object for runtime/site settings)

If required values are missing, Hermes Agent should ask for them before proceeding.

---

# Authentication

Use `EnvironmentCredential` and request a token for ARM.

```python
from azure.identity import EnvironmentCredential

credential = EnvironmentCredential()
token = credential.get_token("https://management.azure.com/.default").token
```

The skill should rely on Azure credentials available to the runtime environment. Do not invoke Azure CLI commands inside this skill.

---

# Base REST endpoint

All requests target Azure Resource Manager:

```text
https://management.azure.com
```

App Service resource path:

```text
/subscriptions/{subscriptionId}/resourceGroups/{resourceGroup}/providers/Microsoft.Web/sites/{name}
```

API version:

```text
2024-04-01
```

---

# Operations

## 1. List App Services

List all App Services in a subscription or, when a resource group is supplied, only within that resource group.

### Subscription scope

```http
GET /subscriptions/{subscriptionId}/providers/Microsoft.Web/sites
```

### Resource group scope

```http
GET /subscriptions/{subscriptionId}/resourceGroups/{resourceGroup}/providers/Microsoft.Web/sites
```

---

## 2. Get App Service by name

Retrieve a specific App Service.

```http
GET /subscriptions/{subscriptionId}/resourceGroups/{resourceGroup}/providers/Microsoft.Web/sites/{name}
```

---

## 3. Create or Update App Service

Use `PUT` for idempotent create-or-reconcile behavior.

```http
PUT /subscriptions/{subscriptionId}/resourceGroups/{resourceGroup}/providers/Microsoft.Web/sites/{name}
```

### Minimum request body

```json
{
  "location": "australiaeast",
  "properties": {
    "serverFarmId": "/subscriptions/.../resourceGroups/rg-dev/providers/Microsoft.Web/serverfarms/asp-dev"
  }
}
```

### Common optional fields

```json
{
  "kind": "app,linux",
  "tags": {
    "environment": "dev"
  },
  "properties": {
    "httpsOnly": true,
    "clientAffinityEnabled": false,
    "siteConfig": {
      "linuxFxVersion": "PYTHON|3.12"
    }
  }
}
```

---

## 4. Update App Service

Use `PATCH` for partial updates when the resource already exists.

Supported partial update inputs in this implementation:

- `patch_properties`
- `tags`
- `kind`

---

## 5. Delete App Service

Delete an existing App Service only when explicit confirmation is provided.

```http
DELETE /subscriptions/{subscriptionId}/resourceGroups/{resourceGroup}/providers/Microsoft.Web/sites/{name}
```

Deletion safety rules:

- Require `confirm=True`
- Block destructive actions for production-like resource groups
- Return a not-found summary instead of failing when the resource is already absent

---

# Exported functions

The Python module exports:

- `list_app_services`
- `get_app_service`
- `create_or_update_app_service`
- `update_app_service`
- `delete_app_service`
