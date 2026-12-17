import re
from typing import Any

from fastapi import HTTPException
from pydantic import ValidationError

from src.app.api.routes import tasks as task_routes
from src.app.schemas.voice import InstructionPayload, TaskCreate, TaskReplace, TaskUpdate
from src.app.services.instruction import InstructionPayloadValidationError


def execute_instruction(instruction: InstructionPayload) -> Any:
    """Execute only a validated task instruction using the existing CRUD handlers."""
    endpoint, method, params = instruction.endpoint, instruction.method, instruction.params

    if endpoint == "/tasks":
        if method == "GET" and not params:
            return task_routes.get_tasks()
        if method == "POST":
            payload = _validate_params(TaskCreate, params)
            return task_routes.create_task(payload)
        raise InstructionPayloadValidationError("Unsupported task collection operation")

    match = re.fullmatch(r"/tasks/([1-9][0-9]*)", endpoint)
    if not match:
        raise InstructionPayloadValidationError("Unsupported task route")

    task_id = int(match.group(1))
    if task_id > 2**63 - 1:
        raise InstructionPayloadValidationError("Task ID is outside the supported range")
    if method == "PUT":
        payload = _validate_params(TaskReplace, params)
        return task_routes.replace_task(task_id, payload)
    if method == "PATCH":
        payload = _validate_params(TaskUpdate, params)
        return task_routes.update_task(task_id, payload)
    if method == "DELETE" and not params:
        return task_routes.delete_task(task_id)
    raise InstructionPayloadValidationError("Unsupported task operation")


def _validate_params(model: type[TaskCreate] | type[TaskReplace] | type[TaskUpdate], params: dict[str, Any]):
    try:
        payload = model.model_validate(params)
    except ValidationError as exc:
        raise InstructionPayloadValidationError("Task parameters are invalid") from exc

    # Reject unknown fields rather than silently inheriting Pydantic's default ignore behavior.
    if set(params) != set(payload.model_fields_set):
        raise InstructionPayloadValidationError("Task parameters contain unsupported fields")
    return payload