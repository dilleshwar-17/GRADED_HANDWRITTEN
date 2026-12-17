"""Rubric-based grading engine for transcriptions.

Supports both AI Gateway and direct OpenAI credentials with automatic
fallback (see app/llm.py). Without any usable credential it uses a clearly
labelled heuristic fallback - it never pretends to be an LLM.
"""

from typing import Dict, Any, Optional

from openai import OpenAI

from app.config import VISION_MODEL
from app.llm import Credential, credentials, _redact


class GradingService:
    """Grades student transcriptions against answer keys and rubrics."""

    def __init__(self, api_key: Optional[str] = None):
        if api_key:
            self._candidates = [Credential("explicit", OpenAI(api_key=api_key))]
        else:
            self._candidates = credentials()
        self.api_key = api_key or None
        self.client = self._candidates[0].client if self._candidates else None

    def grade_transcription(
        self,
        transcription: str,
        question: str,
        answer_key: str,
        max_marks: float,
        rubric: Optional[Any] = None
    ) -> Dict[str, Any]:
        """Grades a transcribed student answer against question and answer key."""
        if not self.client:
            # Fallback heuristic grading if no API key
            score = max_marks if answer_key.strip().lower() in transcription.lower() else (max_marks * 0.5 if transcription.strip() else 0.0)
            return {
                "marks": score,
                "explanation": "Heuristic fallback grading (no LLM credential configured)."
            }

        prompt = f"""You are an expert educator grading a student's transcribed answer.
Question: {question}
Answer Key: {answer_key}
Maximum Marks: {max_marks}
Rubric: {rubric or 'Grade based on accuracy and completeness.'}

Student Transcription:
\"\"\"{transcription}\"\"\"

Evaluate the transcription against the answer key and rubric. Provide awarded marks and a clear explanation.
Return JSON format:
{{
    "marks": <float>,
    "explanation": "<string>"
}}"""

        errors = []
        for cred in self._candidates:
            try:
                response = cred.client.chat.completions.create(
                    model=VISION_MODEL,
                    messages=[
                        {"role": "system", "content": "You are a fair and rigorous teacher grading student answers."},
                        {"role": "user", "content": prompt}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.0
                )

                import json
                result = json.loads(response.choices[0].message.content or "{}")
                return {
                    "marks": float(result.get("marks", 0.0)),
                    "explanation": result.get("explanation", ""),
                    "graded_by": cred.label,
                }
            except Exception as e:
                errors.append(f"{cred.label}: {type(e).__name__}: {_redact(str(e))[:160]}")

        return {
            "marks": 0.0,
            "explanation": "Grading error: " + "; ".join(errors),
        }
