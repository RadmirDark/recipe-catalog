"""
Ядро бизнес-логики приложения "Каталог рецептов".
Демонстрация принципов SOLID, KISS, DRY.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional


# 1. СУЩНОСТИ (Entities)

@dataclass
class Recipe:
    """Сущность Рецепта (KISS: простая структура данных без сложной логики)"""
    id: int
    title: str
    category: str
    content: str
    rating: float = 0.0


@dataclass
class Comment:
    id: int
    recipe_id: int
    user_id: int
    text: str

# 2. ИНТЕРФЕЙСЫ (Interface Segregation Principle - ISP)
# Разделяем толстые интерфейсы на маленькие и специфичные.

class IRecipeReader(ABC):
    @abstractmethod
    def get_all(self) -> List[Recipe]: pass

    @abstractmethod
    def search_by_title(self, query: str) -> List[Recipe]: pass


class IRecipeWriter(ABC):
    @abstractmethod
    def add_recipe(self, recipe: Recipe) -> None: pass

    @abstractmethod
    def delete_recipe(self, recipe_id: int) -> None: pass


class ICommentModerator(ABC):
    @abstractmethod
    def delete_comment(self, comment_id: int) -> None: pass



# 3. РЕАЛИЗАЦИЯ ХРАНИЛИЩА (Dependency Inversion Principle - DIP)

class InMemoryRecipeRepository(IRecipeReader, IRecipeWriter):
    """
    Конкретная реализация хранилища.
    Бизнес-логика не будет зависеть от этого класса, только от абстракций IRecipeReader/Writer.
    """

    def __init__(self):
        self._recipes: List[Recipe] = []

    def get_all(self) -> List[Recipe]:
        return self._recipes

    def search_by_title(self, query: str) -> List[Recipe]:
        # DRY: Поиск реализован в одном месте
        return [r for r in self._recipes if query.lower() in r.title.lower()]

    def add_recipe(self, recipe: Recipe) -> None:
        self._recipes.append(recipe)

    def delete_recipe(self, recipe_id: int) -> None:
        self._recipes = [r for r in self._recipes if r.id != recipe_id]



# 4. СЕРВИСЫ (Single Responsibility Principle - SRP)
# У каждого сервиса только одна зона ответственности.

class RecipeCatalogService:
    """Сервис для работы с каталогом (Доступен Гостю и Пользователю)"""

    # DIP: Зависим от абстракции (IRecipeReader), а не от конкретной БД.
    def __init__(self, repository: IRecipeReader):
        self.repository = repository

    def view_catalog(self) -> List[Recipe]:
        return self.repository.get_all()

    def find_recipes(self, title: str) -> List[Recipe]:
        # KISS: простая делегация вызова, никакой избыточной логики
        if not title:
            return self.view_catalog()
        return self.repository.search_by_title(title)



# 5. СТРАТЕГИИ ФИЛЬТРАЦИИ (Open/Closed Principle - OCP)
# Систему фильтрации можно расширять новыми классами, не меняя старый код.

class IRecipeFilter(ABC):
    @abstractmethod
    def is_match(self, recipe: Recipe) -> bool: pass


class CategoryFilter(IRecipeFilter):
    def __init__(self, category: str):
        self.category = category

    def is_match(self, recipe: Recipe) -> bool:
        return recipe.category.lower() == self.category.lower()


class CatalogFilterService:
    """Сервис применения OCP-совместимых фильтров"""

    @staticmethod
    def filter_recipes(recipes: List[Recipe], filter_strategy: IRecipeFilter) -> List[Recipe]:
        return [r for r in recipes if filter_strategy.is_match(r)]



# 6. РОЛИ И ПРОВЕРКА ПРАВ (Liskov Substitution Principle - LSP)

class User(ABC):
    """Базовый класс пользователя. Подклассы могут заменять его без поломки системы."""

    def __init__(self, username: str):
        self.username = username

    @abstractmethod
    def get_role_name(self) -> str: pass


class Guest(User):
    def get_role_name(self) -> str: return "Гость"


class Admin(User):
    def get_role_name(self) -> str: return "Администратор"


# Пример использования:
if __name__ == "__main__":
    # 1. Инициализация (Dependency Injection)
    repo = InMemoryRecipeRepository()
    catalog_service = RecipeCatalogService(repo)

    # 2. Наполнение данными
    repo.add_recipe(Recipe(1, "Борщ", "Супы", "Рецепт красного борща..."))
    repo.add_recipe(Recipe(2, "Тирамису", "Десерты", "Рецепт итальянского десерта..."))

    # 3. Использование функционала (Гость ищет рецепты)
    guest = Guest("Аноним")
    print(f"[{guest.get_role_name()}] Ищет борщ:")
    results = catalog_service.find_recipes("Борщ")
    for r in results:
        print(f" - {r.title} ({r.category})")

    # 4. Использование фильтров (OCP)
    print("\nФильтрация по десертам:")
    all_recipes = catalog_service.view_catalog()
    desserts = CatalogFilterService.filter_recipes(all_recipes, CategoryFilter("Десерты"))
    for d in desserts:
        print(f" - {d.title}")