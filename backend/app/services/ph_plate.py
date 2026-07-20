"""Validation and conservative OCR correction for selected Philippine plates.

The defaults cover the formats selected for this project, not every plate
series ever issued by the LTO. Additional formats can be added through
``supported_patterns`` without changing the correction pipeline.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re


MIN_OCR_CONFIDENCE = 0.50
MAX_CORRECTIONS = 2

LETTER_CORRECTIONS = {"0": "O", "1": "I", "2": "Z", "5": "S", "6": "G", "8": "B"}
DIGIT_CORRECTIONS = {"O": "0", "Q": "0", "D": "0", "I": "1", "L": "1", "Z": "2", "S": "5", "G": "6", "B": "8"}

# Lower values are preferred when two candidates need the same number of edits.
CONVERSION_PENALTY = {
    ("0", "O"): 1, ("O", "0"): 1, ("I", "1"): 1, ("1", "I"): 1,
    ("L", "1"): 1, ("S", "5"): 1, ("5", "S"): 1, ("B", "8"): 1,
    ("8", "B"): 1, ("Q", "0"): 2, ("D", "0"): 2, ("Z", "2"): 2,
    ("2", "Z"): 2, ("G", "6"): 2, ("6", "G"): 2,
}


@dataclass(frozen=True)
class PlatePattern:
    name: str
    template: str

    @property
    def regex(self) -> str:
        pieces = {"L": "[A-Z]", "N": "[0-9]"}
        return "^" + "".join(pieces[char] for char in self.template) + "$"


DEFAULT_PATTERNS = (
    PlatePattern("four_wheeled_modern", "LLLNNNN"),
    PlatePattern("motorcycle_or_legacy_private", "LLLNNN"),
)


@dataclass
class PhilippinePlateResult:
    raw_text: str | None
    normalized_text: str
    final_text: str | None = None
    matched_pattern: str | None = None
    ocr_confidence: float | None = None
    is_valid: bool = False
    was_corrected: bool = False
    is_ambiguous: bool = False
    correction_count: int = 0
    corrections: list[dict] = field(default_factory=list)
    rejection_reason: str | None = None

    def as_dict(self) -> dict:
        return asdict(self)


def normalize_ocr(text: str | None) -> str:
    return re.sub(r"[^A-Z0-9]", "", (text or "").strip().upper())


def normalize_confidence(confidence: float | None) -> float | None:
    if confidence is None:
        return None
    value = float(confidence)
    if value > 1:
        value /= 100
    return max(0.0, min(1.0, value))


def _coerce_pattern(value: PlatePattern | str, index: int) -> PlatePattern:
    if isinstance(value, PlatePattern):
        return value
    if value and set(value) <= {"L", "N"}:
        return PlatePattern(f"custom_{index}", value)
    match = re.fullmatch(r"\^?\[A-Z\]\{(\d+)\}\[0-9\]\{(\d+)\}\$?", value)
    if match:
        return PlatePattern(f"custom_{index}", "L" * int(match.group(1)) + "N" * int(match.group(2)))
    raise ValueError(f"Unsupported plate-pattern definition: {value!r}")


def process_philippine_plate(
    raw_text: str | None,
    ocr_confidence: float | None = None,
    supported_patterns: list[PlatePattern | str] | tuple[PlatePattern, ...] | None = None,
    *,
    min_ocr_confidence: float = MIN_OCR_CONFIDENCE,
    max_corrections: int = MAX_CORRECTIONS,
    allow_low_confidence: bool = False,
) -> PhilippinePlateResult:
    """Validate OCR against configured plate layouts using zero-based corrections."""
    normalized = normalize_ocr(raw_text)
    confidence = normalize_confidence(ocr_confidence)
    result = PhilippinePlateResult(raw_text=raw_text, normalized_text=normalized, ocr_confidence=confidence)

    if not normalized:
        result.rejection_reason = "UNREADABLE_PLATE"
        return result
    # Whitespace, dots, and hyphens are common separators. Other removed symbols
    # are treated as unreadable characters instead of silently closing a gap.
    removed = re.sub(r"[A-Za-z0-9.\-\s]", "", raw_text or "")
    if removed:
        result.rejection_reason = "INVALID_PLATE_FORMAT"
        return result
    if confidence is not None and confidence < min_ocr_confidence and not allow_low_confidence:
        result.rejection_reason = "LOW_OCR_CONFIDENCE"
        return result

    configured = [_coerce_pattern(item, i) for i, item in enumerate(supported_patterns or DEFAULT_PATTERNS)]
    same_length = [pattern for pattern in configured if len(pattern.template) == len(normalized)]
    if not same_length:
        result.rejection_reason = "INVALID_PLATE_FORMAT"
        return result
    # Do not reinterpret a two-letter/four-digit read as a three-letter/
    # three-digit motorcycle plate by changing its first digit into a letter.
    # This shape is more safely treated as a missing or shifted character.
    if re.fullmatch(r"[A-Z]{2}[0-9]{4}", normalized):
        result.rejection_reason = "INVALID_PLATE_FORMAT"
        return result

    for pattern in same_length:
        if re.fullmatch(pattern.regex, normalized):
            result.final_text = normalized
            result.matched_pattern = pattern.name
            result.is_valid = True
            return result

    candidates: list[tuple[tuple[int, int], str, PlatePattern, list[dict]]] = []
    over_limit = False
    for pattern in same_length:
        corrected: list[str] = []
        changes: list[dict] = []
        penalty = 0
        for position, (character, expected) in enumerate(zip(normalized, pattern.template)):
            if expected == "L" and "A" <= character <= "Z":
                replacement = character
            elif expected == "N" and character.isdigit():
                replacement = character
            else:
                replacement = (LETTER_CORRECTIONS if expected == "L" else DIGIT_CORRECTIONS).get(character)
                if replacement is None:
                    break
                changes.append({
                    "position": position,
                    "original": character,
                    "replacement": replacement,
                    "expected_type": "letter" if expected == "L" else "digit",
                })
                penalty += CONVERSION_PENALTY.get((character, replacement), 3)
            corrected.append(replacement)
        else:
            candidate = "".join(corrected)
            if re.fullmatch(pattern.regex, candidate):
                if len(changes) > max_corrections:
                    over_limit = True
                else:
                    candidates.append(((len(changes), penalty), candidate, pattern, changes))

    if not candidates:
        result.rejection_reason = "TOO_MANY_CORRECTIONS" if over_limit else "INVALID_PLATE_FORMAT"
        return result

    candidates.sort(key=lambda item: (item[0], item[1], item[2].name))
    best_score = candidates[0][0]
    best = [candidate for candidate in candidates if candidate[0] == best_score]
    if len({candidate[1] for candidate in best}) > 1:
        result.is_ambiguous = True
        result.rejection_reason = "AMBIGUOUS_PLATE"
        return result

    _, final_text, pattern, corrections = best[0]
    result.final_text = final_text
    result.matched_pattern = pattern.name
    result.is_valid = True
    result.was_corrected = bool(corrections)
    result.correction_count = len(corrections)
    result.corrections = corrections
    return result
