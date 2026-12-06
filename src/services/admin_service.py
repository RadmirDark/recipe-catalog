"""Administration service for recipe CRUD and content/user moderation."""
from typing import List, Optional

from src.domain.entities import Comment, Recipe, User, UserRecord
from src.domain.interfaces import (
    ICommentRepository,
    IRecipeReader,
    IRecipeWriter,
    IUserRepository,
)
from src.patterns.builder import RecipeBuilder
from src.patterns.observer import EventBus, EventType


class AdminService:
    """Enforces Admin permissions for recipe CRUD and moderation tasks."""

    def __init__(
        self,
        recipe_reader: IRecipeReader,
        recipe_writer: IRecipeWriter,
        comment_repo: ICommentRepository,
        user_repo: IUserRepository,
        event_bus: Optional[EventBus] = None,
    ) -> None:
        self._recipe_reader = recipe_reader
        self._recipe_writer = recipe_writer
        self._comment_repo = comment_repo
        self._user_repo = user_repo
        self._event_bus = event_bus

    @staticmethod
    def _ensure_admin(user: User) -> None:
        """Raise PermissionError unless the user has admin privileges."""
        if not user.can_manage_recipes() or not user.can_moderate():
            raise PermissionError(
                "Действие доступно только администратору системы."
            )

    def create_recipe(
        self,
        actor: User,
        title: str,
        category: str,
        description: str,
        ingredients: List[str],
        steps: List[str],
        cook_time_minutes: int,
        difficulty: str,
        servings: int,
        image_path: str = "",
    ) -> Recipe:
        """Build, validate, and persist a new recipe."""
        self._ensure_admin(actor)
        recipe = (
            RecipeBuilder()
            .set_title(title)
            .set_category(category)
            .set_description(description)
            .set_ingredients(ingredients)
            .set_steps(steps)
            .set_cook_time(cook_time_minutes)
            .set_difficulty(difficulty)
            .set_servings(servings)
            .set_image_path(image_path)
            .set_author_id(actor.id)
            .build()
        )
        saved = self._recipe_writer.add_recipe(recipe)
        if self._event_bus is not None:
            self._event_bus.notify(EventType.RECIPES_CHANGED)
        return saved

    def update_recipe(
        self,
        actor: User,
        recipe_id: int,
        title: str,
        category: str,
        description: str,
        ingredients: List[str],
        steps: List[str],
        cook_time_minutes: int,
        difficulty: str,
        servings: int,
        image_path: str = "",
    ) -> Recipe:
        """Validate and update an existing recipe."""
        self._ensure_admin(actor)
        existing = self._recipe_reader.get_by_id(recipe_id)
        if existing is None:
            raise ValueError("Редактируемый рецепт не найден.")

        updated = (
            RecipeBuilder(recipe_id=recipe_id)
            .set_title(title)
            .set_category(category)
            .set_description(description)
            .set_ingredients(ingredients)
            .set_steps(steps)
            .set_cook_time(cook_time_minutes)
            .set_difficulty(difficulty)
            .set_servings(servings)
            .set_image_path(image_path)
            .set_rating_stats(existing.rating, existing.ratings_count)
            .set_author_id(existing.author_id)
            .set_created_at(existing.created_at)
            .build()
        )
        self._recipe_writer.update_recipe(updated)
        if self._event_bus is not None:
            self._event_bus.notify(EventType.RECIPES_CHANGED)
        return updated

    def delete_recipe(self, actor: User, recipe_id: int) -> None:
        """Delete a recipe from the catalog."""
        self._ensure_admin(actor)
        self._recipe_writer.delete_recipe(recipe_id)
        if self._event_bus is not None:
            self._event_bus.notify(EventType.RECIPES_CHANGED)
            self._event_bus.notify(EventType.FAVORITES_CHANGED)

    def list_all_comments(self, actor: User) -> List[Comment]:
        """Return all comments for moderation review."""
        self._ensure_admin(actor)
        return self._comment_repo.get_all_comments()

    def delete_comment(self, actor: User, comment_id: int) -> None:
        """Remove a comment during moderation and update recipe rating."""
        self._ensure_admin(actor)
        self._comment_repo.delete_comment(comment_id)
        if self._event_bus is not None:
            self._event_bus.notify(EventType.COMMENTS_CHANGED)
            self._event_bus.notify(EventType.RECIPES_CHANGED)

    def list_users(self, actor: User) -> List[UserRecord]:
        """Return all registered accounts for administration."""
        self._ensure_admin(actor)
        return self._user_repo.get_all_users()

    def set_user_blocked(
        self, actor: User, target_user_id: int, blocked: bool
    ) -> None:
        """Block or unblock a non-administrator account."""
        self._ensure_admin(actor)
        if actor.id == target_user_id:
            raise ValueError(
                "Нельзя заблокировать собственную учетную запись."
            )
        record = self._user_repo.get_user_by_id(target_user_id)
        if record is None:
            raise ValueError("Пользователь не найден.")
        if record.role == "admin" and blocked:
            raise ValueError("Нельзя заблокировать администратора.")

        record.is_blocked = blocked
        self._user_repo.update_user(record)
        if self._event_bus is not None:
            self._event_bus.notify(EventType.USERS_MODERATION_CHANGED)
