import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from src import app as app_module
from src.teacher_auth import hash_password


class TeacherAccessTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.teachers_file = Path(self.temp_dir.name) / "teachers.json"
        self.teachers_file.write_text(
            json.dumps(
                {
                    "teachers": {
                        "coach": hash_password("correct horse battery staple")
                    }
                }
            ),
            encoding="utf-8",
        )
        self.original_teachers_file = app_module.TEACHERS_FILE
        self.original_activities = app_module.activities.copy()
        app_module.TEACHERS_FILE = self.teachers_file
        app_module.teacher_sessions.clear()
        self.client = TestClient(app_module.app)

    def tearDown(self):
        self.client.close()
        app_module.TEACHERS_FILE = self.original_teachers_file
        app_module.activities.clear()
        app_module.activities.update(self.original_activities)
        app_module.teacher_sessions.clear()
        self.temp_dir.cleanup()

    def test_activity_roster_remains_public(self):
        response = self.client.get("/activities")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Chess Club", response.json())

    def test_enrollment_changes_require_teacher_session(self):
        signup_response = self.client.post(
            "/activities/Chess%20Club/signup",
            params={"email": "student@mergington.edu"},
        )
        unregister_response = self.client.delete(
            "/activities/Chess%20Club/unregister",
            params={"email": "michael@mergington.edu"},
        )

        self.assertEqual(signup_response.status_code, 401)
        self.assertEqual(unregister_response.status_code, 401)

    def test_teacher_can_register_and_unregister_students(self):
        login_response = self.client.post(
            "/auth/login",
            json={"username": "coach", "password": "correct horse battery staple"},
        )
        token = login_response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        signup_response = self.client.post(
            "/activities/Chess%20Club/signup",
            params={"email": "student@mergington.edu"},
            headers=headers,
        )
        unregister_response = self.client.delete(
            "/activities/Chess%20Club/unregister",
            params={"email": "student@mergington.edu"},
            headers=headers,
        )

        self.assertEqual(login_response.status_code, 200)
        self.assertEqual(signup_response.status_code, 200)
        self.assertEqual(unregister_response.status_code, 200)

    def test_invalid_teacher_password_is_rejected(self):
        response = self.client.post(
            "/auth/login",
            json={"username": "coach", "password": "incorrect password"},
        )

        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
