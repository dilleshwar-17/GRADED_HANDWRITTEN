"""Dataset mapping tests - verifies ground-truth adapters without leaking marks."""

import csv
import os

import pytest


@pytest.fixture(scope="module")
def answer_key(dataset_dir):
    """Parse answerkey.txt into {question_number: (type, answer)}."""
    path = os.path.join(dataset_dir, "answerkey.txt")
    key = {}
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader)  # header
        for row in reader:
            if len(row) >= 3:
                key[int(row[0])] = (row[1], row[2])
    return key


@pytest.fixture(scope="module")
def teacher_marks(dataset_dir):
    path = os.path.join(dataset_dir, "Teacher_manual_marks_Anonymized.csv")
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        for row in reader:
            if row and not row[0].startswith("Unnamed"):
                rows.append(dict(zip(header, row)))
    return rows


class TestAnswerKey:
    def test_35_questions(self, answer_key):
        assert len(answer_key) == 35

    def test_20_mcq_and_15_short(self, answer_key):
        mcq = [q for q, (t, _) in answer_key.items() if t == "MCQ"]
        short = [q for q, (t, _) in answer_key.items() if t == "Short_Answer"]
        assert len(mcq) == 20
        assert len(short) == 15

    def test_mcq_options_valid(self, answer_key):
        mcq = {q: a for q, (t, a) in answer_key.items() if t == "MCQ"}
        assert all(a.strip() in {"A", "B", "C", "D"} for a in mcq.values())


class TestTeacherMarks:
    def test_50_students(self, teacher_marks):
        assert len(teacher_marks) == 50

    def test_total_within_max(self, teacher_marks):
        for row in teacher_marks:
            total = row.get("total", "")
            if total:
                assert float(total) <= 50.0

    def test_special_values_are_kept_not_silently_dropped(self, teacher_marks):
        """NC, '-', TRUE and empty cells must be preserved for explicit handling."""
        special_count = 0
        for row in teacher_marks:
            for value in row.values():
                if value in ("NC", "-", "TRUE"):
                    special_count += 1
        # The dataset is known to contain special values; if this is zero the
        # parsing is silently dropping them.
        assert special_count > 0

    def test_anonymous_ids_only(self, teacher_marks):
        for row in teacher_marks:
            assert row["Student_ID"].startswith("Student_")
            assert row["Student_Name"].startswith("Anonymous_")


class TestGroundTruthIsolation:
    def test_teacher_csv_not_used_as_model_input(self, project_root):
        """Static check: engines must not import the teacher CSV."""
        engines_dir = os.path.join(project_root, "engines")
        for fname in os.listdir(engines_dir):
            if not fname.endswith(".py"):
                continue
            with open(os.path.join(engines_dir, fname), encoding="utf-8") as f:
                content = f.read()
            assert "Teacher_manual_marks" not in content, (
                f"{fname} references teacher ground truth - leakage risk"
            )
            assert "Corrected_Pdf" not in content, (
                f"{fname} references corrected PDFs - leakage risk"
            )
