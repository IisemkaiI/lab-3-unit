"""Authentication service used for unit testing practice."""

from __future__ import annotations

import hashlib
from typing import Any, Optional


class UserRepository:
    """Repository interface for user lookup."""

    def get_user(self, username: str) -> Optional[Any]:
        """Return a user object/dict by username or None if it does not exist."""
        raise NotImplementedError


def hash_password(password: str) -> str:
    """Return a SHA-256 hash for the given password."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


class AuthService:
    """Service responsible for user authentication."""

    def __init__(self, repo: UserRepository) -> None:
        self.repo = repo
        self.last_authenticated_user: Optional[str] = None
        self.failed_attempts: dict[str, int] = {}

    def login(self, username: str, password: str) -> bool:
        """Authenticate user by username and plain text password.

        Raises:
            ValueError: if user is not found or password is invalid.
        """
        user = self.repo.get_user(username)
        if user is None:
            self._register_failed_attempt(username)
            raise ValueError(f"User '{username}' not found")

        expected_password_hash = self._extract_password_hash(user)
        actual_password_hash = hash_password(password)

        if actual_password_hash != expected_password_hash:
            self._register_failed_attempt(username)
            raise ValueError("Invalid password")

        self.last_authenticated_user = username
        self.failed_attempts[username] = 0
        return True

    @staticmethod
    def _extract_password_hash(user: Any) -> str:
        if isinstance(user, dict):
            return user["password_hash"]
        return user.password_hash

    def _register_failed_attempt(self, username: str) -> None:
        self.failed_attempts[username] = self.failed_attempts.get(username, 0) + 1
