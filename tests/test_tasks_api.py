import unittest
import os

from fastapi.testclient import TestClient

# App settings require a Groq key at import time. This placeholder only lets
# task-route tests initialize configuration; no Groq request is made.
os.environ.setdefault("GROQ_API_KEY", "test-key-not-used")

from src.app.api.routes import tasks as task_routes
from src.app.main import app


class TaskApiTests(unittest.TestCase):
    def setUp(self) -> None:
        task_routes.tasks.clear()
        task_routes._next_task_id = 1
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self.client.close()

    def create_task(self, title: str = "Buy groceries", **extra: object):
        return self.client.post("/tasks", json={"title": title, **extra})

    def test_get_starts_empty(self) -> None:
        response = self.client.get("/tasks")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_create_uses_default_done_and_returns_created(self) -> None:
        response = self.create_task()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json(), {"id": 1, "title": "Buy groceries", "done": False})

    def test_create_accepts_done_and_strips_title(self) -> None:
        response = self.create_task("  Walk dog  ", done=True)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json(), {"id": 1, "title": "Walk dog", "done": True})

    def test_create_rejects_missing_title(self) -> None:
        response = self.client.post("/tasks", json={"done": False})
        self.assertEqual(response.status_code, 422)

    def test_create_rejects_empty_and_whitespace_titles(self) -> None:
        for title in ("", "   ", "\t\n"):
            with self.subTest(title=repr(title)):
                response = self.create_task(title)
                self.assertEqual(response.status_code, 422)

    def test_create_rejects_invalid_field_types(self) -> None:
        for payload in ({"title": 42}, {"title": "Valid", "done": "not-bool"}):
            with self.subTest(payload=payload):
                response = self.client.post("/tasks", json=payload)
                self.assertEqual(response.status_code, 422)

    def test_ids_are_distinct_and_not_reused_after_delete(self) -> None:
        first = self.create_task().json()
        second = self.create_task("Read book").json()
        self.assertEqual((first["id"], second["id"]), (1, 2))
        self.assertEqual(self.client.delete("/tasks/1").status_code, 200)
        third = self.create_task("Call Sam").json()
        self.assertEqual(third["id"], 3)

    def test_get_returns_all_tasks_as_json(self) -> None:
        self.create_task()
        self.create_task("Read book", done=True)
        response = self.client.get("/tasks")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            [
                {"id": 1, "title": "Buy groceries", "done": False},
                {"id": 2, "title": "Read book", "done": True},
            ],
        )

    def test_put_replaces_task_fields(self) -> None:
        self.create_task()
        response = self.client.put("/tasks/1", json={"title": "Buy bread", "done": True})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"id": 1, "title": "Buy bread", "done": True})

    def test_put_requires_title_and_done(self) -> None:
        for payload in ({"title": "Updated"}, {"done": True}, {}):
            with self.subTest(payload=payload):
                response = self.client.put("/tasks/1", json=payload)
                self.assertEqual(response.status_code, 422)

    def test_put_rejects_whitespace_title(self) -> None:
        self.create_task()
        response = self.client.put("/tasks/1", json={"title": "  ", "done": False})
        self.assertEqual(response.status_code, 422)

    def test_put_returns_404_for_missing_task(self) -> None:
        response = self.client.put("/tasks/999", json={"title": "Updated", "done": True})
        self.assertEqual(response.status_code, 404)

    def test_patch_updates_title_and_preserves_done(self) -> None:
        self.create_task()
        response = self.client.patch("/tasks/1", json={"title": "Updated"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"id": 1, "title": "Updated", "done": False})

    def test_patch_updates_done_and_preserves_title(self) -> None:
        self.create_task()
        response = self.client.patch("/tasks/1", json={"done": True})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"id": 1, "title": "Buy groceries", "done": True})

    def test_patch_rejects_empty_null_and_whitespace_changes(self) -> None:
        self.create_task()
        for payload in ({}, {"title": None}, {"done": None}, {"title": "  "}):
            with self.subTest(payload=payload):
                response = self.client.patch("/tasks/1", json=payload)
                self.assertEqual(response.status_code, 422)

    def test_patch_returns_404_for_missing_task(self) -> None:
        response = self.client.patch("/tasks/999", json={"done": True})
        self.assertEqual(response.status_code, 404)

    def test_delete_returns_json_confirmation_and_removes_task(self) -> None:
        self.create_task()
        response = self.client.delete("/tasks/1")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"message": "Task 1 deleted successfully"})
        self.assertEqual(self.client.get("/tasks").json(), [])

    def test_delete_returns_404_for_missing_task(self) -> None:
        response = self.client.delete("/tasks/999")
        self.assertEqual(response.status_code, 404)

    def test_end_to_end_crud_sequence(self) -> None:
        created = self.create_task("Write tests")
        self.assertEqual(created.status_code, 201)
        task_id = created.json()["id"]
        updated = self.client.patch(f"/tasks/{task_id}", json={"done": True})
        self.assertTrue(updated.json()["done"])
        replaced = self.client.put(
            f"/tasks/{task_id}", json={"title": "Review tests", "done": False}
        )
        self.assertEqual(replaced.json()["title"], "Review tests")
        self.assertEqual(self.client.delete(f"/tasks/{task_id}").status_code, 200)
        self.assertEqual(self.client.get("/tasks").json(), [])


if __name__ == "__main__":
    unittest.main()
