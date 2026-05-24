from __future__ import annotations

import importlib.util
import pathlib
import sys
import types
import unittest
from unittest.mock import patch


ROOT = pathlib.Path(__file__).resolve().parents[1]
ARM_PATH = ROOT / "utils" / "arm.py"


def load_arm_module():
    root_str = str(ROOT)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    spec = importlib.util.spec_from_file_location("azure_resource_group_arm_test", ARM_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class FakeResponse:
    def __init__(self, status_code: int, payload=None, text: str = "", headers=None):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}
        self.text = text
        self.headers = headers or {}

    def json(self):
        return self._payload


class ArmUtilsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.arm = load_arm_module()

    def test_build_resource_id(self) -> None:
        result = self.arm.build_resource_id("sub-123", "rg-dev")
        self.assertEqual(
            "/subscriptions/sub-123/resourceGroups/rg-dev",
            result,
        )

    def test_build_list_path(self) -> None:
        self.assertEqual(
            "/subscriptions/sub-123/resourcegroups",
            self.arm.build_list_path("sub-123"),
        )

    def test_extract_arm_error_returns_structured_payload(self) -> None:
        response = FakeResponse(
            409,
            payload={
                "error": {
                    "code": "Conflict",
                    "message": "Already exists",
                    "details": [{"message": "duplicate"}],
                }
            },
        )

        result = self.arm.extract_arm_error(response)

        self.assertEqual(409, result["status"])
        self.assertEqual("Conflict", result["code"])
        self.assertEqual("Already exists", result["message"])

    def test_arm_request_retries_transient_failures_then_returns_success(self) -> None:
        responses = [
            FakeResponse(429, text="Too Many Requests", headers={"Retry-After": "1"}),
            FakeResponse(503, text="Service Unavailable"),
            FakeResponse(200, payload={"value": []}),
        ]

        fake_requests = types.SimpleNamespace(
            request=lambda **kwargs: responses.pop(0),
        )

        with patch.dict(sys.modules, {"requests": fake_requests}), patch.object(
            self.arm, "build_headers", return_value={"Authorization": "Bearer token"}
        ), patch.object(self.arm.time, "sleep") as mock_sleep:
            result = self.arm.arm_request("GET", "/subscriptions/sub-123/resourcegroups")

        self.assertEqual(200, result.status_code)
        self.assertEqual(2, mock_sleep.call_count)

    def test_arm_request_returns_last_response_after_max_retries(self) -> None:
        responses = [FakeResponse(503, text="retry") for _ in range(4)]
        fake_requests = types.SimpleNamespace(
            request=lambda **kwargs: responses.pop(0),
        )

        with patch.dict(sys.modules, {"requests": fake_requests}), patch.object(
            self.arm, "build_headers", return_value={"Authorization": "Bearer token"}
        ), patch.object(self.arm.time, "sleep"):
            result = self.arm.arm_request(
                "GET",
                "/subscriptions/sub-123/resourcegroups",
                max_retries=3,
            )

        self.assertEqual(503, result.status_code)


if __name__ == "__main__":
    unittest.main()