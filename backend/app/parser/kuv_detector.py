from dataclasses import dataclass
import re
import unicodedata
from typing import ClassVar

from app.models.kuv_entry import KuvType


@dataclass
class KuvDetectionResult:
    kuv_type: str
    confidence_score: float
    matched_patterns: list[str]
    raw_text_snippet: str


class KuvDetector:
    patterns: ClassVar[list[tuple[str, re.Pattern[str]]]] = [
        ("pattern_6a", re.compile(r"§\s*6a\s+ods\.\s*2", re.IGNORECASE)),
        ("pattern_vrcholovy", re.compile(r"vrcholov[ýé]\s+manažment", re.IGNORECASE)),
        ("pattern_statutarny", re.compile(r"štatutárn[yý]\s+orgán", re.IGNORECASE)),
        ("pattern_nemoze", re.compile(r"nebolo\s+možné\s+určiť", re.IGNORECASE)),
        ("pattern_vynimka", re.compile(r"na\s+základe\s+zákonnej\s+výnimky", re.IGNORECASE)),
    ]

    def detect(self, text: str) -> KuvDetectionResult:
        normalized = unicodedata.normalize("NFC", text)
        matched_patterns: list[str] = []
        first_match_start: int | None = None

        for name, pattern in self.patterns:
            match = pattern.search(normalized)
            if match:
                matched_patterns.append(name)
                if first_match_start is None:
                    first_match_start = match.start()

        match_count = len(matched_patterns)

        if match_count >= 2:
            kuv_type = KuvType.MANAGEMENT_SUBSTITUTE.value
            confidence = 0.9
        elif match_count == 1:
            kuv_type = KuvType.MANAGEMENT_SUBSTITUTE.value
            confidence = 0.6
        else:
            kuv_type = KuvType.UNKNOWN.value
            confidence = 0.5

        if first_match_start is None:
            snippet = normalized[:500]
        else:
            start = max(0, first_match_start - 250)
            end = first_match_start + 250
            snippet = normalized[start:end]

        return KuvDetectionResult(
            kuv_type=kuv_type,
            confidence_score=confidence,
            matched_patterns=matched_patterns,
            raw_text_snippet=snippet,
        )
