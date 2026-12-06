"""Main application window observing domain events via EventBus."""
from pathlib import Path
from typing import List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from src.domain.entities import Recipe
from src.patterns.observer import EventBus, EventType
from src.services.admin_service import AdminService
from src.services.auth_service import AuthService
from src.services.catalog_service import RecipeCatalogService
from src.services.comment_service import CommentService
from src.services.favorite_service import FavoriteService
from src.ui.dialogs import (
    AdminPanelDialog,
    AuthDialog,
    ProfileDialog,
    RecipeDetailDialog,
)
from src.ui.widgets import RecipeCard


class MainWindow(QMainWindow):
    """Primary desktop window for browsing and managing recipes."""

    def __init__(
        self,
        catalog_service: RecipeCatalogService,
        auth_service: AuthService,
        favorite_service: FavoriteService,
        comment_service: CommentService,
        admin_service: AdminService,
        event_bus: EventBus,
        base_dir: Optional[Path] = None,
    ) -> None:
        super().__init__()
        self._catalog = catalog_service
        self._auth = auth_service
        self._favorites = favorite_service
        self._comments = comment_service
        self._admin = admin_service
        self._event_bus = event_bus
        self._base_dir = base_dir or Path.cwd()
        self._favorites_only = False

        for event in (
            EventType.RECIPES_CHANGED,
            EventType.FAVORITES_CHANGED,
            EventType.USER_CHANGED,
        ):
            self._event_bus.subscribe(event, self)

        self.setWindowTitle("Каталог кулинарных рецептов")
        self.resize(1240, 780)
        self._build_ui()
        self._update_user_controls()
        self.refresh_catalog()

    def on_event(self, event_type: EventType) -> None:
        """React to domain events emitted by services."""
        if event_type == EventType.USER_CHANGED:
            if not self._auth.current_user.can_manage_favorites():
                self._favorites_only = False
            self._update_user_controls()
        self.refresh_catalog()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        top_bar = QFrame()
        top_bar.setObjectName("TopBar")
        top_lay = QHBoxLayout(top_bar)
        top_lay.setContentsMargins(18, 12, 18, 12)
        top_lay.setSpacing(12)

        app_title = QLabel("Каталог рецептов")
        app_title.setObjectName("AppTitle")
        top_lay.addWidget(app_title)

        self._search_edit = QLineEdit()
        self._search_edit.setPlaceholderText(
            "Поиск рецептов по названию или описанию..."
        )
        self._search_edit.setMinimumWidth(300)
        self._search_edit.textChanged.connect(self.refresh_catalog)
        top_lay.addWidget(self._search_edit, 1)

        self._role_badge = QLabel()
        self._role_badge.setObjectName("RoleBadge")
        top_lay.addWidget(self._role_badge)

        self._fav_mode_btn = QPushButton("Избранное")
        self._fav_mode_btn.setCheckable(True)
        self._fav_mode_btn.clicked.connect(self._toggle_favorites_mode)
        top_lay.addWidget(self._fav_mode_btn)

        self._profile_btn = QPushButton("Профиль")
        self._profile_btn.clicked.connect(self._open_profile)
        top_lay.addWidget(self._profile_btn)

        self._admin_btn = QPushButton("Админ-панель")
        self._admin_btn.setObjectName("PrimaryButton")
        self._admin_btn.clicked.connect(self._open_admin_panel)
        top_lay.addWidget(self._admin_btn)

        self._login_btn = QPushButton("Войти / Регистрация")
        self._login_btn.setObjectName("PrimaryButton")
        self._login_btn.clicked.connect(self._open_auth)
        top_lay.addWidget(self._login_btn)

        self._logout_btn = QPushButton("Выйти")
        self._logout_btn.clicked.connect(self._do_logout)
        top_lay.addWidget(self._logout_btn)

        root.addWidget(top_bar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(250)
        side_lay = QVBoxLayout(sidebar)
        side_lay.setContentsMargins(16, 16, 16, 16)
        side_lay.setSpacing(10)

        cat_hdr = QLabel("Категории")
        cat_hdr.setObjectName("SectionHeader")
        side_lay.addWidget(cat_hdr)

        self._category_list = QListWidget()
        self._category_list.addItem("Все категории")
        for category in self._catalog.get_categories():
            self._category_list.addItem(category)
        self._category_list.setCurrentRow(0)
        self._category_list.setFixedHeight(196)
        self._category_list.currentTextChanged.connect(self.refresh_catalog)
        side_lay.addWidget(self._category_list)

        side_lay.addWidget(QLabel("Сложность:"))
        self._difficulty_combo = QComboBox()
        self._difficulty_combo.addItems(
            ["Любая", "Легкая", "Средняя", "Сложная"]
        )
        self._difficulty_combo.currentTextChanged.connect(self.refresh_catalog)
        side_lay.addWidget(self._difficulty_combo)

        side_lay.addWidget(QLabel("Минимальный рейтинг:"))
        self._rating_combo = QComboBox()
        self._rating_combo.addItem("Любой", 0.0)
        self._rating_combo.addItem("от 4.0 ★", 4.0)
        self._rating_combo.addItem("от 4.5 ★", 4.5)
        self._rating_combo.currentIndexChanged.connect(self.refresh_catalog)
        side_lay.addWidget(self._rating_combo)

        side_lay.addWidget(QLabel("Макс. время (мин, 0 = без огр.):"))
        self._time_spin = QSpinBox()
        self._time_spin.setRange(0, 300)
        self._time_spin.setSingleStep(10)
        self._time_spin.valueChanged.connect(self.refresh_catalog)
        side_lay.addWidget(self._time_spin)

        side_lay.addWidget(QLabel("Ингредиент:"))
        self._ingredient_edit = QLineEdit()
        self._ingredient_edit.setPlaceholderText("Например: сыр, томат...")
        self._ingredient_edit.textChanged.connect(self.refresh_catalog)
        side_lay.addWidget(self._ingredient_edit)

        reset_btn = QPushButton("Сбросить фильтры")
        reset_btn.clicked.connect(self.reset_filters)
        side_lay.addWidget(reset_btn)
        side_lay.addStretch()
        body.addWidget(sidebar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setObjectName("ScrollContent")
        grid_host = QWidget()
        grid_host.setObjectName("ScrollContent")
        self._grid_layout = QGridLayout(grid_host)
        self._grid_layout.setContentsMargins(20, 20, 20, 20)
        self._grid_layout.setSpacing(16)
        self._grid_layout.setAlignment(
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft
        )
        scroll.setWidget(grid_host)
        body.addWidget(scroll, 1)

        root.addLayout(body, 1)

    def _update_user_controls(self) -> None:
        user = self._auth.current_user
        is_guest = user.id is None
        self._role_badge.setText(
            f"{user.display_name} ({user.get_role_name()})"
        )
        self._login_btn.setVisible(is_guest)
        self._logout_btn.setVisible(not is_guest)
        self._profile_btn.setVisible(user.can_edit_profile())
        self._fav_mode_btn.setVisible(user.can_manage_favorites())
        self._fav_mode_btn.setChecked(self._favorites_only)
        self._admin_btn.setVisible(user.can_manage_recipes())

    def reset_filters(self) -> None:
        """Reset all sidebar and search filters to defaults."""
        self._search_edit.clear()
        self._category_list.setCurrentRow(0)
        self._difficulty_combo.setCurrentIndex(0)
        self._rating_combo.setCurrentIndex(0)
        self._time_spin.setValue(0)
        self._ingredient_edit.clear()
        self._favorites_only = False
        self._fav_mode_btn.setChecked(False)
        self.refresh_catalog()

    def _toggle_favorites_mode(self) -> None:
        self._favorites_only = self._fav_mode_btn.isChecked()
        self.refresh_catalog()

    def refresh_catalog(self) -> None:
        """Filter recipes and rebuild the catalog grid of RecipeCards."""
        while self._grid_layout.count():
            item = self._grid_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

        cat_item = self._category_list.currentItem()
        category = cat_item.text() if cat_item else "Все категории"
        max_time = self._time_spin.value() or None
        min_rating = float(self._rating_combo.currentData() or 0.0)

        recipes: List[Recipe] = self._catalog.search_and_filter(
            query=self._search_edit.text(),
            category=category,
            min_rating=min_rating,
            max_cook_time=max_time,
            difficulty=self._difficulty_combo.currentText(),
            ingredient=self._ingredient_edit.text(),
        )

        user = self._auth.current_user
        if self._favorites_only and user.can_manage_favorites():
            fav_ids = {r.id for r in self._favorites.get_user_favorites(user)}
            recipes = [r for r in recipes if r.id in fav_ids]

        if not recipes:
            empty = QLabel("По выбранным параметрам рецепты не найдены.")
            empty.setObjectName("CardMeta")
            self._grid_layout.addWidget(empty, 0, 0)
            self.statusBar().showMessage("Найдено рецептов: 0")
            return

        cols = 3
        for idx, recipe in enumerate(recipes):
            is_fav = self._favorites.is_favorite(user, recipe.id)
            card = RecipeCard(
                recipe=recipe,
                is_favorite=is_fav,
                can_favorite=user.can_manage_favorites(),
                on_open=self._open_recipe_detail,
                on_toggle_favorite=self._on_toggle_favorite,
                base_dir=self._base_dir,
            )
            self._grid_layout.addWidget(card, idx // cols, idx % cols)

        self.statusBar().showMessage(f"Отображено рецептов: {len(recipes)}")

    def _open_recipe_detail(self, recipe_id: int) -> None:
        dlg = RecipeDetailDialog(
            recipe_id=recipe_id,
            catalog_service=self._catalog,
            comment_service=self._comments,
            favorite_service=self._favorites,
            admin_service=self._admin,
            auth_service=self._auth,
            base_dir=self._base_dir,
            parent=self,
        )
        dlg.exec()

    def _on_toggle_favorite(self, recipe_id: int) -> None:
        try:
            self._favorites.toggle_favorite(self._auth.current_user, recipe_id)
        except Exception as exc:
            QMessageBox.warning(self, "Избранное", str(exc))

    def _open_auth(self) -> None:
        dlg = AuthDialog(self._auth, parent=self)
        dlg.exec()

    def _open_profile(self) -> None:
        dlg = ProfileDialog(self._auth, parent=self)
        dlg.exec()

    def _open_admin_panel(self) -> None:
        dlg = AdminPanelDialog(
            catalog_service=self._catalog,
            admin_service=self._admin,
            auth_service=self._auth,
            on_data_changed=self.refresh_catalog,
            parent=self,
        )
        dlg.exec()

    def _do_logout(self) -> None:
        self._auth.logout()
