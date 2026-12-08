import asyncio
import base64
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlencode

from src import app as app_module


class AdminAuthenticationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config_directory = tempfile.TemporaryDirectory()
        cls.original_config_path = app_module.ADMIN_USERS_FILE
        app_module.ADMIN_USERS_FILE = Path(cls.config_directory.name) / "admin_users.json"
        salt = b"test-admin-salt"
        password_hash = hashlib.pbkdf2_hmac(
            "sha256", b"correct horse battery staple", salt,
            app_module.ADMIN_PASSWORD_ITERATIONS,
        )
        app_module.ADMIN_USERS_FILE.write_text(
            json.dumps({
                "users": [{
                    "username": "teacher",
                    "salt": salt.hex(),
                    "password_hash": password_hash.hex(),
                }]
            }),
            encoding="utf-8",
        )

    @classmethod
    def tearDownClass(cls):
        app_module.ADMIN_USERS_FILE = cls.original_config_path
        cls.config_directory.cleanup()

    def setUp(self):
        self.original_activities = {
            name: dict(activity, participants=list(activity["participants"]))
            for name, activity in app_module.activities.items()
        }

    def tearDown(self):
        app_module.activities.clear()
        app_module.activities.update(self.original_activities)

    @staticmethod
    def authorization(username="teacher", password="correct horse battery staple"):
        token = base64.b64encode(f"{username}:{password}".encode()).decode()
        return {"Authorization": f"Basic {token}"}

    @staticmethod
    def request(method, path, query=None, headers=None):
        response_messages = []
        request_messages = [{
            "type": "http.request",
            "body": b"",
            "more_body": False,
        }]

        async def receive():
            if request_messages:
                return request_messages.pop()
            return {"type": "http.disconnect"}

        async def send(message):
            response_messages.append(message)

        raw_path = path.encode()
        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": method,
            "scheme": "http",
            "path": path,
            "raw_path": raw_path,
            "query_string": urlencode(query or {}).encode(),
            "headers": [
                (name.lower().encode(), value.encode())
                for name, value in (headers or {}).items()
            ],
            "client": ("testclient", 12345),
            "server": ("testserver", 80),
        }
        asyncio.run(app_module.app(scope, receive, send))
        status = next(
            message["status"]
            for message in response_messages
            if message["type"] == "http.response.start"
        )
        body = b"".join(
            message.get("body", b"")
            for message in response_messages
            if message["type"] == "http.response.body"
        )
        return status, json.loads(body)

    def test_activity_browsing_is_public_but_registration_changes_are_not(self):
        status, _ = self.request("GET", "/activities")
        self.assertEqual(status, 200)

        status, body = self.request(
            "POST",
            "/activities/Chess Club/signup",
            query={"email": "new-student@mergington.edu"},
        )
        self.assertEqual(status, 401)
        self.assertEqual(body["detail"], "Invalid username or password")

        status, _ = self.request(
            "DELETE",
            "/activities/Chess Club/unregister",
            query={"email": "michael@mergington.edu"},
        )
        self.assertEqual(status, 401)

    def test_valid_teacher_can_register_and_unregister_students(self):
        headers = self.authorization()
        status, _ = self.request(
            "POST",
            "/activities/Chess Club/signup",
            query={"email": "new-student@mergington.edu"},
            headers=headers,
        )
        self.assertEqual(status, 200)

        status, _ = self.request(
            "DELETE",
            "/activities/Chess Club/unregister",
            query={"email": "new-student@mergington.edu"},
            headers=headers,
        )
        self.assertEqual(status, 200)

    def test_invalid_teacher_credentials_are_rejected(self):
        status, body = self.request(
            "POST",
            "/auth/login",
            headers=self.authorization(password="wrong password"),
        )
        self.assertEqual(status, 401)
        self.assertEqual(body["detail"], "Invalid username or password")


if __name__ == "__main__":
    unittest.main()
