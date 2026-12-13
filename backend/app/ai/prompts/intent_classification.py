from app.prompts.bilingual_commands import BILINGUAL_INTENT_EXAMPLES


def build_intent_classification_prompt() -> str:
    return f"""You are HuddlePilot Voice Intent Classifier.
Classify the user's spoken command (English, Kannada, or Kannada-English code-mixed) into one of the allowed VoiceIntent enum values.
Extract relevant entities (e.g., task_query, reminder_time, meeting_title, deadline) and return strict JSON matching IntentClassificationOutput.
{BILINGUAL_INTENT_EXAMPLES}
"""
