from __future__ import annotations

import importlib.util
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
VALIDATORS_PATH = ROOT / "utils" / "validators.py"


def load_validators_module():
    spec = importlib.util.spec_from_file_location(
        "azure_static_web_app_validators_test", VALIDATORS_PATH
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


validators = load_validators_module()


class ValidatorsTests(unittest.TestCase):
    def test_validate_required_value_rejects_missing_values(self) -> None:
        for value in (None, "", "   "):
            with self.assertRaises(ValueError):
                validators.validate_required_value("subscription_id", value)

    def test_validate_static_web_app_name_accepts_valid_name(self) -> None:
        validators.validate_static_web_app_name("site-123")

    def test_validate_static_web_app_name_rejects_invalid_name(self) -> None:
        with self.assertRaises(ValueError):
            validators.validate_static_web_app_name("bad name")

    def test_validate_resource_group_for_delete_blocks_production_like_names(self) -> None:
        for resource_group in ("prod-rg", "production-apps", "live-site-rg"):
            with self.assertRaises(ValueError):
                validators.validate_resource_group_for_delete(resource_group)

    def test_validate_resource_group_for_delete_allows_non_production_names(self) -> None:
        validators.validate_resource_group_for_delete("rg-dev")

    def test_validate_patch_body_requires_at_least_one_patch_field(self) -> None:
        with self.assertRaises(ValueError):
            validators.validate_patch_body()

    def test_validate_patch_body_accepts_any_supported_patch_input(self) -> None:
        validators.validate_patch_body(patch_properties={"branch": "main"})
        validators.validate_patch_body(tags={"environment": "dev"})
        validators.validate_patch_body(sku={"name": "Free", "tier": "Free"})


if __name__ == "__main__":
    unittest.main()