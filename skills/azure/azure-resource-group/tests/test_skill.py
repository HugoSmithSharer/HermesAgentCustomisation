from __future__ import annotations

import importlib.util
import pathlib
import unittest
from unittest.mock import patch


ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / "skill.py"


def load_skill_module():
    spec = importlib.util.spec_from_file_location(
        "azure_resource_group_skill_test", SKILL_PATH
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class FakeResponse:
    def __init__(self, status_code: int, payload=None, text: str = "", headers=None):
        self.status_code = status_code
        self._payload = payload
        self.text = text
        self.headers = headers or {}

    def json(self):
        if self._payload is None:
            raise ValueError("No JSON payload available")
        return self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}: {self.text}")


class SkillTests(unittest.TestCase):
    def setUp(self) -> None:
        self.skill = load_skill_module()

    def test_list_resource_groups_uses_subscription_scope(self) -> None:
        payload = {"value": [{"name": "rg-dev"}]}

        with patch.object(self.skill, "arm_request", return_value=FakeResponse(200, payload)) as mock_arm:
            result = self.skill.list_resource_groups("sub-123")

        self.assertEqual(payload, result)
        mock_arm.assert_called_once_with("GET", "/subscriptions/sub-123/resourcegroups")

    def test_get_resource_group_returns_exists_false_for_404(self) -> None:
        with patch.object(self.skill, "arm_request", return_value=FakeResponse(404, text="Not Found")):
            result = self.skill.get_resource_group("sub-123", "rg-dev")

        self.assertEqual({"exists": False, "name": "rg-dev"}, result)

    def test_create_or_update_resource_group_polls_then_reloads_resource(self) -> None:
        accepted = FakeResponse(202, headers={"Location": "https://example/poll"})
        final_state = {"exists": True, "name": "rg-dev", "location": "eastasia"}

        with patch.object(self.skill, "arm_request", return_value=accepted) as mock_arm, patch.object(
            self.skill, "poll_long_running_operation", return_value={"status": "Succeeded"}
        ) as mock_poll, patch.object(
            self.skill, "get_resource_group", return_value=final_state
        ) as mock_get:
            result = self.skill.create_or_update_resource_group(
                subscription_id="sub-123",
                name="rg-dev",
                location="eastasia",
                tags={"environment": "dev"},
            )

        self.assertEqual(final_state, result)
        mock_arm.assert_called_once()
        call_args = mock_arm.call_args.args
        self.assertEqual("PUT", call_args[0])
        self.assertEqual("/subscriptions/sub-123/resourceGroups/rg-dev", call_args[1])
        self.assertEqual("eastasia", call_args[2]["location"])
        self.assertEqual("dev", call_args[2]["tags"]["environment"])
        mock_poll.assert_called_once_with(accepted)
        mock_get.assert_called_once_with("sub-123", "rg-dev")

    def test_update_resource_group_requires_existing_resource(self) -> None:
        with patch.object(
            self.skill,
            "get_resource_group",
            return_value={"exists": False, "name": "rg-dev"},
        ):
            with self.assertRaises(FileNotFoundError):
                self.skill.update_resource_group(
                    subscription_id="sub-123",
                    name="rg-dev",
                    tags={"environment": "prod"},
                )

    def test_update_resource_group_sends_patch_body(self) -> None:
        payload = {"name": "rg-dev", "tags": {"environment": "staging"}}

        with patch.object(
            self.skill, "get_resource_group", return_value={"exists": True, "name": "rg-dev"}
        ), patch.object(self.skill, "arm_request", return_value=FakeResponse(200, payload)) as mock_arm:
            result = self.skill.update_resource_group(
                subscription_id="sub-123",
                name="rg-dev",
                tags={"environment": "staging"},
            )

        self.assertEqual(payload, result)
        mock_arm.assert_called_once_with(
            "PATCH",
            "/subscriptions/sub-123/resourceGroups/rg-dev",
            {"tags": {"environment": "staging"}},
        )

    def test_delete_resource_group_requires_confirmation(self) -> None:
        with self.assertRaises(PermissionError):
            self.skill.delete_resource_group("sub-123", "rg-dev", confirm=False)

    def test_delete_resource_group_returns_not_found_summary(self) -> None:
        with patch.object(
            self.skill,
            "get_resource_group",
            return_value={"exists": False, "name": "rg-dev"},
        ):
            result = self.skill.delete_resource_group("sub-123", "rg-dev", confirm=True)

        self.assertEqual(
            {
                "deleted": False,
                "reason": "ResourceNotFound",
                "name": "rg-dev",
            },
            result,
        )


if __name__ == "__main__":
    unittest.main()