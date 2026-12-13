"""Verify configured AI, STT, TTS, and OAuth credentials."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings


def main() -> None:
    s = get_settings()
    checks = {
        "AI_PROVIDER": s.AI_PROVIDER,
        "GEMINI_API_KEY": bool(s.GEMINI_API_KEY),
        "OPENAI_API_KEY": bool(s.OPENAI_API_KEY),
        "STT_PROVIDER": s.STT_PROVIDER,
        "DEEPGRAM_API_KEY": bool(s.DEEPGRAM_API_KEY),
        "ASSEMBLYAI_API_KEY": bool(s.ASSEMBLYAI_API_KEY),
        "GOOGLE_OAUTH": bool(s.GOOGLE_CLIENT_ID and s.GOOGLE_CLIENT_SECRET),
        "MICROSOFT_OAUTH": bool(s.MICROSOFT_CLIENT_ID and s.MICROSOFT_CLIENT_SECRET),
    }
    for k, v in checks.items():
        print(f"{k}: {v}")


if __name__ == "__main__":
    main()
