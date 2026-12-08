"""Unit tests for ExpenseFlow authentication and profile management."""

import unittest
from unittest.mock import MagicMock, patch

from auth.authentication import (
    validate_email,
    hash_password,
    verify_password,
    register_user,
    login_user,
    update_user_profile,
    change_user_password,
)


def _mock_db(fetchone_values=None, rowcount=1):
    conn = MagicMock()
    conn.is_connected.return_value = True
    cursor = MagicMock()
    cursor.rowcount = rowcount
    if fetchone_values is not None:
        cursor.fetchone.side_effect = list(fetchone_values)
    conn.cursor.return_value = cursor
    return conn, cursor


class TestAuthHelpers(unittest.TestCase):
    def test_validate_email(self):
        self.assertTrue(validate_email("alex@example.com"))
        self.assertTrue(validate_email("user.name+1@sub.domain.co"))
        self.assertFalse(validate_email("invalid-email"))
        self.assertFalse(validate_email("missing@domain"))
        self.assertFalse(validate_email("@example.com"))

    def test_hash_and_verify_password(self):
        hashed = hash_password("StrongPass@123")
        self.assertTrue(hashed.startswith("$2"))
        self.assertTrue(verify_password("StrongPass@123", hashed))
        self.assertFalse(verify_password("WrongPass@123", hashed))
        self.assertFalse(verify_password("", hashed))
        self.assertFalse(verify_password("StrongPass@123", "not-a-valid-hash"))


class TestAuthFlows(unittest.TestCase):
    def test_register_validation_failures(self):
        ok, msg = register_user("", "a@b.com", "Password123")
        self.assertFalse(ok)
        self.assertIn("required", msg.lower())

        ok, msg = register_user("Alex", "bad-email", "Password123")
        self.assertFalse(ok)
        self.assertIn("valid email", msg.lower())

        ok, msg = register_user("Alex", "alex@example.com", "short")
        self.assertFalse(ok)
        self.assertIn("8 characters", msg.lower())

        ok, msg = register_user("Alex", "alex@example.com", "a" * 73)
        self.assertFalse(ok)
        self.assertIn("too long", msg.lower())

    @patch("auth.authentication.get_connection", return_value=None)
    def test_register_db_unavailable(self, _mock_conn):
        ok, msg = register_user("Alex", "alex@example.com", "Password123")
        self.assertFalse(ok)
        self.assertIn("database connection failed", msg.lower())

    @patch("auth.authentication.close_connection")
    @patch("auth.authentication.get_connection")
    def test_register_duplicate_email(self, mock_get_conn, _mock_close):
        conn, _cursor = _mock_db(fetchone_values=[(42,)])
        mock_get_conn.return_value = conn

        ok, msg = register_user("Alex", "alex@example.com", "Password123")
        self.assertFalse(ok)
        self.assertIn("already registered", msg.lower())

    @patch("auth.authentication.close_connection")
    @patch("auth.authentication.get_connection")
    def test_register_success(self, mock_get_conn, _mock_close):
        conn, cursor = _mock_db(fetchone_values=[None])
        mock_get_conn.return_value = conn

        ok, msg = register_user("  Alex Doe ", "Alex@Example.com", "Password123")
        self.assertTrue(ok)
        self.assertIn("successful", msg.lower())
        conn.commit.assert_called_once()
        self.assertEqual(cursor.execute.call_count, 2)

    @patch("auth.authentication.close_connection")
    @patch("auth.authentication.get_connection")
    def test_login_success_strips_password_hash(self, mock_get_conn, _mock_close):
        pw_hash = hash_password("Secret@1234")
        user_row = {
            "id": 7,
            "full_name": "Alex Doe",
            "email": "alex@example.com",
            "password_hash": pw_hash,
        }
        conn, _cursor = _mock_db(fetchone_values=[user_row])
        mock_get_conn.return_value = conn

        ok, result = login_user("alex@example.com", "Secret@1234")
        self.assertTrue(ok)
        self.assertEqual(result["id"], 7)
        self.assertNotIn("password_hash", result)

    @patch("auth.authentication.close_connection")
    @patch("auth.authentication.get_connection")
    def test_login_wrong_password(self, mock_get_conn, _mock_close):
        user_row = {
            "id": 7,
            "full_name": "Alex Doe",
            "email": "alex@example.com",
            "password_hash": hash_password("Secret@1234"),
        }
        conn, _cursor = _mock_db(fetchone_values=[user_row])
        mock_get_conn.return_value = conn

        ok, msg = login_user("alex@example.com", "WrongPass")
        self.assertFalse(ok)
        self.assertIn("invalid", msg.lower())

    @patch("auth.authentication.close_connection")
    @patch("auth.authentication.get_connection")
    def test_update_user_profile_normalizes_whitespace(self, mock_get_conn, _mock_close):
        conn, _cursor = _mock_db(rowcount=1)
        mock_get_conn.return_value = conn

        ok, result = update_user_profile(7, "  Alex   Kumar  ")
        self.assertTrue(ok)
        self.assertEqual(result, "Alex Kumar")
        conn.commit.assert_called_once()

    @patch("auth.authentication.close_connection")
    @patch("auth.authentication.get_connection")
    def test_change_password_rejects_wrong_current(self, mock_get_conn, _mock_close):
        conn, _cursor = _mock_db(fetchone_values=[{"password_hash": hash_password("OldPass@123")}])
        mock_get_conn.return_value = conn

        ok, msg = change_user_password(7, "WrongOld@123", "NewPass@123")
        self.assertFalse(ok)
        self.assertIn("incorrect", msg.lower())

    @patch("auth.authentication.close_connection")
    @patch("auth.authentication.get_connection")
    def test_change_password_success(self, mock_get_conn, _mock_close):
        conn, cursor = _mock_db(fetchone_values=[{"password_hash": hash_password("OldPass@123")}])
        mock_get_conn.return_value = conn

        ok, msg = change_user_password(7, "OldPass@123", "NewPass@456")
        self.assertTrue(ok)
        self.assertIn("updated", msg.lower())
        self.assertEqual(cursor.execute.call_count, 2)
        conn.commit.assert_called_once()


if __name__ == "__main__":
    unittest.main()
