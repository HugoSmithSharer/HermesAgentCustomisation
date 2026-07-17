## Azure App Service Skill

This skill manages Azure App Services via the Azure Resource Manager (ARM) REST API using Python.

### Local setup

Install dependencies:

```powershell
python -m pip install -r hermes-data/skills/azure/azure-app-service/requirements.txt
```

Set Azure service principal environment variables:

```powershell
$env:AZURE_TENANT_ID="<tenant-id>"
$env:AZURE_CLIENT_ID="<client-id>"
$env:AZURE_CLIENT_SECRET="<client-secret>"
```

### Import locally

```powershell
python -c "import importlib.util, pathlib; p = pathlib.Path(r'hermes-data/skills/azure/azure-app-service/skill.py'); spec = importlib.util.spec_from_file_location('azure_app_service_skill', p); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); print(mod.__all__)"
```

### Example usage

```python
import importlib.util
from pathlib import Path

p = Path("hermes-data/skills/azure/azure-app-service/skill.py")
spec = importlib.util.spec_from_file_location("azure_app_service_skill", p)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

result = mod.get_app_service(
    subscription_id="00000000-0000-0000-0000-000000000000",
    resource_group="rg-dev",
    name="appsvc-demo",
)
print(result)
```

### Run tests

```powershell
python -m unittest discover -s hermes-data/skills/azure/azure-app-service/tests -p "test_*.py"
```
