from groq import APIConnectionError, APIStatusError, APITimeoutError, Groq

from src.app.core.config import Settings, get_settings

MAX_AUDIO_BYTES = 25 * 1024 * 1024
SUPPORTED_AUDIO_TYPES = {
    "audio/mp4",
    "audio/mpeg",
    "audio/mp3",
    "audio/ogg",
    "audio/opus",
    "audio/wav",
    "audio/x-wav",
    "audio/webm",
    "audio/m4a",
}
SUPPORTED_AUDIO_EXTENSIONS = {".m4a", ".mp3", ".mpeg", ".ogg", ".wav", ".webm"}


class AudioTranscriptionError(Exception):
    """Base class for safe audio transcription failures."""


class AudioTranscriptionUnavailable(AudioTranscriptionError):
    pass


class AudioTranscriptionTimeout(AudioTranscriptionError):
    pass


class AudioTranscriptionProviderFailure(AudioTranscriptionError):
    pass


class AudioValidationError(AudioTranscriptionError):
    pass


class AudioEmptyError(AudioValidationError):
    pass


class AudioTooLargeError(AudioValidationError):
    pass


class AudioFormatError(AudioValidationError):
    pass


def transcribe_audio(
    *,
    content: bytes,
    filename: str,
    content_type: str,
    language: str | None = None,
    settings: Settings | None = None,
) -> str:
    if not content:
        raise AudioEmptyError("Audio file is empty")
    if len(content) > MAX_AUDIO_BYTES:
        raise AudioTooLargeError("Audio file exceeds the supported size limit")

    media_type = content_type.split(";", maxsplit=1)[0].strip().lower()
    extension = "." + filename.rsplit(".", maxsplit=1)[-1].lower() if "." in filename else ""
    if media_type:
        is_supported_format = media_type in SUPPORTED_AUDIO_TYPES
    else:
        is_supported_format = extension in SUPPORTED_AUDIO_EXTENSIONS
    if not is_supported_format:
        raise AudioFormatError("Audio format is not supported")

    configured = settings or get_settings()
    api_key = configured.groq_api_key
    if api_key is None or not api_key.get_secret_value().strip():
        raise AudioTranscriptionUnavailable("Groq API key is not configured")

    request_options: dict[str, str] = {}
    if language:
        request_options["language"] = language

    try:
        client = Groq(
            api_key=api_key.get_secret_value(),
            timeout=configured.request_timeout_seconds,
        )
        response = client.audio.transcriptions.create(
            file=(filename, content, media_type or "application/octet-stream"),
            model=configured.groq_transcription_model,
            response_format="json",
            **request_options,
        )
    except APITimeoutError as exc:
        raise AudioTranscriptionTimeout("Groq transcription timed out") from exc
    except (APIConnectionError, APIStatusError) as exc:
        raise AudioTranscriptionProviderFailure("Groq transcription failed") from exc
    except Exception as exc:
        raise AudioTranscriptionProviderFailure("Audio transcription provider request failed") from exc

    text = getattr(response, "text", None)
    if not isinstance(text, str) or not text.strip():
        raise AudioTranscriptionProviderFailure("Groq returned an empty transcription")
    return text.strip()
