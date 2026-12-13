import re
from app.core.constants import LanguageCode

_KANNADA_RE = re.compile(r"[\u0C80-\u0CFF]")
_LATIN_RE = re.compile(r"[A-Za-z]")


def detect_segment_language(text: str, hint: str | None = None) -> str:
    """
    Detect whether text is English (en), Kannada (kn), or Kannada-English code-mixed (kn-en).
    Preserves original script without artificial translation.
    """
    if not text or not text.strip():
        return hint or LanguageCode.EN.value

    has_kn = bool(_KANNADA_RE.search(text))
    has_en = bool(_LATIN_RE.search(text))

    if has_kn and has_en:
        return LanguageCode.KN_EN.value
    if has_kn:
        return LanguageCode.KN.value
    if has_en:
        # Check for common Romanized Kannada tokens if hint is kn or kn-en
        if hint in (LanguageCode.KN.value, LanguageCode.KN_EN.value):
            roman_kn_markers = ("namma", "naanu", "naavu", "maadi", "madbeku", "aagide", "ivattu", "naale", "kelasa", "kodu")
            lowered = text.lower()
            if any(m in lowered for m in roman_kn_markers):
                return LanguageCode.KN_EN.value
        return LanguageCode.EN.value
    return hint or LanguageCode.EN.value
