import json
import os
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

os.environ.setdefault("GROQ_API_KEY", "test-key-not-used")

from fastapi.testclient import TestClient
from groq import APIConnectionError, APITimeoutError
from src.app.core.config import Settings
from src.app.main import app
from src.app.services.instruction import InstructionUnavailable, interpret_instruction


class InstructionApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self.client.close()

    def mock_completion(self, response_json: str):
        response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=response_json))]
        )
        client = MagicMock()
        client.chat.completions.create.return_value = response
        return patch("src.app.services.instruction.Groq", return_value=client), client

    def request_with_mock(self, payload: dict[str, object], response_json: str):
        patcher, client = self.mock_completion(response_json)
        with patcher:
            response = self.client.post("/instruction", json=payload)
        return response, client

    def test_valid_instruction_returns_only_contract_fields(self) -> None:
        response, client = self.request_with_mock(
            {"transcription": "Añade comprar leche"},
            '{"endpoint":"/tasks","method":"POST","params":{"title":"Comprar leche"}}',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"endpoint": "/tasks", "method": "POST", "params": {"title": "Comprar leche"}},
        )
        self.assertEqual(set(response.json()), {"endpoint", "method", "params"})
        client.chat.completions.create.assert_called_once()
        call = client.chat.completions.create.call_args.kwargs
        self.assertEqual(call["response_format"], {"type": "json_object"})
        self.assertEqual(call["model"], "llama-3.1-8b-instant")

    def test_model_routing_recognition_for_allowed_operations(self) -> None:
        cases = (
            ("POST", "/tasks", {"title": "Comprar leche"}),
            ("GET", "/tasks", {}),
            ("PATCH", "/tasks/12", {"done": True}),
            ("PUT", "/tasks/12", {"title": "Comprar pan", "done": False}),
            ("DELETE", "/tasks/12", {}),
        )
        for method, endpoint, params in cases:
            with self.subTest(method=method):
                response, _ = self.request_with_mock(
                    {"transcription": "instrucción natural"},
                    json.dumps({"endpoint": endpoint, "method": method, "params": params}),
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {"endpoint": endpoint, "method": method, "params": params})

    def test_empty_transcription_is_rejected_before_provider_call(self) -> None:
        response = self.client.post("/instruction", json={"transcription": "   "})
        self.assertEqual(response.status_code, 422)

    def test_malformed_json_is_rejected(self) -> None:
        response, _ = self.request_with_mock(
            {"transcription": "haz algo"}, '{"endpoint":"/tasks",'
        )
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["detail"], "Instruction service returned an invalid response")

    def test_unauthorized_routes_are_rejected(self) -> None:
        for endpoint in ("/admin", "/tasks/1/../../admin", "/tasks/0", "/tasks/not-an-id"):
            with self.subTest(endpoint=endpoint):
                response, _ = self.request_with_mock(
                    {"transcription": "haz algo"},
                    json.dumps({"endpoint": endpoint, "method": "GET", "params": {}}),
                )
                self.assertEqual(response.status_code, 502)

    def test_disallowed_methods_are_rejected(self) -> None:
        response, _ = self.request_with_mock(
            {"transcription": "haz algo"},
            '{"endpoint":"/tasks","method":"DELETE","params":{}}',
        )
        self.assertEqual(response.status_code, 502)

    def test_invalid_params_extra_fields_and_wrong_types_are_rejected(self) -> None:
        invalid_outputs = (
            {"endpoint": "/tasks", "method": "POST", "params": {"done": False}},
            {"endpoint": "/tasks", "method": "POST", "params": {"title": "   "}},
            {"endpoint": "/tasks", "method": "POST", "params": {"title": "ok", "done": "yes"}},
            {"endpoint": "/tasks/3", "method": "PUT", "params": {"title": "x", "done": False, "evil": 1}},
            {"endpoint": "/tasks/3", "method": "PATCH", "params": {"done": 1}},
            {"endpoint": "/tasks/3", "method": "DELETE", "params": {"title": "x"}},
        )
        for output in invalid_outputs:
            with self.subTest(output=output):
                response, _ = self.request_with_mock(
                    {"transcription": "haz algo"}, json.dumps(output)
                )
                self.assertEqual(response.status_code, 502)

    def test_missing_or_extra_envelope_fields_are_rejected(self) -> None:
        for output in (
            {"endpoint": "/tasks", "method": "GET"},
            {"endpoint": "/tasks", "method": "GET", "params": {}, "extra": "x"},
        ):
            with self.subTest(output=output):
                response, _ = self.request_with_mock(
                    {"transcription": "lista"}, json.dumps(output)
                )
                self.assertEqual(response.status_code, 502)

    def test_provider_ambiguous_signal_is_controlled_rejection(self) -> None:
        response, _ = self.request_with_mock(
            {"transcription": "haz algo ambiguo"},
            '{"error":"ambiguous_or_incomplete"}',
        )
        self.assertEqual(response.status_code, 422)

    def test_provider_connection_failure_is_sanitized(self) -> None:
        patcher, client = self.mock_completion("{}")
        client.chat.completions.create.side_effect = APIConnectionError(
            request=MagicMock(), message="private provider detail"
        )
        with patcher:
            response = self.client.post("/instruction", json={"transcription": "lista"})
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("private provider detail", response.text)

    def test_provider_timeout_is_sanitized(self) -> None:
        patcher, client = self.mock_completion("{}")
        client.chat.completions.create.side_effect = APITimeoutError(request=MagicMock())
        with patcher:
            response = self.client.post("/instruction", json={"transcription": "lista"})
        self.assertEqual(response.status_code, 504)

    def test_missing_api_key_is_reported_without_provider_call(self) -> None:
        settings = Settings(groq_api_key=None)
        with patch("src.app.services.instruction.Groq") as groq_client:
            with self.assertRaises(InstructionUnavailable):
                interpret_instruction("lista", settings=settings)
        groq_client.assert_not_called()

    def test_instruction_does_not_execute_crud_operation(self) -> None:
        from src.app.api.routes import tasks as task_routes

        task_routes.tasks.clear()
        task_routes._next_task_id = 1
        response, _ = self.request_with_mock(
            {"transcription": "añade comprar leche"},
            '{"endpoint":"/tasks","method":"POST","params":{"title":"Comprar leche"}}',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(task_routes.tasks, [])
        self.assertEqual(task_routes._next_task_id, 1)


if __name__ == "__main__":
    unittest.main()
