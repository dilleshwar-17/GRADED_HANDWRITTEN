"""API integration tests using FastAPI TestClient."""

import io

import pytest
from PIL import Image


def _png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (200, 300), color="white").save(buf, format="PNG")
    return buf.getvalue()


class TestHealthAndRoot:
    def test_root(self, api_client):
        resp = api_client.get("/")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "online"

    def test_health(self, api_client):
        resp = api_client.get("/api/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "healthy"
        # poppler must be honestly reported as unavailable unless installed
        assert "poppler_available" in body


class TestExaminationAPI:
    @pytest.fixture()
    def exam_payload(self):
        return {
            "title": "API Test Examination",
            "description": "Created by pytest",
            "languages": ["eng"],
            "max_marks": 10,
            "questions": [
                {
                    "question_number": 1,
                    "text": "Which of the following is an assumption of Linear Regression?",
                    "answer_key": "B",
                    "max_marks": 1,
                    "rubric": "1 mark for the correct option",
                }
            ],
        }

    def test_create_and_fetch_examination(self, api_client, exam_payload):
        resp = api_client.post("/api/examinations", json=exam_payload)
        assert resp.status_code == 200
        created = resp.json()
        assert created["title"] == exam_payload["title"]
        assert len(created["questions"]) == 1

        fetched = api_client.get(f"/api/examinations/{created['id']}")
        assert fetched.status_code == 200
        assert fetched.json()["id"] == created["id"]

    def test_get_missing_examination_returns_404(self, api_client):
        resp = api_client.get("/api/examinations/999999")
        assert resp.status_code == 404

    def test_list_examinations(self, api_client):
        resp = api_client.get("/api/examinations")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)


class TestSubmissionAPI:
    def test_upload_submission(self, api_client):
        # Create an examination first
        exam = api_client.post("/api/examinations", json={
            "title": "Submission Target",
            "languages": ["eng"],
            "max_marks": 5,
            "questions": [{
                "question_number": 1,
                "text": "Sample question?",
                "answer_key": "A",
                "max_marks": 1,
                "rubric": None,
            }],
        }).json()

        resp = api_client.post(
            "/api/submissions",
            data={"examination_id": exam["id"], "student_id": "anon_student"},
            files={"file": ("sheet.png", io.BytesIO(_png_bytes()), "image/png")},
        )
        assert resp.status_code == 200
        sub = resp.json()
        assert sub["student_id"] == "anon_student"
        # Must not be published automatically
        assert sub["is_published"] == 0

        # Submission is retrievable
        fetched = api_client.get(f"/api/submissions/{sub['id']}")
        assert fetched.status_code == 200

    def test_upload_to_missing_examination_returns_404(self, api_client):
        resp = api_client.post(
            "/api/submissions",
            data={"examination_id": 999999, "student_id": "x"},
            files={"file": ("sheet.png", io.BytesIO(_png_bytes()), "image/png")},
        )
        assert resp.status_code == 404

    def test_invalid_file_type_rejected(self, api_client):
        exam = api_client.post("/api/examinations", json={
            "title": "Invalid file target",
            "languages": ["eng"],
            "max_marks": 1,
            "questions": [],
        }).json()

        resp = api_client.post(
            "/api/submissions",
            data={"examination_id": exam["id"], "student_id": "anon"},
            files={"file": ("malware.exe", io.BytesIO(b"MZ..."), "application/octet-stream")},
        )
        assert resp.status_code in (400, 415, 422)


class TestPublishingAPI:
    def test_approve_then_publish(self, api_client):
        exam = api_client.post("/api/examinations", json={
            "title": "Publish Target",
            "languages": ["eng"],
            "max_marks": 1,
            "questions": [],
        }).json()

        sub = api_client.post(
            "/api/submissions",
            data={"examination_id": exam["id"], "student_id": "publish_student"},
            files={"file": ("sheet.png", io.BytesIO(_png_bytes()), "image/png")},
        ).json()

        # Not published before explicit action
        before = api_client.get(f"/api/submissions/{sub['id']}").json()
        assert before["is_published"] == 0

        assert api_client.post(f"/api/submissions/{sub['id']}/approve").status_code == 200
        assert api_client.post(f"/api/submissions/{sub['id']}/publish").status_code == 200

        after = api_client.get(f"/api/submissions/{sub['id']}").json()
        assert after["is_published"] == 1
