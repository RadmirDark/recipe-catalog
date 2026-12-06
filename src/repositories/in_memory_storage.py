"""In-memory repository implementation for fast isolated unit testing."""
from datetime import datetime
from typing import Dict, List, Optional, Set

from src.domain.entities import Comment, Recipe, UserRecord
from src.domain.interfaces import (
    ICommentRepository,
    IFavoriteRepository,
    IRecipeReader,
    IRecipeWriter,
    IUserRepository,
)


class InMemoryStorage(
    IRecipeReader,
    IRecipeWriter,
    ICommentRepository,
    IUserRepository,
    IFavoriteRepository,
):
    """In-memory storage matching all domain repository abstractions."""

    def __init__(self) -> None:
        self._recipes: Dict[int, Recipe] = {}
        self._comments: Dict[int, Comment] = {}
        self._users: Dict[int, UserRecord] = {}
        self._favorites: Dict[int, Set[int]] = {}
        self._recipe_seq = 1
        self._comment_seq = 1
        self._user_seq = 1

    @staticmethod
    def _now_iso() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M")

    def get_all(self) -> List[Recipe]:
        """Return all recipes sorted by ID."""
        return [self._recipes[rid] for rid in sorted(self._recipes)]

    def get_by_id(self, entity_id: int) -> Optional[Recipe]:
        """Return recipe by ID, or None."""
        return self._recipes.get(entity_id)

    def search_by_title(self, query: str) -> List[Recipe]:
        """Return recipes matching title substring case-insensitively."""
        lowered = query.strip().lower()
        return [
            recipe
            for recipe in self.get_all()
            if lowered in recipe.title.lower()
        ]

    def add_recipe(self, recipe: Recipe) -> Recipe:
        """Store a new recipe and assign sequential ID."""
        recipe.id = self._recipe_seq
        self._recipe_seq += 1
        recipe.created_at = recipe.created_at or self._now_iso()
        self._recipes[recipe.id] = recipe
        return recipe

    def update_recipe(self, recipe: Recipe) -> None:
        """Update an existing recipe if present."""
        if recipe.id in self._recipes:
            self._recipes[recipe.id] = recipe

    def delete_recipe(self, recipe_id: int) -> None:
        """Delete recipe and cascade-remove its comments and favorites."""
        self._recipes.pop(recipe_id, None)
        to_remove = [
            cid
            for cid, comment in self._comments.items()
            if comment.recipe_id == recipe_id
        ]
        for cid in to_remove:
            self._comments.pop(cid, None)
        for favs in self._favorites.values():
            favs.discard(recipe_id)

    def _recalculate_rating(self, recipe_id: int) -> None:
        """Recalculate average rating for the target recipe."""
        recipe = self._recipes.get(recipe_id)
        if recipe is None:
            return
        related = [
            c.rating
            for c in self._comments.values()
            if c.recipe_id == recipe_id
        ]
        recipe.ratings_count = len(related)
        recipe.rating = (
            round(sum(related) / len(related), 2) if related else 0.0
        )

    def get_by_recipe(self, recipe_id: int) -> List[Comment]:
        """Return comments for a recipe ordered newest-first."""
        return [
            c
            for c in sorted(
                self._comments.values(), key=lambda x: x.id, reverse=True
            )
            if c.recipe_id == recipe_id
        ]

    def get_all_comments(self) -> List[Comment]:
        """Return all comments ordered newest-first."""
        return sorted(
            self._comments.values(), key=lambda x: x.id, reverse=True
        )

    def add_comment(self, comment: Comment) -> Comment:
        """Add comment and recalculate parent recipe rating."""
        comment.id = self._comment_seq
        self._comment_seq += 1
        comment.created_at = comment.created_at or self._now_iso()
        self._comments[comment.id] = comment
        self._recalculate_rating(comment.recipe_id)
        return comment

    def delete_comment(self, comment_id: int) -> None:
        """Delete comment and recalculate parent recipe rating."""
        comment = self._comments.pop(comment_id, None)
        if comment is not None:
            self._recalculate_rating(comment.recipe_id)

    def get_by_username(self, username: str) -> Optional[UserRecord]:
        """Find user by case-insensitive username."""
        target = username.strip().lower()
        for user in self._users.values():
            if user.username.lower() == target:
                return user
        return None

    def get_user_by_id(self, user_id: int) -> Optional[UserRecord]:
        """Find user by ID (internal helper)."""
        return self._users.get(user_id)

    def get_all_users(self) -> List[UserRecord]:
        """Return all users sorted by ID."""
        return [self._users[uid] for uid in sorted(self._users)]

    def add_user(self, user: UserRecord) -> UserRecord:
        """Store new user with sequential ID."""
        user.id = self._user_seq
        self._user_seq += 1
        user.created_at = user.created_at or self._now_iso()
        self._users[user.id] = user
        return user

    def update_user(self, user: UserRecord) -> None:
        """Update existing user record."""
        if user.id in self._users:
            self._users[user.id] = user

    def add_favorite(self, user_id: int, recipe_id: int) -> None:
        """Mark recipe as favorite for user."""
        self._favorites.setdefault(user_id, set()).add(recipe_id)

    def remove_favorite(self, user_id: int, recipe_id: int) -> None:
        """Unmark recipe as favorite for user."""
        self._favorites.get(user_id, set()).discard(recipe_id)

    def is_favorite(self, user_id: int, recipe_id: int) -> bool:
        """Return True if recipe is in user favorites."""
        return recipe_id in self._favorites.get(user_id, set())

    def get_favorite_ids(self, user_id: int) -> List[int]:
        """Return sorted list of favorite recipe IDs."""
        return sorted(self._favorites.get(user_id, set()))
