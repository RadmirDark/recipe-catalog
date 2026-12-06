"""Segregated repository interfaces (ISP and DIP).

Business services depend solely on these abstractions rather than concrete
database drivers or storage backends.
"""
from abc import ABC, abstractmethod
from typing import List, Optional

from src.domain.entities import Comment, Recipe, UserRecord


class IRecipeReader(ABC):
    """Read-only interface for querying recipes from storage."""

    @abstractmethod
    def get_all(self) -> List[Recipe]:
        """Return all recipes ordered by creation or identifier."""

    @abstractmethod
    def get_by_id(self, recipe_id: int) -> Optional[Recipe]:
        """Return a single recipe by ID, or None if not found."""

    @abstractmethod
    def search_by_title(self, query: str) -> List[Recipe]:
        """Return recipes whose title contains query (case-insensitive)."""


class IRecipeWriter(ABC):
    """Write interface for creating, updating, and deleting recipes."""

    @abstractmethod
    def add_recipe(self, recipe: Recipe) -> Recipe:
        """Persist a new recipe and return it with assigned ID."""

    @abstractmethod
    def update_recipe(self, recipe: Recipe) -> None:
        """Update an existing recipe record."""

    @abstractmethod
    def delete_recipe(self, recipe_id: int) -> None:
        """Delete a recipe by its identifier."""


class ICommentRepository(ABC):
    """Interface for storing, querying, and moderating recipe comments."""

    @abstractmethod
    def get_by_recipe(self, recipe_id: int) -> List[Comment]:
        """Return all comments belonging to the specified recipe."""

    @abstractmethod
    def get_all_comments(self) -> List[Comment]:
        """Return all comments across the system for moderation."""

    @abstractmethod
    def add_comment(self, comment: Comment) -> Comment:
        """Persist a new comment and recalculate the recipe rating."""

    @abstractmethod
    def delete_comment(self, comment_id: int) -> None:
        """Delete a comment and recalculate the recipe rating."""


class IUserRepository(ABC):
    """Interface for managing user account records."""

    @abstractmethod
    def get_by_username(self, username: str) -> Optional[UserRecord]:
        """Return user record by unique username, or None."""

    @abstractmethod
    def get_user_by_id(self, user_id: int) -> Optional[UserRecord]:
        """Return user record by ID, or None."""

    @abstractmethod
    def get_all_users(self) -> List[UserRecord]:
        """Return all registered users."""

    @abstractmethod
    def add_user(self, user: UserRecord) -> UserRecord:
        """Persist a new user account and return it with ID."""

    @abstractmethod
    def update_user(self, user: UserRecord) -> None:
        """Update user profile, password, or moderation status."""


class IFavoriteRepository(ABC):
    """Interface for managing user favorite recipe links."""

    @abstractmethod
    def add_favorite(self, user_id: int, recipe_id: int) -> None:
        """Add a recipe to the user's favorites."""

    @abstractmethod
    def remove_favorite(self, user_id: int, recipe_id: int) -> None:
        """Remove a recipe from the user's favorites."""

    @abstractmethod
    def is_favorite(self, user_id: int, recipe_id: int) -> bool:
        """Return True if the recipe is in the user's favorites."""

    @abstractmethod
    def get_favorite_ids(self, user_id: int) -> List[int]:
        """Return list of recipe IDs favored by the user."""
