import json

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import ValidationError
from starlette.datastructures import UploadFile as StarletteUploadFile

from src.app.schemas.voice import InstructionRequest, TranscribeFlowResponse
from src.app.services.instruction import (
    InstructionPayloadValidationError,
    InstructionProviderFailure,
    InstructionRejected,
    InstructionTimeout,
    InstructionUnavailable,
    interpret_instruction,
)
from src.app.services.task_dispatch import execute_instruction
from src.app.services.transcription import (
    MAX_AUDIO_BYTES,
    AudioEmptyError,
    AudioFormatError,
    AudioTranscriptionProviderFailure,
    AudioTranscriptionTimeout,
    AudioTranscriptionUnavailable,
    AudioTooLargeError,
    AudioValidationError,
    transcribe_audio,
)

router = APIRouter(tags=["transcribe"])


@router.get("/")
async def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/transcribe", response_model=TranscribeFlowResponse)
async def transcribe_and_run_flow(request: Request) -> TranscribeFlowResponse:
    content_type = request.headers.get("content-type", "").lower()

    if content_type.startswith("application/json"):
        transcription = await _manual_transcription(request)
    elif content_type.startswith("multipart/form-data"):
        transcription = await _audio_transcription(request)
    else:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Send JSON transcription or multipart audio",
        )

    try:
        instruction = interpret_instruction(transcription)
    except InstructionRejected as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Instruction is ambiguous or incomplete") from exc
    except InstructionUnavailable as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Instruction service is not configured") from exc
    except InstructionTimeout as exc:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="Instruction service timed out") from exc
    except InstructionPayloadValidationError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Instruction service returned an invalid response") from exc
    except InstructionProviderFailure as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Instruction service is unavailable") from exc

    try:
        result = execute_instruction(instruction)
    except HTTPException:
        raise
    except InstructionPayloadValidationError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Instruction is not executable") from exc

    return TranscribeFlowResponse(
        transcription=transcription,
        instruction=instruction,
        result=result,
    )


async def _manual_transcription(request: Request) -> str:
    try:
        body = await request.json()
        payload = InstructionRequest.model_validate(body)
    except (json.JSONDecodeError, ValidationError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A non-empty transcription is required",
        ) from exc

    transcription = payload.transcription.strip()
    if not transcription:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="A non-empty transcription is required")
    return transcription


async def _audio_transcription(request: Request) -> str:
    content_length = request.headers.get("content-length")
    if content_length and content_length.isdigit() and int(content_length) > MAX_AUDIO_BYTES + 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Audio file exceeds the supported size limit")

    try:
        form = await request.form()
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid multipart form") from exc

    upload = form.get("file")
    if not isinstance(upload, StarletteUploadFile):
        await form.close()
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Audio file is required")

    try:
        language_value = form.get("language")
        language = language_value.strip() if isinstance(language_value, str) and language_value.strip() else None
        content = await upload.read(MAX_AUDIO_BYTES + 1)
        if len(content) > MAX_AUDIO_BYTES:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Audio file exceeds the supported size limit")
        try:
            transcription = transcribe_audio(
                content=content,
                filename=upload.filename or "audio",
                content_type=upload.content_type or "",
                language=language,
            )
        except AudioValidationError as exc:
            if isinstance(exc, AudioEmptyError):
                code = status.HTTP_422_UNPROCESSABLE_ENTITY
                detail = "Audio file is empty"
            elif isinstance(exc, AudioTooLargeError):
                code = status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
                detail = "Audio file exceeds the supported size limit"
            elif isinstance(exc, AudioFormatError):
                code = status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
                detail = "Audio format is not supported"
            else:
                code = status.HTTP_422_UNPROCESSABLE_ENTITY
                detail = "Audio file is invalid"
            raise HTTPException(status_code=code, detail=detail) from exc
        except AudioTranscriptionUnavailable as exc:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Transcription service is not configured") from exc
        except AudioTranscriptionTimeout as exc:
            raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="Audio transcription timed out") from exc
        except AudioTranscriptionProviderFailure as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Audio transcription failed") from exc
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Audio transcription failed") from exc
    finally:
        await form.close()

    if not transcription.strip():
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Audio transcription was empty")

    return transcription
