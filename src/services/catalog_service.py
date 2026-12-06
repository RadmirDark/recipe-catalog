"""Catalog browsing, search, and composite filtering service (SRP, OCP)."""
from typing import List, Optional

from src.domain.entities import Recipe
from src.domain.interfaces import IRecipeReader
from src.patterns.filters import (
    CatalogFilterEngine,
    CategoryFilter,
    CompositeAndFilter,
    DifficultyFilter,
    IngredientFilter,
    MaxCookTimeFilter,
    MinRatingFilter,
    TitleSearchFilter,
)


class RecipeCatalogService:
    """Provides read-only catalog queries and multi-criteria filtering."""

    def __init__(self, recipe_reader: IRecipeReader) -> None:
        self._reader = recipe_reader

    def view_catalog(self) -> List[Recipe]:
        """Return all recipes in the catalog."""
        return self._reader.get_all()

    def get_recipe(self, recipe_id: int) -> Optional[Recipe]:
        """Return a single recipe by ID, or None."""
        return self._reader.get_by_id(recipe_id)

    def get_categories(self) -> List[str]:
        """Return sorted list of unique recipe categories."""
        categories = {r.category for r in self._reader.get_all()}
        return sorted(categories)

    def search_and_filter(
        self,
        query: str = "",
        category: str = "",
        min_rating: float = 0.0,
        max_cook_time: Optional[int] = None,
        difficulty: str = "",
        ingredient: str = "",
    ) -> List[Recipe]:
        """Filter catalog using a dynamically built CompositeAndFilter."""
        composite = CompositeAndFilter()
        if query.strip():
            composite.add(TitleSearchFilter(query))
        if category.strip() and category != "Все категории":
            composite.add(CategoryFilter(category))
        if min_rating > 0.0:
            composite.add(MinRatingFilter(min_rating))
        if max_cook_time is not None and max_cook_time > 0:
            composite.add(MaxCookTimeFilter(max_cook_time))
        if difficulty.strip() and difficulty != "Любая":
            composite.add(DifficultyFilter(difficulty))
        if ingredient.strip():
            composite.add(IngredientFilter(ingredient))

        all_recipes = self._reader.get_all()
        return CatalogFilterEngine.filter_recipes(all_recipes, composite)
