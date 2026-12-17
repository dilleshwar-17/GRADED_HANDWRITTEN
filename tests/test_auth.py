"""Authentication and student-isolation tests."""

import io
import secrets

import pytest
from PIL import Image


def _png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (100, 150), color="white").save(buf, format="PNG")
    return buf.getvalue()


def _unique(prefix: str) -> str:
    return f"{prefix}_{secrets.token_hex(4)}"


class TestPasswordHashing:
    def test_hash_is_not_plaintext(self):
        from app.auth import hash_password
        h, salt = hash_password("secret-password")
        assert h != "secret-password"
        assert len(salt) == 32

    def test_verify_roundtrip(self):
        from app.auth import hash_password, verify_password
        h, salt = hash_password("correct horse")
        assert verify_password("correct horse", h, salt)
        assert not verify_password("wrong horse", h, salt)

    def test_same_password_different_salt_different_hash(self):
        from app.auth import hash_password
        h1, _ = hash_password("same")
        h2, _ = hash_password("same")
        assert h1 != h2


class TestAuthAPI:
    def test_register_and_login(self, api_client):
        username = _unique("teacher")
        resp = api_client.post("/api/auth/register", data={
            "username": username, "password": "password123", "role": "teacher",
        })
        assert resp.status_code == 200
        assert resp.json()["role"] == "teacher"
        assert "password" not in resp.text.lower() or "password_hash" not in resp.text

        login = api_client.post("/api/auth/login", data={
            "username": username, "password": "password123",
        })
        assert login.status_code == 200
        body = login.json()
        assert body["token_type"] == "bearer"
        assert body["access_token"]

    def test_wrong_password_rejected(self, api_client):
        username = _unique("user")
        api_client.post("/api/auth/register", data={
            "username": username, "password": "password123", "role": "teacher",
        })
        resp = api_client.post("/api/auth/login", data={
            "username": username, "password": "wrong-password",
        })
        assert resp.status_code == 401

    def test_duplicate_username_rejected(self, api_client):
        username = _unique("dup")
        api_client.post("/api/auth/register", data={
            "username": username, "password": "password123", "role": "teacher",
        })
        resp = api_client.post("/api/auth/register", data={
            "username": username, "password": "password123", "role": "teacher",
        })
        assert resp.status_code == 409

    def test_weak_password_rejected(self, api_client):
        resp = api_client.post("/api/auth/register", data={
            "username": _unique("weak"), "password": "123", "role": "teacher",
        })
        assert resp.status_code == 422

    def test_me_requires_token(self, api_client):
        assert api_client.get("/api/auth/me").status_code == 401

    def test_me_with_token(self, api_client):
        username = _unique("me")
        api_client.post("/api/auth/register", data={
            "username": username, "password": "password123", "role": "teacher",
        })
        token = api_client.post("/api/auth/login", data={
            "username": username, "password": "password123",
        }).json()["access_token"]

        resp = api_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
        assert resp.json()["username"] == username

    def test_logout_revokes_token(self, api_client):
        username = _unique("logout")
        api_client.post("/api/auth/register", data={
            "username": username, "password": "password123", "role": "teacher",
        })
        token = api_client.post("/api/auth/login", data={
            "username": username, "password": "password123",
        }).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        assert api_client.get("/api/auth/me", headers=headers).status_code == 200
        assert api_client.post("/api/auth/logout", headers=headers).status_code == 200
        assert api_client.get("/api/auth/me", headers=headers).status_code == 401


class TestStudentIsolation:
    def _create_student(self, api_client, student_id: str):
        username = _unique("student")
        api_client.post("/api/auth/register", data={
            "username": username, "password": "password123",
            "role": "student", "student_id": student_id,
        })
        token = api_client.post("/api/auth/login", data={
            "username": username, "password": "password123",
        }).json()["access_token"]
        return token

    def test_student_sees_only_own_published_results(self, api_client):
        student_a, student_b = _unique("SA"), _unique("SB")
        token_a = self._create_student(api_client, student_a)
        self._create_student(api_client, student_b)

        exam = api_client.post("/api/examinations", json={
            "title": "Isolation Exam", "languages": ["eng"],
            "max_marks": 5, "questions": [],
        }).json()

        # Create submissions for both students, publish only A's
        sub_a = api_client.post(
            "/api/submissions",
            data={"examination_id": exam["id"], "student_id": student_a},
            files={"file": ("a.png", io.BytesIO(_png_bytes()), "image/png")},
        ).json()
        api_client.post(f"/api/submissions/{sub_a['id']}/publish")

        sub_b = api_client.post(
            "/api/submissions",
            data={"examination_id": exam["id"], "student_id": student_b},
            files={"file": ("b.png", io.BytesIO(_png_bytes()), "image/png")},
        ).json()
        # B is NOT published

        resp = api_client.get(
            "/api/students/me/results",
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["student_id"] == student_a
        returned_ids = [r["submission_id"] for r in body["results"]]
        assert sub_a["id"] in returned_ids
        assert sub_b["id"] not in returned_ids, "must not leak other student's results"

    def test_unpublished_results_hidden(self, api_client):
        student = _unique("S")
        token = self._create_student(api_client, student)
        exam = api_client.post("/api/examinations", json={
            "title": "Hidden Exam", "languages": ["eng"],
            "max_marks": 5, "questions": [],
        }).json()
        sub = api_client.post(
            "/api/submissions",
            data={"examination_id": exam["id"], "student_id": student},
            files={"file": ("x.png", io.BytesIO(_png_bytes()), "image/png")},
        ).json()

        resp = api_client.get(
            "/api/students/me/results",
            headers={"Authorization": f"Bearer {token}"},
        )
        ids = [r["submission_id"] for r in resp.json()["results"]]
        assert sub["id"] not in ids

    def test_results_require_auth(self, api_client):
        assert api_client.get("/api/students/me/results").status_code == 401
