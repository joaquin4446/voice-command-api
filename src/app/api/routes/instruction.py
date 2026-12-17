from fastapi import APIRouter, HTTPException, status

from src.app.schemas.voice import InstructionPayload, InstructionRequest
from src.app.services.instruction import (
    InstructionPayloadValidationError,
    InstructionProviderFailure,
    InstructionRejected,
    InstructionTimeout,
    InstructionUnavailable,
    interpret_instruction,
)

router = APIRouter(tags=["instruction"])


@router.post("/instruction", response_model=InstructionPayload)
def route_instruction(
    payload: InstructionRequest,
) -> InstructionPayload:
    try:
        return interpret_instruction(payload.transcription)
    except InstructionRejected as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except InstructionUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Instruction service is not configured",
        ) from exc
    except InstructionTimeout as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Instruction service timed out",
        ) from exc
    except InstructionPayloadValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Instruction service returned an invalid response",
        ) from exc
    except InstructionProviderFailure as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Instruction service is unavailable",
        ) from exc
