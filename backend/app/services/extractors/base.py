from abc import ABC, abstractmethod


class BaseExtractor(ABC):
    """contract all extractors must satisfy"""

    @abstractmethod
    async def extract(self, file_path: str) -> str:
        """extract plain text from a file... raises ExtractionError on failure"""
