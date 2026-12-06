"""Unit tests for Strategy, Composite, Factory, Builder, and Observer."""
import pytest

from src.domain.entities import Admin, Guest, RegisteredUser, User
from src.patterns.builder import RecipeBuilder
from src.patterns.factory import UserFactory
from src.patterns.filters import (
    CatalogFilterEngine,
    CategoryFilter,
    CompositeAndFilter,
    CompositeOrFilter,
    DifficultyFilter,
    IngredientFilter,
    MaxCookTimeFilter,
    MinRatingFilter,
    TitleSearchFilter,
)
from src.patterns.observer import EventBus, EventType, IEventObserver


def _sample_recipes():
    r1 = (
        RecipeBuilder(1)
        .set_title("Борщ классический")
        .set_category("Супы")
        .set_description("Наваристый суп")
        .set_ingredients(["Говядина", "Свекла", "Капуста"])
        .set_steps(["Сварить бульон", "Добавить овощи"])
        .set_cook_time(90)
        .set_difficulty("Средняя")
        .set_servings(4)
        .set_rating_stats(4.8, 10)
        .build()
    )
    r2 = (
        RecipeBuilder(2)
        .set_title("Сырники")
        .set_category("Завтраки")
        .set_description("Быстрый завтрак из творога")
        .set_ingredients(["Творог", "Яйцо", "Мука"])
        .set_steps(["Смешать", "Обжарить"])
        .set_cook_time(20)
        .set_difficulty("Легкая")
        .set_servings(2)
        .set_rating_stats(4.2, 5)
        .build()
    )
    return [r1, r2]


def test_strategy_and_composite_filters():
    recipes = _sample_recipes()

    soups = CatalogFilterEngine.filter_recipes(recipes, CategoryFilter("Супы"))
    assert [r.title for r in soups] == ["Борщ классический"]

    fast = CatalogFilterEngine.filter_recipes(recipes, MaxCookTimeFilter(30))
    assert [r.title for r in fast] == ["Сырники"]

    and_filter = CompositeAndFilter(
        [MinRatingFilter(4.5), IngredientFilter("свекла")]
    )
    assert len(CatalogFilterEngine.filter_recipes(recipes, and_filter)) == 1

    or_filter = CompositeOrFilter(
        [DifficultyFilter("Легкая"), TitleSearchFilter("борщ")]
    )
    assert len(CatalogFilterEngine.filter_recipes(recipes, or_filter)) == 2


def test_factory_creates_substitutable_roles():
    guest = UserFactory.create_guest()
    user = UserFactory.create_user("user", 2, "anna", "Анна")
    admin = UserFactory.create_user("admin", 1, "adm", "Админ")

    for role_obj in (guest, user, admin):
        assert isinstance(role_obj, User)
        assert isinstance(role_obj.get_role_name(), str)

    assert isinstance(guest, Guest)
    assert not guest.can_comment()
    assert isinstance(user, RegisteredUser)
    assert user.can_comment() and not user.can_manage_recipes()
    assert isinstance(admin, Admin)
    assert admin.can_manage_recipes() and admin.can_moderate()

    with pytest.raises(ValueError):
        UserFactory.create_user("unknown", 3, "x", "X")


def test_builder_validation():
    with pytest.raises(ValueError):
        RecipeBuilder().set_title("").build()

    with pytest.raises(ValueError):
        (
            RecipeBuilder()
            .set_title("Тест")
            .set_ingredients([])
            .set_steps(["Шаг 1"])
            .build()
        )


def test_observer_event_bus():
    received = []

    class DummyObserver(IEventObserver):
        def on_event(self, event_type: EventType) -> None:
            received.append(event_type)

    bus = EventBus()
    obs = DummyObserver()
    bus.subscribe(EventType.RECIPES_CHANGED, obs)
    bus.notify(EventType.RECIPES_CHANGED)
    assert received == [EventType.RECIPES_CHANGED]

    bus.unsubscribe(EventType.RECIPES_CHANGED, obs)
    bus.notify(EventType.RECIPES_CHANGED)
    assert received == [EventType.RECIPES_CHANGED]
