"""Tests for SQLiteStorage and InMemoryStorage repositories."""
import pytest

from src.database.security import hash_secret
from src.domain.entities import Comment, UserRecord
from src.patterns.builder import RecipeBuilder
from src.repositories.in_memory_storage import InMemoryStorage
from src.repositories.sqlite_storage import SQLiteStorage


@pytest.fixture(params=["memory", "sqlite"])
def storage(request):
    """Provide both repository backends to verify identical behavior."""
    if request.param == "memory":
        yield InMemoryStorage()
    else:
        db = SQLiteStorage(":memory:")
        yield db
        db.close()


def _make_recipe(title="Паста"):
    return (
        RecipeBuilder()
        .set_title(title)
        .set_category("Основные блюда")
        .set_description("Описание")
        .set_ingredients(["Паста", "Соус"])
        .set_steps(["Сварить", "Подать"])
        .set_cook_time(15)
        .set_servings(2)
        .build()
    )


def _make_user(storage, username="tester"):
    pwd_hash, salt = hash_secret("pass123")
    return storage.add_user(
        UserRecord(
            id=0,
            username=username,
            display_name="Тестер",
            email="t@example.com",
            password_hash=pwd_hash,
            salt=salt,
            role="user",
        )
    )


def test_recipe_crud_and_search(storage):
    created = storage.add_recipe(_make_recipe("Суп дня"))
    assert created.id > 0
    assert len(storage.get_all()) == 1

    created.title = "Суп овощной"
    storage.update_recipe(created)
    found = storage.search_by_title("овощной")
    assert len(found) == 1
    assert found[0].title == "Суп овощной"

    storage.delete_recipe(created.id)
    assert storage.get_by_id(created.id) is None


def test_comments_recalculate_rating_and_favorites(storage):
    user = _make_user(storage)
    recipe = storage.add_recipe(_make_recipe("Салат"))

    c1 = storage.add_comment(
        Comment(0, recipe.id, user.id, user.display_name, "Отлично", 5)
    )
    storage.add_comment(
        Comment(0, recipe.id, user.id, user.display_name, "Нормально", 3)
    )
    refreshed = storage.get_by_id(recipe.id)
    assert refreshed is not None
    assert refreshed.ratings_count == 2
    assert refreshed.rating == 4.0

    storage.delete_comment(c1.id)
    after_del = storage.get_by_id(recipe.id)
    assert after_del.ratings_count == 1
    assert after_del.rating == 3.0

    storage.add_favorite(user.id, recipe.id)
    assert storage.is_favorite(user.id, recipe.id)
    assert storage.get_favorite_ids(user.id) == [recipe.id]
    storage.remove_favorite(user.id, recipe.id)
    assert not storage.is_favorite(user.id, recipe.id)
