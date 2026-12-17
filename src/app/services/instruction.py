import json
import re
from typing import Any

from groq import APIConnectionError, APIStatusError, APITimeoutError, Groq
from groq.types.chat.chat_completion import ChatCompletion
from pydantic import ConfigDict, ValidationError

from src.app.core.config import Settings, get_settings
from src.app.schemas.voice import InstructionPayload

SYSTEM_PROMPT = """You translate a user's natural-language task-list instruction into one routing JSON object.
Return only a JSON object with exactly these keys: endpoint, method, params. No prose or Markdown.
Allowed routes and methods are exactly:
- GET /tasks: params must be {}
- POST /tasks: params must contain title (non-empty string); optional done (boolean)
- PUT /tasks/{task_id}: params must contain title (non-empty string) and done (boolean)
- PATCH /tasks/{task_id}: params must contain at least one of title (non-empty string) and done (boolean)
- DELETE /tasks/{task_id}: params must be {}
For item operations, task_id must be an integer explicitly identified by the user; never invent IDs.
Use PUT only for full replacement, PATCH only for partial modification. Represent done as a JSON boolean.
Include only fields accepted by the selected operation. Do not invent a missing title, ID, or other required value.
If the request is ambiguous, unrelated, or lacks information required for a valid operation, do not guess: return the JSON object {"error":"ambiguous_or_incomplete"} instead.
"""


class InstructionError(Exception):
    """Base class for safe, user-facing instruction interpretation errors."""


class InstructionRejected(InstructionError):
    pass


class InstructionUnavailable(InstructionError):
    pass


class InstructionProviderFailure(InstructionError):
    pass


class InstructionTimeout(InstructionProviderFailure):
    pass


class InstructionPayloadValidationError(InstructionError):
    pass


class _ModelRejection(Exception):
    pass


class _InstructionEnvelope(InstructionPayload):
    """Strict model-output envelope; unlike the public response, reject extra keys."""

    model_config: ConfigDict = {"extra": "forbid"}


def _model_settings(settings: Settings) -> Settings:
    if not settings.groq_api_key or not settings.groq_api_key.get_secret_value().strip():
        raise InstructionUnavailable("Groq API key is not configured")
    return settings


def _parse_and_validate(content: str) -> InstructionPayload:
    try:
        raw: Any = json.loads(content)
    except (json.JSONDecodeError, TypeError) as exc:
        raise InstructionPayloadValidationError("Groq returned invalid JSON") from exc

    if not isinstance(raw, dict):
        raise InstructionPayloadValidationError("Groq response must be a JSON object")
    if set(raw) == {"error"} and raw.get("error") == "ambiguous_or_incomplete":
        raise _ModelRejection
    if set(raw) != {"endpoint", "method", "params"}:
        raise InstructionPayloadValidationError("Groq response must contain exactly endpoint, method, and params")

    try:
        envelope: _InstructionEnvelope = _InstructionEnvelope.model_validate(raw)
    except ValidationError as exc:
        raise InstructionPayloadValidationError("Groq response has an invalid instruction structure") from exc

    endpoint, method, params = envelope.endpoint, envelope.method.upper(), envelope.params
    if endpoint == "/tasks":
        allowed = {"GET": set(), "POST": {"title", "done"}}
        if method not in allowed or envelope.method != method:
            raise InstructionPayloadValidationError("Method is not allowed for this route")
        if method == "GET" and params:
            raise InstructionPayloadValidationError("GET /tasks does not accept parameters")
        if method == "POST":
            if set(params) - allowed[method] or not _valid_title(params.get("title")):
                raise InstructionPayloadValidationError("POST /tasks requires only a non-empty title and optional done")
            if "done" in params and not isinstance(params["done"], bool):
                raise InstructionPayloadValidationError("done must be a boolean")
    else:
        match: re.Match[str] | None = re.fullmatch(r"/tasks/([1-9][0-9]*)", endpoint)
        if not match:
            raise InstructionPayloadValidationError("Route is not allowed")
        task_id = int(match.group(1))
        if task_id > 2**63 - 1:
            raise InstructionPayloadValidationError("Task ID is outside the supported range")
        allowed = {"PUT": {"title", "done"}, "PATCH": {"title", "done"}, "DELETE": set()}
        if method not in allowed or envelope.method != method:
            raise InstructionPayloadValidationError("Method is not allowed for this route")
        if set(params) - allowed[method]:
            raise InstructionPayloadValidationError("Instruction contains unsupported parameters")
        if method == "DELETE" and params:
            raise InstructionPayloadValidationError("DELETE does not accept parameters")
        if method == "PUT":
            if set(params) != {"title", "done"} or not _valid_title(params.get("title")):
                raise InstructionPayloadValidationError("PUT requires title and done")
            if not isinstance(params["done"], bool):
                raise InstructionPayloadValidationError("done must be a boolean")
        if method == "PATCH":
            if not params:
                raise InstructionPayloadValidationError("PATCH requires at least one field")
            if "title" in params and not _valid_title(params["title"]):
                raise InstructionPayloadValidationError("title must be a non-empty string")
            if "done" in params and not isinstance(params["done"], bool):
                raise InstructionPayloadValidationError("done must be a boolean")

    return InstructionPayload(endpoint=endpoint, method=method, params=params)


def _valid_title(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def interpret_instruction(transcription: str, settings: Settings | None = None) -> InstructionPayload:
    if not transcription.strip():
        raise InstructionRejected("Transcription must not be empty")

    configured: Settings = _model_settings(settings or get_settings())
    try:
        client = Groq(
            api_key=configured.groq_api_key.get_secret_value(),
            timeout=configured.request_timeout_seconds,
        )
        response: ChatCompletion = client.chat.completions.create(
            model=configured.groq_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": transcription},
            ],
            response_format={"type": "json_object"},
            temperature=0,
        )
    except APITimeoutError as exc:
        raise InstructionTimeout("Groq request timed out") from exc
    except APIConnectionError as exc:
        raise InstructionProviderFailure("Could not connect to Groq") from exc
    except APIStatusError as exc:
        raise InstructionProviderFailure("Groq rejected or could not process the request") from exc
    except Exception as exc:
        # Avoid leaking SDK details, provider payloads, or credentials to clients.
        raise InstructionProviderFailure("Instruction provider request failed") from exc

    try:
        content: str | None = response.choices[0].message.content
        if not isinstance(content, str):
            raise InstructionPayloadValidationError("Groq response did not contain JSON text")
        return _parse_and_validate(content)
    except _ModelRejection as exc:
        raise InstructionRejected("Instruction is ambiguous or incomplete") from exc
