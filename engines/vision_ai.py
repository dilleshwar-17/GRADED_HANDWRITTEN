"""Approach C & D: OpenAI Vision AI integration for transcription and direct grading.

API-based only, handles errors gracefully, tracks token usage and processing time.
"""

import os
import time
import base64
from typing import Dict, Any, Optional
from openai import OpenAI
from .base import BaseEngine, EngineOutput
from app.config import (
    VISION_MODEL,
    VISION_MAX_TOKENS,
    VISION_TEMPERATURE,
)
from app.llm import Credential, credentials

class VisionAIEngine(BaseEngine):
    """Approach C/D: OpenAI Vision AI Engine.

    Supports both AI Gateway and direct OpenAI credentials with automatic
    fallback between them (see app/llm.py).
    """

    def __init__(self, api_key: Optional[str] = None):
        if api_key:
            from openai import OpenAI
            self._candidates = [Credential("explicit", OpenAI(api_key=api_key))]
        else:
            self._candidates = credentials()
        self.api_key = api_key or None
        self.client = self._candidates[0].client if self._candidates else None

    def _try_all(self, call):
        """Run ``call(client)`` against each credential; return (result, errors)."""
        errors = []
        for cred in self._candidates:
            try:
                return call(cred.client), errors
            except Exception as exc:
                from app.llm import _redact
                errors.append(f"{cred.label}: {type(exc).__name__}: {_redact(str(exc))[:160]}")
        return None, errors

    @property
    def engine_id(self) -> str:
        return "vision_ai"

    @property
    def version(self) -> str:
        return VISION_MODEL

    def _encode_image(self, image_path: str) -> tuple[str, str]:
        """Return (mime_type, base64_data) for a valid, size-capped image.

        Always re-encodes through Pillow as JPEG so the declared mime type
        matches the bytes - raw PDFs or mismatched formats are rejected by
        the Vision API otherwise. Large scans are downscaled to keep token
        cost bounded.
        """
        import io

        from PIL import Image

        with Image.open(image_path) as img:
            rgb = img.convert("RGB")
            max_dim = int(os.environ.get("VISION_MAX_DIM", "1400"))
            if max_dim and max(rgb.size) > max_dim:
                ratio = max_dim / max(rgb.size)
                rgb = rgb.resize((max(1, int(rgb.width * ratio)), max(1, int(rgb.height * ratio))))

            buffer = io.BytesIO()
            rgb.save(buffer, format="JPEG", quality=85)
        return "image/jpeg", base64.b64encode(buffer.getvalue()).decode("utf-8")

    def process_images(self, image_paths: list, system_content: Optional[str] = None, custom_prompt: Optional[str] = None) -> EngineOutput:
        """Send multiple page images in a single Vision API call.

        Used by direct grading (Approach D) so the model can see the whole
        answer booklet (all pages) before scoring - prevents it from
        hallucinating scores for questions it was never shown.
        """
        start_time = time.time()

        if not self.client:
            return EngineOutput(
                transcription="",
                confidence_score=0.0,
                processing_time_ms=0,
                model_version=self.version,
                error="blocked_pending_api_key: no LLM credential configured"
            )

        try:
            content: list = [{"type": "text", "text": custom_prompt or "Transcribe all handwritten text across these pages:"}]
            for p in image_paths:
                mime_type, base64_image = self._encode_image(p)
                content.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:{mime_type};base64,{base64_image}"}
                })

            def call(client):
                return client.chat.completions.create(
                    model=VISION_MODEL,
                    messages=[
                        {"role": "system", "content": system_content or "You are an expert educator. Follow the user's instructions precisely."},
                        {"role": "user", "content": content}
                    ],
                    max_tokens=VISION_MAX_TOKENS,
                    temperature=VISION_TEMPERATURE
                )

            response, errors = self._try_all(call)
            processing_time_ms = int((time.time() - start_time) * 1000)

            if response is None:
                return EngineOutput(
                    transcription="",
                    confidence_score=0.0,
                    processing_time_ms=processing_time_ms,
                    model_version=self.version,
                    error="; ".join(errors) or "no credential succeeded",
                )

            transcription = response.choices[0].message.content or ""

            return EngineOutput(
                transcription=transcription.strip(),
                confidence_score=0.95,
                raw_output={"usage": response.usage.model_dump() if hasattr(response, 'usage') else {},
                            "pages_sent": len(image_paths)},
                processing_time_ms=processing_time_ms,
                model_version=self.version
            )

        except Exception as e:
            processing_time_ms = int((time.time() - start_time) * 1000)
            return EngineOutput(
                transcription="",
                confidence_score=0.0,
                processing_time_ms=processing_time_ms,
                model_version=self.version,
                error=str(e)
            )

    def process_image(self, image_path: str, languages: Optional[list] = None, custom_prompt: Optional[str] = None) -> EngineOutput:
        """Transcribes handwritten text from an image using OpenAI Vision API.

        Args:
            image_path: Path to the image file
            languages: Optional language hints (not used for Vision API)
            custom_prompt: Optional custom prompt to override default transcription prompt
        """
        start_time = time.time()

        if not self.client:
            return EngineOutput(
                transcription="",
                confidence_score=0.0,
                processing_time_ms=0,
                model_version=self.version,
                error="blocked_pending_api_key: no LLM credential configured"
            )

        try:
            mime_type, base64_image = self._encode_image(image_path)

            # Use custom prompt if provided, otherwise default transcription prompt
            if custom_prompt:
                user_content = [
                    {"type": "text", "text": custom_prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{base64_image}"
                        }
                    }
                ]
                system_content = "You are an expert educator. Follow the user's instructions precisely."
            else:
                user_content = [
                    {"type": "text", "text": "Please transcribe all handwritten text visible in this answer sheet image:"},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{base64_image}"
                        }
                    }
                ]
                system_content = "You are an expert handwriting transcriber. Transcribe the handwritten text from the student answer sheet accurately, preserving line breaks and structure."

            def call(client):
                return client.chat.completions.create(
                    model=VISION_MODEL,
                    messages=[
                        {"role": "system", "content": system_content},
                        {"role": "user", "content": user_content}
                    ],
                    max_tokens=VISION_MAX_TOKENS,
                    temperature=VISION_TEMPERATURE
                )

            response, errors = self._try_all(call)
            processing_time_ms = int((time.time() - start_time) * 1000)

            if response is None:
                return EngineOutput(
                    transcription="",
                    confidence_score=0.0,
                    processing_time_ms=processing_time_ms,
                    model_version=self.version,
                    error="; ".join(errors) or "no credential succeeded",
                )

            transcription = response.choices[0].message.content or ""

            return EngineOutput(
                transcription=transcription.strip(),
                confidence_score=0.95,  # High confidence for LLM vision
                raw_output={"usage": response.usage.model_dump() if hasattr(response, 'usage') else {}},
                processing_time_ms=processing_time_ms,
                model_version=self.version
            )

        except Exception as e:
            processing_time_ms = int((time.time() - start_time) * 1000)
            return EngineOutput(
                transcription="",
                confidence_score=0.0,
                processing_time_ms=processing_time_ms,
                model_version=self.version,
                error=str(e)
            )

    def grade_image_directly(self, image_path: str, question: str, answer_key: str, max_marks: float, rubric: Optional[Any] = None) -> Dict[str, Any]:
        """Method D: Direct Image-Based Grading using Vision AI — Enhanced."""
        if not self.client:
            return {"marks": 0.0, "explanation": "blocked_pending_api_key", "error": "no LLM credential configured"}

        try:
            mime_type, base64_image = self._encode_image(image_path)

            # Build answer key summary for the prompt
            ak_summary = ", ".join([f"Q{k}={v['correct']}" for k, v in answer_key.items() if k.startswith('Q')])

            prompt = f"""You are an expert educator grading a handwritten student answer sheet from a Data Science examination.

EXAM STRUCTURE:
- Q1-Q20: Multiple Choice (1 mark each). Correct answers: {ak_summary}
- Q21-Q35: Short Answer (2 marks each). Topics: Supervised Learning, Regression, Outliers, Normalization, K-Means, Hyperparameters, Gradient Descent, SVM, RBF Kernel, etc.

STUDENT QUESTION: {question}
MAXIMUM MARKS: {max_marks}
RUBRIC: {rubric or 'Grade based on accuracy and completeness.'}

CRITICAL INSTRUCTIONS:
1. ONLY grade based on what is visible in the provided image. If the answer is not clearly readable, output "not_present" for that question.
2. For MCQ (Q1-Q20): Select the option that best matches the answer key. If the marking is ambiguous or unclear, output "not_present" rather than guessing.
3. For Short Answer (Q21-Q35): Grade only if the answer is clearly readable. If the handwriting is illegible or the question appears blank/unanswered, output "not_present".
4. Return EXACTLY in this JSON format - no surrounding text, no conversational prefixes:
{{
  "Q1": <float or "not_present">,
  "Q2": <float or "not_present">,
  ...
  "Q35": <float or "not_present">
}}

SCORING GUIDELINES:
- MCQ correct: 1.0, incorrect: 0.0, unclear: "not_present"
- SA correct and complete: 2.0, partial: 1.0, incomplete/illegible: "not_present"
- "not_present" counts as 0 marks but is explicitly noted

Be precise and fair. When in doubt, output "not_present" rather than inventing a score."""

            def call(client):
                return client.chat.completions.create(
                    model=VISION_MODEL,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a precise and fair teacher grading handwritten student responses."
                        },
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:{mime_type};base64,{base64_image}"
                                    }
                                }
                            ]
                        }
                    ],
                    response_format={"type": "json_object"},
                    max_tokens=VISION_MAX_TOKENS,
                    temperature=VISION_TEMPERATURE
                )

            response, errors = self._try_all(call)
            if response is None:
                return {
                    "marks": 0.0,
                    "explanation": "blocked_pending_api_key",
                    "error": "; ".join(errors) or "no credential succeeded",
                }

            import json
            result = json.loads(response.choices[0].message.content or "{}")
            return {
                "marks": float(result.get("marks", 0.0)),
                "explanation": result.get("explanation", ""),
                "raw_response": result
            }

        except Exception as e:
            return {"marks": 0.0, "explanation": f"Grading error: {str(e)}", "error": str(e)}

    def grade_all_pages_with_keywords(self, image_paths: list, answer_key: dict, max_marks_per_q: dict = None) -> Dict[str, Any]:
        """
        Enhanced Method D: Grade all 4 pages at once with keyword-based SA scoring.

        Args:
            image_paths: List of 4 image paths (page_0001.png through page_0004.png)
            answer_key: Full answer key dict with Q1-Q35 including short answer correct answers
            max_marks_per_q: Dict of max marks per question (default: MCQ=1, SA=2)

        Returns:
            Dict with per-question scores, confidence, processing_time
        """
        if not self.client:
            return {"scores": {}, "error": "no LLM credential configured", "confidence": 0.0, "processing_time_ms": 0}

        if max_marks_per_q is None:
            max_marks_per_q = {f"Q{i}": (1.0 if i <= 20 else 2.0) for i in range(1, 36)}

        try:
            start_time = time.time()

            # Encode all 4 images
            images_content = []
            for img_path in image_paths:
                mime_type, base64_image = self._encode_image(img_path)
                images_content.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:{mime_type};base64,{base64_image}"}
                })

            # Build MCQ answer summary
            mcq_answers = {k: v['correct'] for k, v in answer_key.items() if k.startswith('Q') and int(k[1:]) <= 20}
            mcq_summary = ", ".join([f"{k}={v}" for k, v in mcq_answers.items()])

            # Build SA answer key WITH KEYWORDS for keyword-based grading
            sa_answers = {k: v['correct'] for k, v in answer_key.items() if k.startswith('Q') and int(k[1:]) >= 21}
            sa_keyword_prompt = "\n".join([
                f"{k}: {v}" for k, v in sa_answers.items()
            ])

            prompt = f"""You are an expert educator grading a handwritten student answer sheet from a Data Science examination.
You are shown ALL 4 PAGES of the answer booklet. Page 1 contains MCQ answers (Q1-Q20). Pages 2-4 contain Short Answer responses (Q21-Q35).

====================================================================
EXAM STRUCTURE & ANSWER KEY (WITH KEYWORDS FOR SCORING):
====================================================================

MCQ (Q1-Q20, 1 mark each) - Correct Answers:
{mcq_summary}

SHORT ANSWER (Q21-Q35, 2 marks each) - Correct Answers with KEYWORDS:
{sa_keyword_prompt}

====================================================================
GRADING INSTRUCTIONS — KEYWORD-BASED FOR SHORT ANSWERS:
====================================================================

FOR MCQ (Q1-Q20):
- Compare the student's marked bubble/answer to the correct answer above
- Score: 1.0 if correct, 0.0 if incorrect, "not_present" if unclear/ambiguous
- Only grade what you can clearly see

FOR SHORT ANSWER (Q21-Q35) — KEYWORD-BASED SCORING:
- Read the student's handwritten answer on pages 2-4 for each question
- Compare to the CORRECT ANSWER KEYWORDS provided above
- Score 2.0 (FULL): Answer contains the KEY CONCEPTS/KEYWORDS and is substantially correct
- Score 1.0 (PARTIAL): Answer contains SOME relevant keywords but is incomplete or partially incorrect
- Score 0.0 (INCORRECT): Answer is clearly wrong or irrelevant
- Score "not_present": Answer is ILLEGIBLE, BLANK, or NOT VISIBLE on the page
- BE STRICT: Only award marks for keywords/concepts that are ACTUALLY WRITTEN and readable

CRITICAL RULES:
1. ONLY grade based on what is VISIBLE in the provided 4 pages
2. If a short answer is not on the pages (blank/illegible), output "not_present" — DO NOT GUESS
3. For SA: Match KEYWORDS from the answer key to student's writing. Semantic match = full credit.
4. Return EXACTLY this JSON format (no extra text, no markdown):
{{
  "Q1": 1.0, "Q2": 0.0, ..., "Q20": 1.0,
  "Q21": 2.0, "Q22": "not_present", "Q23": 1.0, ..., "Q35": 2.0
}}

Be precise. When in doubt, output "not_present" rather than inventing a score."""

            def call(client):
                return client.chat.completions.create(
                    model=VISION_MODEL,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a precise and fair teacher grading handwritten student responses. Use keyword-based matching for short answers."
                        },
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                *images_content
                            ]
                        }
                    ],
                    response_format={"type": "json_object"},
                    max_tokens=VISION_MAX_TOKENS,
                    temperature=VISION_TEMPERATURE
                )

            response, errors = self._try_all(call)
            processing_time_ms = int((time.time() - start_time) * 1000)

            if response is None:
                return {
                    "scores": {},
                    "error": "; ".join(errors) or "no credential succeeded",
                    "confidence": 0.0,
                    "processing_time_ms": processing_time_ms
                }

            import json
            result = json.loads(response.choices[0].message.content or "{}")

            # Validate and clean scores
            clean_scores = {}
            for k in [f"Q{i}" for i in range(1, 36)]:
                if k in result:
                    v = result[k]
                    if v == "not_present" or v == "not present":
                        clean_scores[k] = "not_present"
                    elif isinstance(v, (int, float)):
                        clean_scores[k] = float(v)
                    elif isinstance(v, str):
                        try:
                            clean_scores[k] = float(v.strip('"'))
                        except ValueError:
                            if v.lower().strip() in ("not_present", "not present"):
                                clean_scores[k] = "not_present"
                            else:
                                clean_scores[k] = "not_present"
                else:
                    clean_scores[k] = "not_present"

            return {
                "scores": clean_scores,
                "confidence": 0.95,
                "processing_time_ms": processing_time_ms,
                "raw_response": result
            }

        except Exception as e:
            processing_time_ms = int((time.time() - start_time) * 1000) if 'start_time' in locals() else 0
            return {"scores": {}, "error": f"Grading error: {str(e)}", "confidence": 0.0, "processing_time_ms": processing_time_ms}
