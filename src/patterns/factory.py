"""Factory Method pattern for creating domain User role objects."""
from typing import Dict, Optional, Type

from src.domain.entities import (
    Admin,
    Guest,
    RegisteredUser,
    User,
    UserRecord,
)


class UserFactory:
    """Creates appropriate User subclass instances using a role registry."""

    _ROLE_REGISTRY: Dict[str, Type[User]] = {
        "guest": Guest,
        "user": RegisteredUser,
        "admin": Admin,
    }

    @classmethod
    def create_guest(cls) -> Guest:
        """Return a default Guest user instance."""
        return Guest(user_id=None, username="guest", display_name="Гость")

    @classmethod
    def create_user(
        cls,
        role: str,
        user_id: Optional[int],
        username: str,
        display_name: str,
        is_blocked: bool = False,
    ) -> User:
        """Instantiate a User subclass corresponding to the role key."""
        normalized_role = role.strip().lower()
        user_cls = cls._ROLE_REGISTRY.get(normalized_role)
        if user_cls is None:
            raise ValueError(f"Неизвестная роль пользователя: {role}")
        return user_cls(
            user_id=user_id,
            username=username,
            display_name=display_name,
            is_blocked=is_blocked,
        )

    @classmethod
    def from_record(cls, record: UserRecord) -> User:
        """Create a domain User instance from a repository UserRecord."""
        return cls.create_user(
            role=record.role,
            user_id=record.id,
            username=record.username,
            display_name=record.display_name,
            is_blocked=record.is_blocked,
        )
