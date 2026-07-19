## Azure Cosmos DB Account Skill

This skill manages **Azure Cosmos DB account resources** via the Azure Resource Manager (ARM) REST API using Python.

Supported lifecycle operations:

- List Cosmos DB accounts
- Get a Cosmos DB account by name
- Create or update a Cosmos DB account
- Patch an existing Cosmos DB account
- Delete a Cosmos DB account

The skill uses:

- `azure-identity` for authentication via `EnvironmentCredential`
- `requests` for Azure ARM REST calls
- validation helpers for safe inputs and guarded deletion
- async polling helpers for long-running ARM operations

Typical create inputs include:

- `subscription_id`
- `resource_group`
- `name`
- `location`

Optional Cosmos DB account configuration includes:

- `locations`
- `database_account_offer_type` (defaults to `Standard`)
- `kind` (defaults to `GlobalDocumentDB`)
- `tags`
- `public_network_access`
- `enable_automatic_failover`
- `enable_free_tier`
- `enable_multiple_write_locations`
- `disable_local_auth`
- `capabilities`
- `consistency_policy`
- `backup_policy`
- `ip_rules`
- `virtual_network_rules`

> Note: this skill manages the **Cosmos DB account resource**, not databases, containers, items, or other data-plane resources.
