"""Integration tests for Auth, Catalog, Favorites, Comments, and Admin."""
import pytest

from src.database.seed import seed_database
from src.patterns.observer import EventBus
from src.repositories.sqlite_storage import SQLiteStorage
from src.services.admin_service import AdminService
from src.services.auth_service import AuthService
from src.services.catalog_service import RecipeCatalogService
from src.services.comment_service import CommentService
from src.services.favorite_service import FavoriteService


@pytest.fixture
def env():
    """Build wired services backed by an in-memory SQLite database."""
    storage = SQLiteStorage(":memory:")
    bus = EventBus()
    seed_database(storage, storage, storage, storage, storage)
    auth = AuthService(storage, bus)
    catalog = RecipeCatalogService(storage)
    favorites = FavoriteService(storage, storage, bus)
    comments = CommentService(storage, bus)
    admin = AdminService(storage, storage, storage, storage, bus)
    yield storage, auth, catalog, favorites, comments, admin
    storage.close()


def test_seed_and_catalog_filtering(env):
    _, _, catalog, _, _, _ = env
    assert len(catalog.view_catalog()) == 12

    results = catalog.search_and_filter(
        category="Завтраки",
        max_cook_time=25,
        difficulty="Легкая",
        ingredient="творог",
    )
    assert [r.title for r in results] == ["Сырники с ванилью"]


def test_registration_recovery_and_profile(env):
    _, auth, _, _, _, _ = env
    user = auth.register(
        username="new_chef",
        display_name="Новый Повар",
        email="chef@test.ru",
        password="secret",
        security_question="Любимый фрукт?",
        security_answer="манго",
    )
    assert user.can_comment()

    auth.logout()
    assert not auth.current_user.can_comment()

    assert auth.get_security_question("new_chef") == "Любимый фрукт?"
    auth.recover_password("new_chef", "Манго", "newpass123")
    logged = auth.login("new_chef", "newpass123")
    assert logged.username == "new_chef"

    updated = auth.update_profile("Шеф Повар", "new@test.ru", "Опыт 5 лет")
    assert updated.display_name == "Шеф Повар"


def test_permissions_and_moderation(env):
    _, auth, catalog, favorites, comments, admin = env
    recipe = catalog.view_catalog()[0]

    with pytest.raises(PermissionError):
        favorites.toggle_favorite(auth.current_user, recipe.id)

    with pytest.raises(PermissionError):
        admin.delete_recipe(auth.current_user, recipe.id)

    auth.login("chef_anna", "user123")
    assert favorites.toggle_favorite(auth.current_user, recipe.id) in (
        True,
        False,
    )
    created_comment = comments.add_comment(
        auth.current_user, recipe.id, "Отличный вкус!", 5
    )
    assert created_comment.id > 0

    with pytest.raises(PermissionError):
        admin.delete_comment(auth.current_user, created_comment.id)

    auth.login("admin", "admin123")
    new_rec = admin.create_recipe(
        actor=auth.current_user,
        title="Омлет с сыром",
        category="Завтраки",
        description="Нежный омлет",
        ingredients=["Яйца — 3 шт.", "Сыр — 50 г"],
        steps=["Взбить яйца", "Пожарить под крышкой"],
        cook_time_minutes=10,
        difficulty="Легкая",
        servings=1,
    )
    assert catalog.get_recipe(new_rec.id) is not None

    anna_record = [
        u for u in admin.list_users(auth.current_user)
        if u.username == "chef_anna"
    ][0]
    admin.set_user_blocked(auth.current_user, anna_record.id, True)
    auth.logout()
    with pytest.raises(PermissionError):
        auth.login("chef_anna", "user123")
