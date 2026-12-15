"""Rules for a record sent as a file, shared by the API and the web interface."""

from mts.core.exceptions import TransformationError


def decode_record(raw: bytes, limit: int) -> str:
    """Bytes read with limit + 1 -> the record as text, or a TransformationError."""
    if len(raw) > limit:
        raise TransformationError(
            "metadata_too_large", "Metadata exceeds configured limit"
        )
    try:
        metadata = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise TransformationError("invalid_request", "Use UTF-8 metadata") from exc
    if not metadata.strip():
        raise TransformationError("invalid_request", "Supply a non-empty metadata file")
    return metadata
