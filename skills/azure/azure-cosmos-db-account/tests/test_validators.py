from __future__ import annotations

import importlib.util
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
VALIDATORS_PATH = ROOT / "utils" / "validators.py"


def load_validators_module():
    spec = importlib.util.spec_from_file_location(
        "azure_cosmos_db_account_validators_test", VALIDATORS_PATH
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class ValidatorTests(unittest.TestCase):
    def test_validate_cosmos_db_account_name_accepts_valid_name(self) -> None:
        validators = load_validators_module()
        validators.validate_cosmos_db_account_name("cosmosacct-123")

    def test_validate_cosmos_db_account_name_rejects_invalid_name(self) -> None:
        validators = load_validators_module()
        with self.assertRaises(ValueError):
            validators.validate_cosmos_db_account_name("Bad Name")

    def test_validate_resource_group_for_delete_blocks_production_like_names(self) -> None:
        validators = load_validators_module()
        for resource_group in ("prod-rg", "production-apps", "live-site-rg"):
            with self.assertRaises(ValueError):
                validators.validate_resource_group_for_delete(resource_group)

    def test_validate_resource_group_for_delete_allows_non_production_names(self) -> None:
        validators = load_validators_module()
        validators.validate_resource_group_for_delete("rg-dev")

    def test_normalize_locations_builds_single_primary_region(self) -> None:
        validators = load_validators_module()
        result = validators.normalize_locations("australiaeast")
        self.assertEqual(
            [{"locationName": "australiaeast", "failoverPriority": 0}],
            result,
        )

    def test_normalize_locations_requires_priority_zero(self) -> None:
        validators = load_validators_module()
        with self.assertRaises(ValueError):
            validators.normalize_locations(
                "australiaeast",
                [{"locationName": "australiaeast", "failoverPriority": 1}],
            )

    def test_validate_patch_body_requires_at_least_one_patch_field(self) -> None:
        validators = load_validators_module()
        with self.assertRaises(ValueError):
            validators.validate_patch_body()

    def test_validate_patch_body_accepts_any_supported_patch_input(self) -> None:
        validators = load_validators_module()
        validators.validate_patch_body(
            patch_properties={"publicNetworkAccess": "Disabled"}
        )
        validators.validate_patch_body(tags={"environment": "dev"})


if __name__ == "__main__":
    unittest.main()
