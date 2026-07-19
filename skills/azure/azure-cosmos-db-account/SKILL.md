---
name: azure-cosmos-db-account
description: Manage Azure Cosmos DB accounts using Python and Azure ARM REST APIs. Supports list, get, create, update, and delete operations with safe validation and async polling guidance.
version: "1.0.0"
domain: azure.cosmos_db_account
compatibility: [python3, azure-arm]
---

# Azure Cosmos DB Account Skill

This skill enables Hermes Agent to manage **Azure Cosmos DB account resources** by calling the **Azure Resource Manager (ARM) REST API** directly from **Python**.

It is intended for full account lifecycle management:

- List Cosmos DB accounts
- Get a Cosmos DB account by name
- Create a Cosmos DB account
- Update an existing Cosmos DB account
- Delete a Cosmos DB account

This skill must use **Python + Azure authentication + HTTPS requests to ARM** as the implementation approach.

---

# When to use this skill

Use this skill when the user asks to:

- Create an Azure Cosmos DB account
- Inspect existing Cosmos DB accounts
- Update tags or selected account properties
- Delete a Cosmos DB account
- Reconcile desired state for a Cosmos DB account resource

Do **not** use this skill for:

- CRUD operations on databases, containers, or items/documents
- MongoDB, Cassandra, Gremlin, or Table API data-plane operations
- Azure CLI-based automation when REST-based resource management is required
- Unrelated Azure services

---

# Required inputs

Collect or infer the following before executing operations:

- `subscription_id`
- `resource_group`
- `name`
- `api_version` = `2024-05-15`

Additional fields used for create/update:

- `location`
- `locations` (optional list; when omitted, a single primary region is derived from `location`)
- `database_account_offer_type` (defaults to `Standard`)
- `kind` (defaults to `GlobalDocumentDB`)
- `tags` (optional)
- `public_network_access` (optional)
- `enable_automatic_failover` (optional)
- `enable_free_tier` (optional)
- `enable_multiple_write_locations` (optional)
- `disable_local_auth` (optional)
- `capabilities` (optional list of capability objects)
- `consistency_policy` (optional object)
- `backup_policy` (optional object)
- `ip_rules` (optional list)
- `virtual_network_rules` (optional list)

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

Cosmos DB account resource path:

```text
/subscriptions/{subscriptionId}/resourceGroups/{resourceGroup}/providers/Microsoft.DocumentDB/databaseAccounts/{name}
```

API version:

```text
2024-05-15
```

---

# Operations

## 1. List Cosmos DB accounts

List all Cosmos DB accounts in a subscription or, when a resource group is supplied, only within that resource group.

### Subscription scope

```http
GET /subscriptions/{subscriptionId}/providers/Microsoft.DocumentDB/databaseAccounts
```

### Resource group scope

```http
GET /subscriptions/{subscriptionId}/resourceGroups/{resourceGroup}/providers/Microsoft.DocumentDB/databaseAccounts
```

---

## 2. Get Cosmos DB account by name

Retrieve a specific Cosmos DB account.

```http
GET /subscriptions/{subscriptionId}/resourceGroups/{resourceGroup}/providers/Microsoft.DocumentDB/databaseAccounts/{name}
```

---

## 3. Create or Update Cosmos DB account

Use `PUT` for idempotent create-or-reconcile behavior.

```http
PUT /subscriptions/{subscriptionId}/resourceGroups/{resourceGroup}/providers/Microsoft.DocumentDB/databaseAccounts/{name}
```

### Minimum request body

```json
{
  "location": "australiaeast",
  "kind": "GlobalDocumentDB",
  "properties": {
    "databaseAccountOfferType": "Standard",
    "locations": [
      {
        "locationName": "australiaeast",
        "failoverPriority": 0
      }
    ]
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
    "publicNetworkAccess": "Enabled",
    "enableAutomaticFailover": false,
    "enableFreeTier": false,
    "enableMultipleWriteLocations": false,
    "disableLocalAuth": false
  }
}
```

---

## 4. Update Cosmos DB account

Use `PATCH` for partial updates when the resource already exists.

Supported partial update inputs in this implementation:

- `patch_properties`
- `tags`

---

## 5. Delete Cosmos DB account

Delete an existing Cosmos DB account only when explicit confirmation is provided.

```http
DELETE /subscriptions/{subscriptionId}/resourceGroups/{resourceGroup}/providers/Microsoft.DocumentDB/databaseAccounts/{name}
```

Deletion safety rules:

- Require `confirm=True`
- Block destructive actions for production-like resource groups
- Return a not-found summary instead of failing when the resource is already absent

---

# Exported functions

The Python module exports:

- `list_cosmos_db_accounts`
- `get_cosmos_db_account`
- `create_or_update_cosmos_db_account`
- `update_cosmos_db_account`
- `delete_cosmos_db_account`