import os
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

os.environ.setdefault("GROQ_API_KEY", "test-key-not-used")

from fastapi.testclient import TestClient
from src.app.api.routes import tasks as task_routes
from src.app.main import app
from src.app.schemas.voice import InstructionPayload
from src.app.services.instruction import InstructionRejected, InstructionUnavailable
from src.app.services.transcription import MAX_AUDIO_BYTES, AudioTranscriptionUnavailable


class TranscribeApiTests(unittest.TestCase):
    def setUp(self) -> None:
        task_routes.tasks.clear()
        task_routes._next_task_id = 1
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self.client.close()

    @staticmethod
    def instruction(endpoint: str, method: str, params: dict[str, object]) -> InstructionPayload:
        return InstructionPayload(endpoint=endpoint, method=method, params=params)

    def post_manual(self, instruction: InstructionPayload, transcription: str = "Añade comprar leche"):
        with patch("src.app.api.routes.transcribe.interpret_instruction", return_value=instruction) as interpreter:
            response = self.client.post("/transcribe", json={"transcription": transcription})
        return response, interpreter

    def post_audio(self, instruction: InstructionPayload, transcription: str = "Añade comprar leche"):
        with (
            patch("src.app.api.routes.transcribe.transcribe_audio", return_value=transcription) as stt,
            patch("src.app.api.routes.transcribe.interpret_instruction", return_value=instruction) as interpreter,
        ):
            response = self.client.post(
                "/transcribe",
                files={"file": ("command.webm", b"audio-data", "audio/webm")},
                data={"language": "es"},
            )
        return response, stt, interpreter

    def test_manual_transcription_valid_and_contract(self) -> None:
        response, interpreter = self.post_manual(
            self.instruction("/tasks", "POST", {"title": "Comprar leche"})
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            set(response.json()),
            {"transcription", "instruction", "result"},
        )
        self.assertEqual(response.json(), {
            "transcription": "Añade comprar leche",
            "instruction": {"endpoint": "/tasks", "method": "POST", "params": {"title": "Comprar leche"}},
            "result": {"id": 1, "title": "Comprar leche", "done": False},
        })
        interpreter.assert_called_once_with("Añade comprar leche")

    def test_audio_uses_groq_transcription_and_shared_interpreter(self) -> None:
        response, stt, interpreter = self.post_audio(
            self.instruction("/tasks", "POST", {"title": "Comprar leche"})
        )
        self.assertEqual(response.status_code, 200)
        stt.assert_called_once()
        self.assertEqual(stt.call_args.kwargs["content"], b"audio-data")
        self.assertEqual(stt.call_args.kwargs["language"], "es")
        interpreter.assert_called_once_with("Añade comprar leche")

    def test_audio_empty_and_missing_file(self) -> None:
        empty = self.client.post(
            "/transcribe", files={"file": ("command.webm", b"", "audio/webm")}
        )
        missing = self.client.post("/transcribe", files={"other": ("x.webm", b"x", "audio/webm")})
        self.assertEqual(empty.status_code, 422)
        self.assertEqual(missing.status_code, 422)

    def test_audio_invalid_format_and_too_large(self) -> None:
        invalid = self.client.post(
            "/transcribe", files={"file": ("payload.bin", b"data", "application/octet-stream")}
        )
        with patch("src.app.api.routes.transcribe.transcribe_audio", side_effect=AssertionError("must reject before provider")):
            oversized = self.client.post(
                "/transcribe",
                files={"file": ("command.webm", b"x" * (MAX_AUDIO_BYTES + 1), "audio/webm")},
            )
        self.assertEqual(invalid.status_code, 415)
        self.assertEqual(oversized.status_code, 413)

    def test_audio_transcription_empty_and_provider_failure(self) -> None:
        with patch("src.app.api.routes.transcribe.transcribe_audio", return_value="   "):
            empty = self.client.post("/transcribe", files={"file": ("x.webm", b"audio", "audio/webm")})
        self.assertEqual(empty.status_code, 502)
        with patch("src.app.api.routes.transcribe.transcribe_audio", side_effect=RuntimeError("private")):
            failure = self.client.post("/transcribe", files={"file": ("x.webm", b"audio", "audio/webm")})
        self.assertEqual(failure.status_code, 502)
        self.assertNotIn("private", failure.text)

    def test_transcription_sdk_mock_receives_configured_model(self) -> None:
        fake_client = MagicMock()
        fake_client.audio.transcriptions.create.return_value = SimpleNamespace(text=" transcribed text ")
        with (
            patch("src.app.services.transcription.Groq", return_value=fake_client) as groq,
            patch("src.app.api.routes.transcribe.interpret_instruction", return_value=self.instruction("/tasks", "POST", {"title": "Task"})),
        ):
            response = self.client.post("/transcribe", files={"file": ("command.webm", b"audio-data", "audio/webm")})
        self.assertEqual(response.status_code, 200)
        kwargs = fake_client.audio.transcriptions.create.call_args.kwargs
        groq.assert_called_once()
        self.assertEqual(kwargs["model"], "whisper-large-v3-turbo")

    def test_create_and_list_share_crud_store(self) -> None:
        response, _ = self.post_manual(self.instruction("/tasks", "POST", {"title": "Shared"}))
        self.assertEqual(response.status_code, 200)
        listing, _ = self.post_manual(self.instruction("/tasks", "GET", {}), "lista")
        self.assertEqual(listing.json()["result"], [{"id": 1, "title": "Shared", "done": False}])
        self.assertEqual(self.client.get("/tasks").json(), listing.json()["result"])

    def test_patch_title_and_done(self) -> None:
        self.client.post("/tasks", json={"title": "Old"})
        title, _ = self.post_manual(self.instruction("/tasks/1", "PATCH", {"title": "New"}))
        done, _ = self.post_manual(self.instruction("/tasks/1", "PATCH", {"done": True}))
        self.assertEqual(title.json()["result"], {"id": 1, "title": "New", "done": False})
        self.assertEqual(done.json()["result"], {"id": 1, "title": "New", "done": True})

    def test_put_replaces_and_delete_removes(self) -> None:
        self.client.post("/tasks", json={"title": "Old"})
        replaced, _ = self.post_manual(self.instruction("/tasks/1", "PUT", {"title": "Replaced", "done": True}))
        deleted, _ = self.post_manual(self.instruction("/tasks/1", "DELETE", {}))
        self.assertEqual(replaced.json()["result"], {"id": 1, "title": "Replaced", "done": True})
        self.assertEqual(deleted.json()["result"], {"message": "Task 1 deleted successfully"})
        self.assertEqual(self.client.get("/tasks").json(), [])

    def test_nonexistent_id_is_404(self) -> None:
        response, _ = self.post_manual(self.instruction("/tasks/999", "PATCH", {"done": True}))
        self.assertEqual(response.status_code, 404)

    def test_invalid_manual_json_and_empty_transcription(self) -> None:
        invalid_json = self.client.post("/transcribe", content="{", headers={"content-type": "application/json"})
        empty = self.client.post("/transcribe", json={"transcription": "   "})
        self.assertEqual(invalid_json.status_code, 422)
        self.assertEqual(empty.status_code, 422)

    def test_instruction_rejection_and_invalid_instruction_do_not_mutate_tasks(self) -> None:
        task_routes.tasks.append({"id": 1, "title": "Existing", "done": False})
        task_routes._next_task_id = 2
        with patch("src.app.api.routes.transcribe.interpret_instruction", side_effect=InstructionRejected()):
            rejected = self.client.post("/transcribe", json={"transcription": "unclear"})
        self.assertEqual(rejected.status_code, 422)
        self.assertEqual(task_routes.tasks, [{"id": 1, "title": "Existing", "done": False}])
        unauthorized, _ = self.post_manual(self.instruction("/admin", "DELETE", {}))
        self.assertEqual(unauthorized.status_code, 502)
        self.assertEqual(len(task_routes.tasks), 1)

    def test_instruction_key_missing_is_controlled(self) -> None:
        with patch("src.app.api.routes.transcribe.interpret_instruction", side_effect=InstructionUnavailable()):
            response = self.client.post("/transcribe", json={"transcription": "lista"})
        self.assertEqual(response.status_code, 503)

    def test_transcription_key_missing_is_controlled(self) -> None:
        with patch(
            "src.app.api.routes.transcribe.transcribe_audio",
            side_effect=AudioTranscriptionUnavailable(),
        ):
            response = self.client.post("/transcribe", files={"file": ("x.webm", b"audio", "audio/webm")})
        self.assertEqual(response.status_code, 503)

    def test_instruction_endpoint_still_only_interprets(self) -> None:
        task_routes.tasks.clear()
        task_routes._next_task_id = 1
        with patch(
            "src.app.api.routes.instruction.interpret_instruction",
            return_value=self.instruction("/tasks", "POST", {"title": "Not executed"}),
        ):
            response = self.client.post("/instruction", json={"transcription": "add task"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(task_routes.tasks, [])
        self.assertEqual(task_routes._next_task_id, 1)

    def test_frontend_contract_and_openapi_routes_remain_available(self) -> None:
        schema = app.openapi()
        paths = schema["paths"]
        for path, method in (
            ("/instruction", "post"),
            ("/transcribe", "post"),
            ("/tasks", "get"),
            ("/tasks", "post"),
            ("/tasks/{task_id}", "put"),
            ("/tasks/{task_id}", "patch"),
            ("/tasks/{task_id}", "delete"),
        ):
            self.assertIn(method, paths[path])
        response_schema = schema["components"]["schemas"]["TranscribeFlowResponse"]["properties"]
        self.assertEqual(set(response_schema), {"transcription", "instruction", "result"})


if __name__ == "__main__":
    unittest.main()
