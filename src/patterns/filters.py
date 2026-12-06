"""Strategy and Composite patterns for recipe filtering (OCP)."""
from abc import ABC, abstractmethod
from typing import Iterable, List

from src.domain.entities import Recipe


class IRecipeFilter(ABC):
    """Strategy interface for matching a recipe against a criterion."""

    @abstractmethod
    def is_match(self, recipe: Recipe) -> bool:
        """Return True if the given recipe satisfies the filter."""


class CategoryFilter(IRecipeFilter):
    """Filter recipes by exact category name (case-insensitive)."""

    def __init__(self, category: str) -> None:
        self.category = category.strip().lower()

    def is_match(self, recipe: Recipe) -> bool:
        """Check whether recipe category matches target category."""
        return recipe.category.strip().lower() == self.category


class TitleSearchFilter(IRecipeFilter):
    """Filter recipes by substring match in title or description."""

    def __init__(self, query: str) -> None:
        self.query = query.strip().lower()

    def is_match(self, recipe: Recipe) -> bool:
        """Check whether query appears in recipe title or description."""
        if not self.query:
            return True
        haystack = f"{recipe.title} {recipe.description}".lower()
        return self.query in haystack


class MinRatingFilter(IRecipeFilter):
    """Filter recipes whose average rating is at least min_rating."""

    def __init__(self, min_rating: float) -> None:
        self.min_rating = min_rating

    def is_match(self, recipe: Recipe) -> bool:
        """Check whether recipe rating meets the minimum threshold."""
        return recipe.rating >= self.min_rating


class MaxCookTimeFilter(IRecipeFilter):
    """Filter recipes prepared within max_minutes."""

    def __init__(self, max_minutes: int) -> None:
        self.max_minutes = max_minutes

    def is_match(self, recipe: Recipe) -> bool:
        """Check whether cook time does not exceed the limit."""
        return recipe.cook_time_minutes <= self.max_minutes


class DifficultyFilter(IRecipeFilter):
    """Filter recipes by difficulty level."""

    def __init__(self, difficulty: str) -> None:
        self.difficulty = difficulty.strip().lower()

    def is_match(self, recipe: Recipe) -> bool:
        """Check whether recipe difficulty matches target value."""
        return recipe.difficulty.strip().lower() == self.difficulty


class IngredientFilter(IRecipeFilter):
    """Filter recipes containing a specified ingredient substring."""

    def __init__(self, ingredient: str) -> None:
        self.ingredient = ingredient.strip().lower()

    def is_match(self, recipe: Recipe) -> bool:
        """Check whether any ingredient contains the target substring."""
        if not self.ingredient:
            return True
        return any(
            self.ingredient in item.lower() for item in recipe.ingredients
        )


class CompositeAndFilter(IRecipeFilter):
    """Composite filter combining multiple strategies via logical AND."""

    def __init__(self, filters: Iterable[IRecipeFilter] = ()) -> None:
        self._filters: List[IRecipeFilter] = list(filters)

    def add(self, strategy: IRecipeFilter) -> None:
        """Append a child filter strategy."""
        self._filters.append(strategy)

    def is_match(self, recipe: Recipe) -> bool:
        """Return True only if all child filters match the recipe."""
        return all(strategy.is_match(recipe) for strategy in self._filters)


class CompositeOrFilter(IRecipeFilter):
    """Composite filter combining multiple strategies via logical OR."""

    def __init__(self, filters: Iterable[IRecipeFilter] = ()) -> None:
        self._filters: List[IRecipeFilter] = list(filters)

    def add(self, strategy: IRecipeFilter) -> None:
        """Append a child filter strategy."""
        self._filters.append(strategy)

    def is_match(self, recipe: Recipe) -> bool:
        """Return True if empty or at least one child filter matches."""
        if not self._filters:
            return True
        return any(strategy.is_match(recipe) for strategy in self._filters)


class CatalogFilterEngine:
    """Stateless service applying an IRecipeFilter strategy to recipes."""

    @staticmethod
    def filter_recipes(
        recipes: List[Recipe],
        filter_strategy: IRecipeFilter,
    ) -> List[Recipe]:
        """Return recipes that satisfy the given filter strategy."""
        return [
            recipe for recipe in recipes if filter_strategy.is_match(recipe)
        ]
