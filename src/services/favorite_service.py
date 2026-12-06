"""Favorites collection management service."""
from typing import List, Optional

from src.domain.entities import Recipe, User
from src.domain.interfaces import IFavoriteRepository, IRecipeReader
from src.patterns.observer import EventBus, EventType


class FavoriteService:
    """Manages personal favorite recipe lists for authenticated users."""

    def __init__(
        self,
        favorite_repo: IFavoriteRepository,
        recipe_reader: IRecipeReader,
        event_bus: Optional[EventBus] = None,
    ) -> None:
        self._favorite_repo = favorite_repo
        self._recipe_reader = recipe_reader
        self._event_bus = event_bus

    def is_favorite(self, user: User, recipe_id: int) -> bool:
        """Return True if user has marked recipe_id as favorite."""
        if user.id is None or not user.can_manage_favorites():
            return False
        return self._favorite_repo.is_favorite(user.id, recipe_id)

    def toggle_favorite(self, user: User, recipe_id: int) -> bool:
        """Toggle favorite status for a recipe and return the new state."""
        if user.id is None or not user.can_manage_favorites():
            raise PermissionError(
                "Добавлять в избранное могут только авторизованные "
                "пользователи."
            )
        if self._favorite_repo.is_favorite(user.id, recipe_id):
            self._favorite_repo.remove_favorite(user.id, recipe_id)
            new_state = False
        else:
            self._favorite_repo.add_favorite(user.id, recipe_id)
            new_state = True

        if self._event_bus is not None:
            self._event_bus.notify(EventType.FAVORITES_CHANGED)
        return new_state

    def get_user_favorites(self, user: User) -> List[Recipe]:
        """Return full Recipe objects saved in user's favorites."""
        if user.id is None or not user.can_manage_favorites():
            return []
        fav_ids = self._favorite_repo.get_favorite_ids(user.id)
        recipes: List[Recipe] = []
        for rid in fav_ids:
            recipe = self._recipe_reader.get_by_id(rid)
            if recipe is not None:
                recipes.append(recipe)
        return recipes
