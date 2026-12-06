"""Builder pattern for step-by-step construction and validation of Recipe."""
from typing import List, Optional

from src.domain.entities import Recipe


class RecipeBuilder:
    """Fluent builder for constructing validated Recipe entities."""

    def __init__(self, recipe_id: int = 0) -> None:
        self._id = recipe_id
        self._title = ""
        self._category = "Основные блюда"
        self._description = ""
        self._ingredients: List[str] = []
        self._steps: List[str] = []
        self._cook_time_minutes = 30
        self._difficulty = "Средняя"
        self._servings = 2
        self._image_path = ""
        self._rating = 0.0
        self._ratings_count = 0
        self._author_id: Optional[int] = None
        self._created_at = ""

    def set_title(self, title: str) -> "RecipeBuilder":
        """Set recipe title."""
        self._title = title.strip()
        return self

    def set_category(self, category: str) -> "RecipeBuilder":
        """Set recipe category."""
        self._category = category.strip()
        return self

    def set_description(self, description: str) -> "RecipeBuilder":
        """Set short culinary description."""
        self._description = description.strip()
        return self

    def set_ingredients(self, ingredients: List[str]) -> "RecipeBuilder":
        """Replace ingredient list, stripping blank lines."""
        self._ingredients = [
            item.strip() for item in ingredients if item.strip()
        ]
        return self

    def add_ingredient(self, ingredient: str) -> "RecipeBuilder":
        """Append a single ingredient line."""
        cleaned = ingredient.strip()
        if cleaned:
            self._ingredients.append(cleaned)
        return self

    def set_steps(self, steps: List[str]) -> "RecipeBuilder":
        """Replace preparation steps, stripping blank lines."""
        self._steps = [step.strip() for step in steps if step.strip()]
        return self

    def add_step(self, step: str) -> "RecipeBuilder":
        """Append a single preparation step."""
        cleaned = step.strip()
        if cleaned:
            self._steps.append(cleaned)
        return self

    def set_cook_time(self, minutes: int) -> "RecipeBuilder":
        """Set cooking time in minutes."""
        self._cook_time_minutes = minutes
        return self

    def set_difficulty(self, difficulty: str) -> "RecipeBuilder":
        """Set difficulty label."""
        self._difficulty = difficulty.strip() or "Средняя"
        return self

    def set_servings(self, servings: int) -> "RecipeBuilder":
        """Set number of servings."""
        self._servings = servings
        return self

    def set_image_path(self, image_path: str) -> "RecipeBuilder":
        """Set dish image path."""
        self._image_path = image_path.strip()
        return self

    def set_rating_stats(
        self, rating: float, ratings_count: int
    ) -> "RecipeBuilder":
        """Set initial rating statistics."""
        self._rating = rating
        self._ratings_count = ratings_count
        return self

    def set_author_id(self, author_id: Optional[int]) -> "RecipeBuilder":
        """Set optional author user ID."""
        self._author_id = author_id
        return self

    def set_created_at(self, created_at: str) -> "RecipeBuilder":
        """Set ISO timestamp string."""
        self._created_at = created_at
        return self

    def build(self) -> Recipe:
        """Validate accumulated fields and construct a Recipe entity."""
        if not self._title:
            raise ValueError("Название рецепта не может быть пустым.")
        if not self._category:
            raise ValueError("Категория рецепта должна быть указана.")
        if self._cook_time_minutes <= 0:
            raise ValueError(
                "Время приготовления должно быть больше 0 минут."
            )
        if self._servings <= 0:
            raise ValueError("Количество порций должно быть больше 0.")
        if not self._ingredients:
            raise ValueError("Укажите хотя бы один ингредиент.")
        if not self._steps:
            raise ValueError("Укажите хотя бы один шаг приготовления.")

        return Recipe(
            id=self._id,
            title=self._title,
            category=self._category,
            description=self._description,
            ingredients=list(self._ingredients),
            steps=list(self._steps),
            cook_time_minutes=self._cook_time_minutes,
            difficulty=self._difficulty,
            servings=self._servings,
            image_path=self._image_path,
            rating=self._rating,
            ratings_count=self._ratings_count,
            author_id=self._author_id,
            created_at=self._created_at,
        )
