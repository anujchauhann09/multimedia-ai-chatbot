from backend.app.models.file import FileType

# maps MIME type -> FileType enum
_MIME_TO_FILE_TYPE: dict[str, FileType] = {
    # PDF
    "application/pdf": FileType.pdf,
    # Audio
    "audio/mpeg": FileType.audio,
    "audio/mp4": FileType.audio,
    "audio/wav": FileType.audio,
    "audio/x-wav": FileType.audio,
    "audio/ogg": FileType.audio,
    "audio/webm": FileType.audio,
    "audio/flac": FileType.audio,
    # Video
    "video/mp4": FileType.video,
    "video/mpeg": FileType.video,
    "video/ogg": FileType.video,
    "video/webm": FileType.video,
    "video/quicktime": FileType.video,
    "video/x-msvideo": FileType.video,
}

ALLOWED_MIME_TYPES = set(_MIME_TO_FILE_TYPE.keys())


def resolve_file_type(content_type: str) -> FileType:
    """
    map a MIME type to a FileType enum
    raises ValueError for unsupported types
    """
    file_type = _MIME_TO_FILE_TYPE.get(content_type)
    if file_type is None:
        raise ValueError(
            f"Unsupported file type '{content_type}'. "
            f"Allowed: {sorted(ALLOWED_MIME_TYPES)}"
        )
    return file_type
