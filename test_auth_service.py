import hashlib
import unittest
from unittest.mock import MagicMock, patch

from auth_service import AuthService, UserRepository, hash_password


class TestAuthService(unittest.TestCase):
    def setUp(self):
        self.repo = MagicMock(spec=UserRepository)
        self.service = AuthService(self.repo)
        self.username = "alice"
        self.password = "secret"
        self.password_hash = "hashed-secret"

    def tearDown(self):
        self.repo.reset_mock()
        self.service.failed_attempts.clear()
        self.service.last_authenticated_user = None

    @patch("auth_service.hash_password", return_value="hashed-secret")
    def test_login_success_returns_true_and_updates_state(self, hash_password_mock):
        self.repo.get_user.return_value = {"username": self.username, "password_hash": self.password_hash}

        result = self.service.login(self.username, self.password)

        self.assertTrue(result)
        self.repo.get_user.assert_called_once_with(self.username)
        hash_password_mock.assert_called_once_with(self.password)
        self.assertEqual(hash_password_mock.call_count, 1)
        self.assertEqual(self.service.last_authenticated_user, self.username)
        self.assertEqual(self.service.failed_attempts[self.username], 0)

    @patch("auth_service.hash_password")
    def test_login_user_not_found_raises_and_does_not_hash_password(self, hash_password_mock):
        self.repo.get_user.return_value = None

        with self.assertRaisesRegex(ValueError, "User 'missing' not found"):
            self.service.login("missing", self.password)

        self.repo.get_user.assert_called_once_with("missing")
        hash_password_mock.assert_not_called()
        self.assertIsNone(self.service.last_authenticated_user)
        self.assertEqual(self.service.failed_attempts["missing"], 1)

    @patch("auth_service.hash_password")
    def test_login_invalid_password_raises_with_subtests_and_single_hash_call(self, hash_password_mock):
        cases = [
            ("wrong-password", "wrong-hash"),
            ("another-wrong-password", "another-wrong-hash"),
        ]

        for password, calculated_hash in cases:
            with self.subTest(password=password):
                self.repo.reset_mock()
                hash_password_mock.reset_mock()
                self.service.failed_attempts.clear()
                self.repo.get_user.return_value = {"username": self.username, "password_hash": self.password_hash}
                hash_password_mock.return_value = calculated_hash

                with self.assertRaisesRegex(ValueError, "Invalid password"):
                    self.service.login(self.username, password)

                self.repo.get_user.assert_called_once_with(self.username)
                hash_password_mock.assert_called_once_with(password)
                self.assertEqual(hash_password_mock.call_count, 1)
                self.assertIsNone(self.service.last_authenticated_user)
                self.assertEqual(self.service.failed_attempts[self.username], 1)

    def test_hash_password_returns_sha256_hex_digest(self):
        expected_hash = hashlib.sha256(self.password.encode("utf-8")).hexdigest()

        result = hash_password(self.password)

        self.assertEqual(result, expected_hash)
        self.assertEqual(len(result), 64)

    @patch("auth_service.hashlib.sha256")
    def test_hash_password_calls_hashlib_sha256_with_encoded_password(self, sha256_mock):
        digest_mock = MagicMock()
        digest_mock.hexdigest.return_value = "digest"
        sha256_mock.return_value = digest_mock

        result = hash_password(self.password)

        self.assertEqual(result, "digest")
        sha256_mock.assert_called_once_with(self.password.encode("utf-8"))
        digest_mock.hexdigest.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
