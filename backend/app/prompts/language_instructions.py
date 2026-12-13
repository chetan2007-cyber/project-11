def get_language_instruction(preferred_language: str) -> str:
    if preferred_language == "kn":
        return (
            "Respond in natural, professional Kannada (ಕನ್ನಡ), preserving technical terms in English "
            "where standard in workplace speech. Understand Kannada, English, and code-mixed Kannada-English."
        )
    return (
        "Respond in clear, concise English. Understand English, Kannada, and code-mixed Kannada-English "
        "without mistranslating technical terms or names."
    )
