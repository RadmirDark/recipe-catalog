"""Domain entities and role hierarchy for the Recipe Catalog application.

Follows KISS (dataclasses for pure data structures) and LSP (substitutable
User role hierarchy without unexpected exceptions).
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Recipe:
    """Domain entity representing a culinary recipe."""

    id: int
    title: str
    category: str
    description: str
    ingredients: List[str] = field(default_factory=list)
    steps: List[str] = field(default_factory=list)
    cook_time_minutes: int = 30
    difficulty: str = "Средняя"
    servings: int = 2
    image_path: str = ""
    rating: float = 0.0
    ratings_count: int = 0
    author_id: Optional[int] = None
    created_at: str = ""


@dataclass
class Comment:
    """Domain entity representing a user review and rating for a recipe."""

    id: int
    recipe_id: int
    user_id: int
    author_name: str
    text: str
    rating: int = 5
    created_at: str = ""


@dataclass
class UserRecord:
    """Persistent user account record stored in the repository."""

    id: int
    username: str
    display_name: str
    email: str
    password_hash: str
    salt: str
    role: str = "user"
    security_question: str = ""
    security_answer_hash: str = ""
    bio: str = ""
    is_blocked: bool = False
    created_at: str = ""


class User(ABC):
    """Abstract base role defining permissions in the system (LSP)."""

    def __init__(
        self,
        user_id: Optional[int],
        username: str,
        display_name: str,
        is_blocked: bool = False,
    ) -> None:
        self.id = user_id
        self.username = username
        self.display_name = display_name
        self.is_blocked = is_blocked

    @abstractmethod
    def get_role_name(self) -> str:
        """Return localized human-readable role title."""

    @abstractmethod
    def get_role_code(self) -> str:
        """Return internal role identifier."""

    def can_comment(self) -> bool:
        """Return True if the user may post comments and ratings."""
        return False

    def can_manage_favorites(self) -> bool:
        """Return True if the user may add or remove favorites."""
        return False

    def can_edit_profile(self) -> bool:
        """Return True if the user may edit profile details."""
        return False

    def can_manage_recipes(self) -> bool:
        """Return True if the user may create, edit, or delete recipes."""
        return False

    def can_moderate(self) -> bool:
        """Return True if the user may moderate comments and users."""
        return False


class Guest(User):
    """Unauthenticated visitor with read-only catalog access."""

    def get_role_name(self) -> str:
        """Return localized role title for Guest."""
        return "Гость"

    def get_role_code(self) -> str:
        """Return internal code for Guest."""
        return "guest"


class RegisteredUser(User):
    """Authenticated user able to comment, rate, and manage favorites."""

    def get_role_name(self) -> str:
        """Return localized role title for RegisteredUser."""
        return "Пользователь"

    def get_role_code(self) -> str:
        """Return internal code for RegisteredUser."""
        return "user"

    def can_comment(self) -> bool:
        """Allow commenting when the account is not blocked."""
        return not self.is_blocked

    def can_manage_favorites(self) -> bool:
        """Allow managing favorites when the account is not blocked."""
        return not self.is_blocked

    def can_edit_profile(self) -> bool:
        """Allow profile editing when the account is not blocked."""
        return not self.is_blocked


class Admin(RegisteredUser):
    """Administrator with full catalog CRUD and moderation permissions."""

    def get_role_name(self) -> str:
        """Return localized role title for Admin."""
        return "Администратор"

    def get_role_code(self) -> str:
        """Return internal code for Admin."""
        return "admin"

    def can_manage_recipes(self) -> bool:
        """Allow full recipe CRUD when active."""
        return not self.is_blocked

    def can_moderate(self) -> bool:
        """Allow comment and user moderation when active."""
        return not self.is_blocked
