from backend.app.models.file import FileType
from backend.app.services.extractors.base import BaseExtractor
from backend.app.services.extractors.pdf_extractor import PDFExtractor
from backend.app.services.extractors.whisper_extractor import WhisperExtractor


def get_extractor(file_type: FileType) -> BaseExtractor:
    match file_type:
        case FileType.pdf:
            return PDFExtractor()
        case FileType.audio | FileType.video:
            return WhisperExtractor()
        case _:
            raise ValueError(f"No extractor available for file type: {file_type}")
