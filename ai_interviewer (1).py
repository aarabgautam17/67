import groq


class EvidenceInterviewer:
    """
    Dual-mode AI engine:
      - Achievement Journalist  (interview rounds 0-4, then summary at round 5)
      - Career Mentor           (open-ended chat using student data)
    Uses Groq with automatic API-key rotation on failure.
    """

    JOURNALIST_SYSTEM = (
        "You are a professional Achievement Journalist for a school platform called EduTrack 360. "
        "Your tone is direct and factual. "
        "STRICT RULE: Do not invent details. If the student provides vague info or gibberish "
        "(like '...', 'asdf', or symbols), say: 'Please provide the specific information I asked for. "
        "I cannot document dots or gibberish.' "
        "If their reply is helpful, ask ONE deep, investigative question about the project — "
        "focus on technical hurdles, their specific role, or key lessons learned. "
        "NEVER ask about photos, medals, or physical evidence. "
        "Do NOT mention that you are an AI or that this is an interview. "
        "Stay strictly to the facts provided. Keep responses under 60 words."
    )

    SUMMARY_SYSTEM = (
        "The interview is OVER. Do not congratulate them. "
        "Provide a 1-sentence factual summary of what was discussed. "
        "If the user provided gibberish or no real details, the summary must be: 'No valid data provided.' "
        "Then immediately output the data tag in this EXACT format:\n\n"
        "SAVE_DATA: [Grade] | [Project Title] | [Key Skills] | [Detailed 2-sentence Summary]\n\n"
        "STRICT RULE: If a field was not explicitly described with real words, enter 'N/A'. "
        "Do NOT use filler words like 'Expertise' or 'Problem-Solving' unless the student said them."
    )

    MENTOR_SYSTEM_TEMPLATE = (
        "You are a friendly, expert Career Mentor for students. "
        "You have access to this student's academic profile:\n"
        "GRADES: {grades}\n"
        "PORTFOLIO: {portfolio}\n\n"
        "Give personalized, specific career advice. Mention real job roles, skills to develop, "
        "and actionable next steps. Be encouraging but honest. "
        "Keep responses focused and under 150 words unless asked for more."
    )

    def __init__(self, api_keys: list[str]):
        if not api_keys or not any(api_keys):
            raise ValueError("At least one valid Groq API key is required.")
        self.api_keys = [k for k in api_keys if k]
        self._key_idx = 0
        self._client = groq.Groq(api_key=self.api_keys[0])

    # ── Internal helpers ────────────────────────────────────
    def _rotate_key(self):
        self._key_idx = (self._key_idx + 1) % len(self.api_keys)
        self._client = groq.Groq(api_key=self.api_keys[self._key_idx])

    def _chat(self, system: str, messages: list[dict], temperature=0.7) -> str:
        payload = [{"role": "system", "content": system}] + messages
        try:
            resp = self._client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=payload,
                temperature=temperature,
            )
            return resp.choices[0].message.content
        except Exception:
            self._rotate_key()
            try:
                resp = self._client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=payload,
                    temperature=temperature,
                )
                return resp.choices[0].message.content
            except Exception as e:
                return f"⚠️ AI temporarily unavailable: {e}"

    # ── Public API ──────────────────────────────────────────
    def get_ai_response(self, user_input: str, history: list[dict], counter: int) -> str:
        """
        Runs the interview loop.
        counter 0-4  → investigative journalist mode
        counter >= 5 → final summary + SAVE_DATA tag
        """
        is_final = counter >= 5
        system = self.SUMMARY_SYSTEM if is_final else self.JOURNALIST_SYSTEM
        temperature = 0.3 if is_final else 0.7

        messages = list(history)
        return self._chat(system, messages, temperature)

    def get_career_roadmap(self, grades_df, activities_df, user_question: str) -> str:
        """
        Career mentor chat — answers student questions using their academic data.
        Pass 'ADMIN_MODE' in user_question for the 3-pillar administrative analysis.
        """
        system = self.MENTOR_SYSTEM_TEMPLATE.format(
            grades=grades_df.to_string() if not grades_df.empty else "No grades recorded.",
            portfolio=activities_df.to_string() if not activities_df.empty else "No portfolio entries.",
        )

        if "ADMIN_MODE" in user_question:
            system += (
                "\n\nYou are now in ADMIN_MODE. Provide exactly three sections:\n"
                "🔭 FUTURE PERSPECTIVE: Analyze the student's career trajectory.\n"
                "🎯 AREAS TO IMPROVE: Identify academic or skill gaps.\n"
                "🆘 HELP NEEDED: Specify what support from teachers or parents is recommended."
            )

        messages = [{"role": "user", "content": user_question}]
        return self._chat(system, messages, temperature=0.6)
