from __future__ import annotations

import importlib.util
import pathlib
import unittest
from unittest.mock import patch


ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / "skill.py"


def load_skill_module():
    spec = importlib.util.spec_from_file_location(
        "azure_static_web_app_skill_test", SKILL_PATH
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

    def test_list_static_web_apps_uses_subscription_scope_without_resource_group(self) -> None:
        payload = {"value": [{"name": "site-a"}]}

        with patch.object(self.skill, "arm_request", return_value=FakeResponse(200, payload)) as mock_arm:
            result = self.skill.list_static_web_apps("sub-123")

        self.assertEqual(payload, result)
        mock_arm.assert_called_once_with(
            "GET", "/subscriptions/sub-123/providers/Microsoft.Web/staticSites"
        )

    def test_get_static_web_app_returns_exists_false_for_404(self) -> None:
        with patch.object(self.skill, "arm_request", return_value=FakeResponse(404, text="Not Found")):
            result = self.skill.get_static_web_app("sub-123", "rg-dev", "site-a")

        self.assertEqual(
            {"exists": False, "name": "site-a", "resourceGroup": "rg-dev"},
            result,
        )

    def test_create_or_update_static_web_app_polls_then_reloads_resource(self) -> None:
        accepted = FakeResponse(202, headers={"Location": "https://example/poll"})
        final_state = {"exists": True, "name": "site-a", "location": "eastasia"}

        with patch.object(self.skill, "arm_request", return_value=accepted) as mock_arm, patch.object(
            self.skill, "poll_long_running_operation", return_value={"status": "Succeeded"}
        ) as mock_poll, patch.object(
            self.skill, "get_static_web_app", return_value=final_state
        ) as mock_get:
            result = self.skill.create_or_update_static_web_app(
                subscription_id="sub-123",
                resource_group="rg-dev",
                name="site-a",
                location="eastasia",
                repository_url="https://github.com/example/repo",
                branch="main",
            )

        self.assertEqual(final_state, result)
        mock_arm.assert_called_once()
        call_args = mock_arm.call_args.args
        self.assertEqual("PUT", call_args[0])
        self.assertEqual(
            "/subscriptions/sub-123/resourceGroups/rg-dev/providers/Microsoft.Web/staticSites/site-a",
            call_args[1],
        )
        self.assertEqual("eastasia", call_args[2]["location"])
        self.assertEqual("main", call_args[2]["properties"]["branch"])
        mock_poll.assert_called_once_with(accepted)
        mock_get.assert_called_once_with("sub-123", "rg-dev", "site-a")

    def test_update_static_web_app_requires_existing_resource(self) -> None:
        with patch.object(
            self.skill,
            "get_static_web_app",
            return_value={"exists": False, "name": "site-a", "resourceGroup": "rg-dev"},
        ):
            with self.assertRaises(FileNotFoundError):
                self.skill.update_static_web_app(
                    subscription_id="sub-123",
                    resource_group="rg-dev",
                    name="site-a",
                    patch_properties={"branch": "release"},
                )

    def test_update_static_web_app_sends_patch_body(self) -> None:
        payload = {"name": "site-a", "properties": {"branch": "release"}}

        with patch.object(
            self.skill, "get_static_web_app", return_value={"exists": True, "name": "site-a"}
        ), patch.object(self.skill, "arm_request", return_value=FakeResponse(200, payload)) as mock_arm:
            result = self.skill.update_static_web_app(
                subscription_id="sub-123",
                resource_group="rg-dev",
                name="site-a",
                patch_properties={"branch": "release"},
                tags={"environment": "staging"},
            )

        self.assertEqual(payload, result)
        mock_arm.assert_called_once_with(
            "PATCH",
            "/subscriptions/sub-123/resourceGroups/rg-dev/providers/Microsoft.Web/staticSites/site-a",
            {"properties": {"branch": "release"}, "tags": {"environment": "staging"}},
        )

    def test_delete_static_web_app_requires_confirmation(self) -> None:
        with self.assertRaises(PermissionError):
            self.skill.delete_static_web_app("sub-123", "rg-dev", "site-a", confirm=False)

    def test_delete_static_web_app_returns_not_found_summary(self) -> None:
        with patch.object(
            self.skill,
            "get_static_web_app",
            return_value={"exists": False, "name": "site-a", "resourceGroup": "rg-dev"},
        ):
            result = self.skill.delete_static_web_app("sub-123", "rg-dev", "site-a", confirm=True)

        self.assertEqual(
            {
                "deleted": False,
                "reason": "ResourceNotFound",
                "name": "site-a",
                "resourceGroup": "rg-dev",
            },
            result,
        )


if __name__ == "__main__":
    unittest.main()