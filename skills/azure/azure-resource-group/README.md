## Azure Resource Group Skill

This skill manages Azure Resource Groups via the Azure Resource Manager (ARM) REST API using Python.

### Local setup

Install dependencies:

```powershell
python -m pip install -r hermes-data/skills/azure/azure-resource-group/requirements.txt
```

Set Azure service principal environment variables:

```powershell
$env:AZURE_TENANT_ID="<tenant-id>"
$env:AZURE_CLIENT_ID="<client-id>"
$env:AZURE_CLIENT_SECRET="<client-secret>"
```

### Import locally

```powershell
python -c "import importlib.util, pathlib; p = pathlib.Path(r''hermes-data/skills/azure/azure-resource-group/skill.py''); spec = importlib.util.spec_from_file_location(''azure_resource_group_skill'', p); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); print(mod.__all__)"
```

### Example usage

```python
import importlib.util
from pathlib import Path

p = Path("hermes-data/skills/azure/azure-resource-group/skill.py")
spec = importlib.util.spec_from_file_location("azure_resource_group_skill", p)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

result = mod.get_resource_group(
    subscription_id="00000000-0000-0000-0000-000000000000",
    name="rg-dev",
)
print(result)
```

### Run tests

```powershell
python -m unittest discover -s hermes-data/skills/azure/azure-resource-group/tests -p "test_*.py"
```