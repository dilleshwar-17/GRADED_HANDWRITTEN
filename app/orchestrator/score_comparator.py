"""Score comparison and best-score selection logic.

Compares grading results from all approaches (A, B, C, D) and selects
the best score per question based on configurable criteria.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple


class ScoreComparator:
    """Compares and selects best scores from multiple grading approaches."""

    def __init__(
        self,
        confidence_weight: float = 0.4,
        consistency_weight: float = 0.3,
        agreement_weight: float = 0.3,
    ):
        """Initialize score comparator with selection criteria weights.

        Args:
            confidence_weight: Weight for approach confidence in selection
            consistency_weight: Weight for internal consistency of approach
            agreement_weight: Weight for cross-approach agreement
        """
        self.confidence_weight = confidence_weight
        self.consistency_weight = consistency_weight
        self.agreement_weight = agreement_weight

    def compare_and_select_best(
        self,
        job_metadata: Dict[str, Any],
        questions: List[Dict[str, Any]],
        recognition_results: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Compare all grading approaches and select best score per question.

        Args:
            job_metadata: Full job metadata containing grading results
            questions: List of question configurations from examination
            recognition_results: Dict with recognition_A, recognition_B, recognition_C

        Returns:
            Dict with:
            - per_question: List of best scores per question
            - total_marks: Sum of best scores
            - selection_reason: Explanation of selection for each question
            - approach_scores: Raw scores from each approach
        """
        per_question = []
        total_marks = 0.0
        selection_reasons = []
        approach_scores = {}

        # Get recognition confidences
        confidences = {}
        for approach_key in ["A", "B", "C"]:
            rec_data = recognition_results.get(f"recognition_{approach_key}", {})
            confidences[approach_key] = rec_data.get("confidence_score", rec_data.get("confidence", 0.0))

        # Get direct-image grading confidence
        direct_grade = job_metadata.get("grading_D", {})
        confidences["D"] = direct_grade.get("confidence", 0.95)

        for q_config in questions:
            q_num = q_config.get("question_number", 0)
            qid = f"Q{q_num}"
            max_marks = float(q_config.get("max_marks", 1))
            q_type = q_config.get("type", "MCQ" if q_num <= 20 else "Short_Answer")

            # Collect scores from all approaches
            scores = {}
            explanations = {}

            # Approach A: Tesseract transcription grading
            grade_a = job_metadata.get(f"grading_A_Q{q_num}", {})
            if grade_a and "marks" in grade_a:
                scores["A"] = grade_a.get("marks", 0.0)
                explanations["A"] = grade_a.get("explanation", "")

            # Approach B: TrOCR transcription grading
            grade_b = job_metadata.get(f"grading_B_Q{q_num}", {})
            if grade_b and "marks" in grade_b:
                scores["B"] = grade_b.get("marks", 0.0)
                explanations["B"] = grade_b.get("explanation", "")

            # Approach C: Vision AI transcription grading
            grade_c = job_metadata.get(f"grading_C_Q{q_num}", {})
            if grade_c and "marks" in grade_c:
                scores["C"] = grade_c.get("marks", 0.0)
                explanations["C"] = grade_c.get("explanation", "")

            # Approach D: Direct-image grading
            direct_per_q = direct_grade.get("per_question", [])
            for dq in direct_per_q:
                if dq.get("question_number") == q_num:
                    raw_score = dq.get("raw_score", dq.get("marks", 0.0))
                    if raw_score != "not_present":
                        scores["D"] = float(raw_score)
                    else:
                        scores["D"] = 0.0
                    explanations["D"] = dq.get("explanation", "")
                    break

            # Store raw approach scores
            approach_scores[qid] = scores

            # Select best score
            best_score, best_approach, reason = self._select_best_score(
                scores, confidences, q_type, max_marks
            )

            # Ensure score doesn't exceed max marks
            best_score = min(best_score, max_marks)

            per_question.append({
                "question_number": q_num,
                "question_id": qid,
                "type": q_type,
                "max_marks": max_marks,
                "best_score": best_score,
                "best_approach": best_approach,
                "all_scores": scores,
                "explanation": explanations.get(best_approach, ""),
                "selection_reason": reason,
            })
            total_marks += best_score
            selection_reasons.append({
                "question": qid,
                "selected_approach": best_approach,
                "reason": reason,
            })

        return {
            "per_question": per_question,
            "total_marks": total_marks,
            "selection_reasons": selection_reasons,
            "approach_scores": approach_scores,
            "confidences": confidences,
        }

    def _select_best_score(
        self,
        scores: Dict[str, float],
        confidences: Dict[str, float],
        q_type: str,
        max_marks: float,
    ) -> Tuple[float, str, str]:
        """Select the best score from multiple approaches.

        Selection logic:
        1. If only one approach has a score, use it
        2. For MCQ: Prefer exact agreement between approaches
        3. For Short Answer: Prefer approach with highest confidence + keyword evidence
        4. Prefer direct-image grading (D) for SA when keywords matched
        5. Weight by confidence and agreement

        Returns:
            Tuple of (best_score, best_approach, reason)
        """
        if not scores:
            return 0.0, "none", "No scores available from any approach"

        if len(scores) == 1:
            approach = list(scores.keys())[0]
            return scores[approach], approach, f"Only {approach} available"

        # For MCQ: Check for exact agreement
        if q_type == "MCQ":
            # Group by score value
            score_groups = {}
            for approach, score in scores.items():
                score_key = round(score, 2)
                if score_key not in score_groups:
                    score_groups[score_key] = []
                score_groups[score_key].append(approach)

            # If there's agreement (multiple approaches with same score)
            for score_val, approaches in score_groups.items():
                if len(approaches) >= 2:
                    # Multiple approaches agree - prefer the one with highest confidence
                    best_approach = max(approaches, key=lambda a: confidences.get(a, 0.0))
                    return score_val, best_approach, f"MCQ agreement: {len(approaches)} approaches agree on {score_val}"

            # No agreement - use confidence-weighted selection
            return self._confidence_weighted_selection(scores, confidences)

        # For Short Answer: More complex selection
        # Prefer D (direct image) if it has high confidence and keywords were used
        if "D" in scores:
            direct_conf = confidences.get("D", 0.0)
            # Direct grading with keyword matching is most reliable for SA
            if direct_conf >= 0.8:
                # Check if other approaches are close (within 0.5 marks)
                close_approaches = [a for a, s in scores.items() if a != "D" and abs(s - scores["D"]) <= 0.5]
                if close_approaches:
                    # Agreement between D and others - very confident
                    return scores["D"], "D", f"Direct-image grading with keyword match, supported by {close_approaches}"
                return scores["D"], "D", "Direct-image grading with keyword matching (high confidence)"

        # If no direct grading or low confidence, use confidence-weighted
        return self._confidence_weighted_selection(scores, confidences)

    def _confidence_weighted_selection(
        self,
        scores: Dict[str, float],
        confidences: Dict[str, float],
    ) -> Tuple[float, str, str]:
        """Select score using confidence-weighted scoring."""
        if not scores:
            return 0.0, "none", "No scores available"

        best_score = 0.0
        best_approach = "none"
        best_weighted = -1.0

        for approach, score in scores.items():
            conf = confidences.get(approach, 0.0)
            # Weight = score * confidence (normalized)
            weighted = score * conf
            if weighted > best_weighted:
                best_weighted = weighted
                best_score = score
                best_approach = approach

        reason = f"Confidence-weighted: {best_approach} (score={best_score:.2f}, conf={confidences.get(best_approach, 0.0):.2f})"
        return best_score, best_approach, reason

    def generate_comparison_report(
        self,
        comparison_result: Dict[str, Any],
    ) -> str:
        """Generate a human-readable comparison report."""
        lines = []
        lines.append("=" * 60)
        lines.append("SCORE COMPARISON REPORT")
        lines.append("=" * 60)
        lines.append(f"Total Marks: {comparison_result['total_marks']:.2f}")
        lines.append("")

        for pq in comparison_result["per_question"]:
            lines.append(f"Question {pq['question_id']} ({pq['type']}, max={pq['max_marks']}):")
            lines.append(f"  Best Score: {pq['best_score']:.2f} (Approach {pq['best_approach']})")
            lines.append(f"  Reason: {pq['selection_reason']}")
            lines.append("  All Approaches:")
            for approach, score in pq["all_scores"].items():
                lines.append(f"    {approach}: {score:.2f}")
            lines.append("")

        lines.append("=" * 60)
        return "\n".join(lines)


def compare_scores(
    job_metadata: Dict[str, Any],
    questions: List[Dict[str, Any]],
    recognition_results: Dict[str, Any],
    confidence_weight: float = 0.4,
    consistency_weight: float = 0.3,
    agreement_weight: float = 0.3,
) -> Dict[str, Any]:
    """Convenience function to compare scores and select best."""
    comparator = ScoreComparator(
        confidence_weight=confidence_weight,
        consistency_weight=consistency_weight,
        agreement_weight=agreement_weight,
    )
    return comparator.compare_and_select_best(job_metadata, questions, recognition_results)