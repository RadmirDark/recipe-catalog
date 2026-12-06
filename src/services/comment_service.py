"""Comment and rating business service."""
from typing import List, Optional

from src.domain.entities import Comment, User
from src.domain.interfaces import ICommentRepository
from src.patterns.observer import EventBus, EventType


class CommentService:
    """Handles reading and publishing user reviews and star ratings."""

    def __init__(
        self,
        comment_repo: ICommentRepository,
        event_bus: Optional[EventBus] = None,
    ) -> None:
        self._comment_repo = comment_repo
        self._event_bus = event_bus

    def get_recipe_comments(self, recipe_id: int) -> List[Comment]:
        """Return all comments for the specified recipe."""
        return self._comment_repo.get_by_recipe(recipe_id)

    def add_comment(
        self,
        user: User,
        recipe_id: int,
        text: str,
        rating: int,
    ) -> Comment:
        """Validate and save a new comment with rating (1..5)."""
        if user.id is None or not user.can_comment():
            raise PermissionError(
                "Оставлять отзывы могут только авторизованные пользователи."
            )
        cleaned_text = text.strip()
        if not cleaned_text:
            raise ValueError("Текст комментария не может быть пустым.")
        if not 1 <= rating <= 5:
            raise ValueError("Оценка должна быть целым числом от 1 до 5.")

        comment = self._comment_repo.add_comment(
            Comment(
                id=0,
                recipe_id=recipe_id,
                user_id=user.id,
                author_name=user.display_name,
                text=cleaned_text,
                rating=rating,
            )
        )
        if self._event_bus is not None:
            self._event_bus.notify(EventType.COMMENTS_CHANGED)
            self._event_bus.notify(EventType.RECIPES_CHANGED)
        return comment
