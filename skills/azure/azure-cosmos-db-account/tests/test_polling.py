from __future__ import annotations

import importlib.util
import pathlib
import sys
import types
import unittest
from unittest.mock import patch


ROOT = pathlib.Path(__file__).resolve().parents[1]
POLLING_PATH = ROOT / "utils" / "polling.py"


def load_polling_module():
    root_str = str(ROOT)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    spec = importlib.util.spec_from_file_location(
        "azure_cosmos_db_account_polling_test", POLLING_PATH
    )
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

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}: {self.text}")


class PollingUtilsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.polling = load_polling_module()

    def test_poll_returns_payload_for_non_async_success_response(self) -> None:
        response = FakeResponse(200, payload={"name": "cosmosacctdemo"}, text="has-body")
        fake_requests = types.SimpleNamespace(HTTPError=RuntimeError)

        with patch.dict(sys.modules, {"requests": fake_requests}):
            result = self.polling.poll_long_running_operation(response)
        self.assertEqual({"name": "cosmosacctdemo"}, result)

    def test_poll_returns_succeeded_when_non_async_response_has_no_body(self) -> None:
        response = FakeResponse(204, payload={}, text="")
        fake_requests = types.SimpleNamespace(HTTPError=RuntimeError)

        with patch.dict(sys.modules, {"requests": fake_requests}):
            result = self.polling.poll_long_running_operation(response)
        self.assertEqual({"status": "Succeeded"}, result)

    def test_poll_follows_location_until_success(self) -> None:
        initial = FakeResponse(202, headers={"Location": "https://example/poll"})
        poll_responses = [
            FakeResponse(200, payload={"status": "InProgress"}, text="progress"),
            FakeResponse(200, payload={"status": "Succeeded", "id": "op-1"}, text="done"),
        ]

        fake_requests = types.SimpleNamespace(
            HTTPError=RuntimeError,
            get=lambda *args, **kwargs: poll_responses.pop(0),
        )

        with patch.dict(sys.modules, {"requests": fake_requests}), patch.object(
            self.polling, "build_headers", return_value={"Authorization": "Bearer token"}
        ), patch.object(self.polling.time, "sleep") as mock_sleep:
            result = self.polling.poll_long_running_operation(initial)

        self.assertEqual("Succeeded", result["status"])
        mock_sleep.assert_called_once_with(2)

    def test_poll_raises_on_failed_async_operation(self) -> None:
        initial = FakeResponse(202, headers={"Location": "https://example/poll"})
        fake_requests = types.SimpleNamespace(
            HTTPError=RuntimeError,
            get=lambda *args, **kwargs: FakeResponse(
                200,
                payload={"status": "Failed", "error": {"message": "boom"}},
                text="failed",
            ),
        )

        with patch.dict(sys.modules, {"requests": fake_requests}), patch.object(
            self.polling, "build_headers", return_value={"Authorization": "Bearer token"}
        ):
            with self.assertRaises(RuntimeError):
                self.polling.poll_long_running_operation(initial)

    def test_poll_raises_timeout_when_operation_never_completes(self) -> None:
        initial = FakeResponse(202, headers={"Location": "https://example/poll"})
        fake_requests = types.SimpleNamespace(
            HTTPError=RuntimeError,
            get=lambda *args, **kwargs: FakeResponse(
                200,
                payload={"status": "InProgress"},
                text="progress",
            ),
        )

        times = [0, 1, 3]

        with patch.dict(sys.modules, {"requests": fake_requests}), patch.object(
            self.polling, "build_headers", return_value={"Authorization": "Bearer token"}
        ), patch.object(self.polling.time, "sleep"), patch.object(
            self.polling.time, "time", side_effect=times
        ):
            with self.assertRaises(TimeoutError):
                self.polling.poll_long_running_operation(initial, timeout_seconds=2)


if __name__ == "__main__":
    unittest.main()
