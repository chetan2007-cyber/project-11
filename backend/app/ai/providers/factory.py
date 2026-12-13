import re
from typing import Type, TypeVar

from pydantic import BaseModel

from app.ai.providers.base import AIProvider
from app.ai.providers.gemini import GeminiAIProvider
from app.ai.providers.openai import OpenAIProvider
from app.ai.validators.structured_output import (
    ExtractedDecision,
    ExtractedDraftTask,
    ExtractedFollowUpMeeting,
    IntentClassificationOutput,
    MeetingIntelligenceOutput,
    PresenterBriefOutput,
)
from app.core.config import get_settings
from app.core.constants import TaskPriority, VoiceIntent

T = TypeVar("T", bound=BaseModel)


class MockAIProvider(AIProvider):
    """Clearly labelled deterministic mock AI provider for local dev & automated tests without API keys."""

    name = "mock"

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_cls: Type[T],
    ) -> T:
        if schema_cls is MeetingIntelligenceOutput:
            # Extract segment IDs if present in prompt
            seg_ids = re.findall(r"\[seg:([0-9a-f\-]{36})\]", user_prompt)
            return MeetingIntelligenceOutput(
                meeting_summary="The team reviewed API development, testing, and deployment milestones.",
                important_discussions=["API module completion timeline", "Testing and deployment handoff"],
                key_decisions=[
                    ExtractedDecision(
                        decision="Complete API testing before production deployment.",
                        status="FINALIZED",
                        source_segment_ids=seg_ids[:1],
                    )
                ],
                follow_up_meetings=[
                    ExtractedFollowUpMeeting(
                        title="Release Readiness Review",
                        proposed_datetime=None,
                        requires_confirmation=True,
                    )
                ],
                draft_tasks=[
                    ExtractedDraftTask(
                        title="Complete API development module",
                        description="Finish core API endpoints and unit checks.",
                        priority=TaskPriority.HIGH,
                        estimated_duration=120,
                        confidence=0.94,
                        source_segment_ids=seg_ids[:1],
                    ),
                    ExtractedDraftTask(
                        title="Complete API testing",
                        description="Test all major API endpoints after development completes.",
                        priority=TaskPriority.HIGH,
                        estimated_duration=90,
                        dependencies=["Complete API development module"],
                        confidence=0.92,
                        source_segment_ids=seg_ids[1:2] if len(seg_ids) > 1 else seg_ids[:1],
                    ),
                    ExtractedDraftTask(
                        title="Handle production deployment",
                        description="Deploy verified build to production.",
                        priority=TaskPriority.MEDIUM,
                        estimated_duration=60,
                        dependencies=["Complete API testing"],
                        confidence=0.90,
                        source_segment_ids=seg_ids[2:3] if len(seg_ids) > 2 else seg_ids[:1],
                    ),
                ],
                unresolved_questions=[],
                risks_and_blockers=[],
            )  # type: ignore[return-value]

        if schema_cls is IntentClassificationOutput:
            return self._classify_mock_intent(user_prompt)  # type: ignore[return-value]

        if schema_cls is PresenterBriefOutput:
            return PresenterBriefOutput(
                agenda=["Review current sprint deliverables", "Resolve open blockers"],
                talking_points=["Highlight completed tasks and pending handoffs"],
                relevant_decisions=["Prioritize API stability before release"],
                outstanding_tasks=[],
                previous_meeting_outcomes=[],
                unresolved_blockers=[],
            )  # type: ignore[return-value]

        return schema_cls.model_validate({})

    def _classify_mock_intent(self, text: str) -> IntentClassificationOutput:
        lower = text.lower()
        lang = "kn" if any("\u0c80" <= ch <= "\u0cff" for ch in text) else "en"
        if "start recording" in lower or "ರೆಕಾರ್ಡಿಂಗ್ ಶುರು" in text:
            return IntentClassificationOutput(intent=VoiceIntent.START_RECORDING, language=lang, confidence=0.95)
        if "stop recording" in lower or "ರೆಕಾರ್ಡಿಂಗ್ ನಿಲ್ಲಿಸು" in text:
            return IntentClassificationOutput(intent=VoiceIntent.STOP_RECORDING, language=lang, confidence=0.95)
        if "complete" in lower or "finished" in lower or "done" in lower or "ಆಗಿದೆ" in text or "ಮುಗಿದಿದೆ" in text:
            return IntentClassificationOutput(
                intent=VoiceIntent.COMPLETE_TASK,
                language=lang,
                confidence=0.93,
                entities={"task_query": text},
            )
        if "remind" in lower or "reminder" in lower or "ರಿಮೈಂಡರ್" in text:
            return IntentClassificationOutput(
                intent=VoiceIntent.ADD_REMINDER,
                language=lang,
                confidence=0.92,
                entities={"raw_text": text},
            )
        if "schedule" in lower and ("meeting" in lower or "catch-up" in lower or "catchup" in lower):
            return IntentClassificationOutput(
                intent=VoiceIntent.SCHEDULE_MEETING,
                language=lang,
                confidence=0.94,
                entities={"prompt": text},
            )
        if "next meeting" in lower or "ಮುಂದಿನ ಮೀಟಿಂಗ್" in text:
            return IntentClassificationOutput(intent=VoiceIntent.QUERY_NEXT_MEETING, language=lang, confidence=0.92)
        if "next task" in lower or "ಮುಂದಿನ ಕೆಲಸ" in text:
            return IntentClassificationOutput(intent=VoiceIntent.GET_NEXT_TASK, language=lang, confidence=0.92)
        if "pending" in lower or "tasks today" in lower or "ಕೆಲಸ" in text or "schedule" in lower:
            return IntentClassificationOutput(intent=VoiceIntent.QUERY_SCHEDULE, language=lang, confidence=0.92)
        return IntentClassificationOutput(intent=VoiceIntent.UNKNOWN, language=lang, confidence=0.4)

    async def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        return "Summary generated in local mock mode."


def get_ai_provider() -> AIProvider:
    settings = get_settings()
    name = settings.AI_PROVIDER.lower()
    if name == "gemini" and settings.GEMINI_API_KEY:
        return GeminiAIProvider()
    if name == "openai" and settings.OPENAI_API_KEY:
        return OpenAIProvider()
    if name == "gemini" and not settings.GEMINI_API_KEY and settings.APP_ENV != "production":
        return MockAIProvider()
    if name == "openai" and not settings.OPENAI_API_KEY and settings.APP_ENV != "production":
        return MockAIProvider()
    if name == "mock":
        return MockAIProvider()
    return GeminiAIProvider()
