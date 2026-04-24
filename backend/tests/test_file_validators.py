import pytest

from backend.app.models.file import FileType
from backend.app.utils.file_validators import resolve_file_type


@pytest.mark.parametrize(
    "mime, expected",
    [
        ("application/pdf", FileType.pdf),
        ("audio/mpeg", FileType.audio),
        ("audio/wav", FileType.audio),
        ("video/mp4", FileType.video),
        ("video/webm", FileType.video),
    ],
)
def test_resolve_file_type_valid(mime: str, expected: FileType) -> None:
    assert resolve_file_type(mime) == expected


@pytest.mark.parametrize("mime", ["image/png", "text/plain", "application/zip", ""])
def test_resolve_file_type_invalid(mime: str) -> None:
    with pytest.raises(ValueError, match="Unsupported file type"):
        resolve_file_type(mime)
