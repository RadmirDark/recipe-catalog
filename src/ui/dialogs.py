"""Dialogs for recipe details, authentication, profile, and admin panel."""
from pathlib import Path
from typing import Callable, List, Optional

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.domain.entities import Recipe
from src.services.admin_service import AdminService
from src.services.auth_service import AuthService
from src.services.catalog_service import RecipeCatalogService
from src.services.comment_service import CommentService
from src.services.favorite_service import FavoriteService
from src.ui.widgets import load_dish_pixmap

CATEGORIES = [
    "Супы",
    "Основные блюда",
    "Завтраки",
    "Салаты",
    "Десерты",
    "Выпечка",
]
DIFFICULTIES = ["Легкая", "Средняя", "Сложная"]


class RecipeDetailDialog(QDialog):
    """Modal window showing full recipe details, reviews, and favorites."""

    def __init__(
        self,
        recipe_id: int,
        catalog_service: RecipeCatalogService,
        comment_service: CommentService,
        favorite_service: FavoriteService,
        admin_service: AdminService,
        auth_service: AuthService,
        base_dir: Optional[Path] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._recipe_id = recipe_id
        self._catalog = catalog_service
        self._comments = comment_service
        self._favorites = favorite_service
        self._admin = admin_service
        self._auth = auth_service
        self._base_dir = base_dir
        self.setWindowTitle("Карточка рецепта")
        self.resize(820, 680)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setObjectName("ScrollContent")
        container = QWidget()
        container.setObjectName("ScrollContent")
        self._body = QVBoxLayout(container)
        self._body.setSpacing(12)
        scroll.setWidget(container)
        root.addWidget(scroll)
        self._refresh_content()

    def _clear_layout(self, layout: QVBoxLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()
            elif item.layout() is not None:
                while item.layout().count():
                    sub = item.layout().takeAt(0)
                    if sub.widget() is not None:
                        sub.widget().setParent(None)
                        sub.widget().deleteLater()

    def _refresh_content(self) -> None:
        self._clear_layout(self._body)
        recipe = self._catalog.get_recipe(self._recipe_id)
        if recipe is None:
            self._body.addWidget(QLabel("Рецепт не найден."))
            return

        user = self._auth.current_user
        self.setWindowTitle(f"Рецепт: {recipe.title}")

        header = QHBoxLayout()
        img_lbl = QLabel()
        img_lbl.setFixedSize(280, 180)
        img_lbl.setPixmap(
            load_dish_pixmap(recipe.image_path, 280, 180, self._base_dir)
        )
        header.addWidget(img_lbl)

        info_col = QVBoxLayout()
        title_lbl = QLabel(recipe.title)
        title_lbl.setStyleSheet("font-size: 20px; font-weight: 700;")
        title_lbl.setWordWrap(True)
        info_col.addWidget(title_lbl)

        meta_lbl = QLabel(
            f"Категория: {recipe.category}   |   "
            f"Время: {recipe.cook_time_minutes} мин   |   "
            f"Сложность: {recipe.difficulty}   |   "
            f"Порций: {recipe.servings}"
        )
        meta_lbl.setObjectName("CardMeta")
        meta_lbl.setWordWrap(True)
        info_col.addWidget(meta_lbl)

        rating_lbl = QLabel(
            f"Рейтинг: ★ {recipe.rating:.1f} "
            f"(отзывов: {recipe.ratings_count})"
        )
        rating_lbl.setObjectName("RatingBadge")
        info_col.addWidget(rating_lbl)

        desc_lbl = QLabel(recipe.description)
        desc_lbl.setWordWrap(True)
        info_col.addWidget(desc_lbl)

        if user.can_manage_favorites():
            is_fav = self._favorites.is_favorite(user, recipe.id)
            fav_text = (
                "♥ Убрать из избранного"
                if is_fav
                else "♡ Добавить в избранное"
            )
            fav_btn = QPushButton(fav_text)
            fav_btn.setObjectName("FavButton")
            fav_btn.clicked.connect(self._on_toggle_favorite)
            info_col.addWidget(fav_btn)

        info_col.addStretch()
        header.addLayout(info_col, 1)
        self._body.addLayout(header)

        columns = QHBoxLayout()
        ing_card = QFrame()
        ing_card.setObjectName("SectionCard")
        ing_lay = QVBoxLayout(ing_card)
        ing_hdr = QLabel("Ингредиенты")
        ing_hdr.setObjectName("SectionHeader")
        ing_lay.addWidget(ing_hdr)
        for item in recipe.ingredients:
            lbl = QLabel(f"• {item}")
            lbl.setWordWrap(True)
            ing_lay.addWidget(lbl)
        ing_lay.addStretch()
        columns.addWidget(ing_card, 1)

        steps_card = QFrame()
        steps_card.setObjectName("SectionCard")
        steps_lay = QVBoxLayout(steps_card)
        steps_hdr = QLabel("Пошаговое приготовление")
        steps_hdr.setObjectName("SectionHeader")
        steps_lay.addWidget(steps_hdr)
        for idx, step in enumerate(recipe.steps, start=1):
            lbl = QLabel(f"{idx}. {step}")
            lbl.setWordWrap(True)
            steps_lay.addWidget(lbl)
        steps_lay.addStretch()
        columns.addWidget(steps_card, 2)
        self._body.addLayout(columns)

        comments_hdr = QLabel("Комментарии и оценки")
        comments_hdr.setObjectName("SectionHeader")
        self._body.addWidget(comments_hdr)

        if user.can_comment():
            form_card = QFrame()
            form_card.setObjectName("SectionCard")
            form_lay = QVBoxLayout(form_card)
            top_row = QHBoxLayout()
            top_row.addWidget(QLabel("Ваша оценка:"))
            self._rating_box = QComboBox()
            for star in (5, 4, 3, 2, 1):
                self._rating_box.addItem(f"{'★' * star} ({star})", star)
            top_row.addWidget(self._rating_box)
            top_row.addStretch()
            form_lay.addLayout(top_row)

            self._comment_input = QTextEdit()
            self._comment_input.setFixedHeight(68)
            self._comment_input.setPlaceholderText(
                "Поделитесь впечатлением о рецепте..."
            )
            form_lay.addWidget(self._comment_input)

            send_btn = QPushButton("Отправить отзыв")
            send_btn.setObjectName("PrimaryButton")
            send_btn.clicked.connect(self._on_submit_comment)
            form_lay.addWidget(send_btn)
            self._body.addWidget(form_card)
        else:
            hint = QLabel(
                "Войдите в систему, чтобы оставлять отзывы и оценки."
            )
            hint.setObjectName("CardMeta")
            self._body.addWidget(hint)

        comments = self._comments.get_recipe_comments(recipe.id)
        if not comments:
            empty_lbl = QLabel("Пока нет отзывов. Будьте первым!")
            empty_lbl.setObjectName("CardMeta")
            self._body.addWidget(empty_lbl)
        for comment in comments:
            c_card = QFrame()
            c_card.setObjectName("SectionCard")
            c_lay = QVBoxLayout(c_card)
            c_top = QHBoxLayout()
            author_lbl = QLabel(
                f"{comment.author_name}  •  {'★' * comment.rating}"
            )
            author_lbl.setStyleSheet("font-weight: 700;")
            c_top.addWidget(author_lbl)
            c_top.addStretch()
            date_lbl = QLabel(comment.created_at)
            date_lbl.setObjectName("CardMeta")
            c_top.addWidget(date_lbl)
            if user.can_moderate():
                del_btn = QPushButton("Удалить")
                del_btn.setObjectName("DangerButton")
                del_btn.clicked.connect(
                    lambda _, cid=comment.id: self._on_delete_comment(cid)
                )
                c_top.addWidget(del_btn)
            c_lay.addLayout(c_top)
            txt_lbl = QLabel(comment.text)
            txt_lbl.setWordWrap(True)
            c_lay.addWidget(txt_lbl)
            self._body.addWidget(c_card)

    def _on_toggle_favorite(self) -> None:
        try:
            self._favorites.toggle_favorite(
                self._auth.current_user, self._recipe_id
            )
            self._refresh_content()
        except Exception as exc:
            QMessageBox.warning(self, "Ошибка", str(exc))

    def _on_submit_comment(self) -> None:
        text = self._comment_input.toPlainText()
        rating = int(self._rating_box.currentData())
        try:
            self._comments.add_comment(
                self._auth.current_user, self._recipe_id, text, rating
            )
            self._refresh_content()
        except Exception as exc:
            QMessageBox.warning(self, "Проверка данных", str(exc))

    def _on_delete_comment(self, comment_id: int) -> None:
        try:
            self._admin.delete_comment(self._auth.current_user, comment_id)
            self._refresh_content()
        except Exception as exc:
            QMessageBox.warning(self, "Ошибка", str(exc))


class AuthDialog(QDialog):
    """Authentication dialog with Login, Registration, and Recovery tabs."""

    def __init__(
        self,
        auth_service: AuthService,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._auth = auth_service
        self.setWindowTitle("Авторизация и регистрация")
        self.resize(440, 390)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        self._tabs = QTabWidget()
        layout.addWidget(self._tabs)

        self._tabs.addTab(self._build_login_tab(), "Вход")
        self._tabs.addTab(self._build_register_tab(), "Регистрация")
        self._tabs.addTab(self._build_recovery_tab(), "Сброс пароля")

    def _build_login_tab(self) -> QWidget:
        tab = QWidget()
        tab.setObjectName("TabPage")
        lay = QVBoxLayout(tab)
        form = QFormLayout()
        self._login_user = QLineEdit()
        self._login_user.setPlaceholderText("admin или chef_anna")
        self._login_pass = QLineEdit()
        self._login_pass.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Логин:", self._login_user)
        form.addRow("Пароль:", self._login_pass)
        lay.addLayout(form)

        hint = QLabel(
            "Демо: admin / admin123  или  chef_anna / user123"
        )
        hint.setObjectName("CardMeta")
        lay.addWidget(hint)

        btn = QPushButton("Войти")
        btn.setObjectName("PrimaryButton")
        btn.clicked.connect(self._do_login)
        lay.addWidget(btn)
        lay.addStretch()
        return tab

    def _build_register_tab(self) -> QWidget:
        tab = QWidget()
        tab.setObjectName("TabPage")
        lay = QVBoxLayout(tab)
        form = QFormLayout()
        self._reg_user = QLineEdit()
        self._reg_name = QLineEdit()
        self._reg_email = QLineEdit()
        self._reg_pass = QLineEdit()
        self._reg_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self._reg_question = QLineEdit()
        self._reg_question.setPlaceholderText("Например: Любимый десерт?")
        self._reg_answer = QLineEdit()
        form.addRow("Логин:", self._reg_user)
        form.addRow("Имя:", self._reg_name)
        form.addRow("Email:", self._reg_email)
        form.addRow("Пароль:", self._reg_pass)
        form.addRow("Секретный вопрос:", self._reg_question)
        form.addRow("Ответ:", self._reg_answer)
        lay.addLayout(form)

        btn = QPushButton("Зарегистрироваться")
        btn.setObjectName("PrimaryButton")
        btn.clicked.connect(self._do_register)
        lay.addWidget(btn)
        return tab

    def _build_recovery_tab(self) -> QWidget:
        tab = QWidget()
        tab.setObjectName("TabPage")
        lay = QVBoxLayout(tab)
        form = QFormLayout()
        self._rec_user = QLineEdit()
        self._rec_question_lbl = QLabel("Нажмите «Найти вопрос»")
        self._rec_question_lbl.setObjectName("CardMeta")
        self._rec_answer = QLineEdit()
        self._rec_new_pass = QLineEdit()
        self._rec_new_pass.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Логин:", self._rec_user)
        form.addRow("Вопрос:", self._rec_question_lbl)
        form.addRow("Ответ:", self._rec_answer)
        form.addRow("Новый пароль:", self._rec_new_pass)
        lay.addLayout(form)

        find_btn = QPushButton("Найти вопрос")
        find_btn.clicked.connect(self._do_fetch_question)
        lay.addWidget(find_btn)

        reset_btn = QPushButton("Обновить пароль")
        reset_btn.setObjectName("PrimaryButton")
        reset_btn.clicked.connect(self._do_recover)
        lay.addWidget(reset_btn)
        lay.addStretch()
        return tab

    def _do_login(self) -> None:
        try:
            self._auth.login(
                self._login_user.text(), self._login_pass.text()
            )
            self.accept()
        except Exception as exc:
            QMessageBox.warning(self, "Ошибка входа", str(exc))

    def _do_register(self) -> None:
        try:
            self._auth.register(
                self._reg_user.text(),
                self._reg_name.text(),
                self._reg_email.text(),
                self._reg_pass.text(),
                self._reg_question.text(),
                self._reg_answer.text(),
            )
            self.accept()
        except Exception as exc:
            QMessageBox.warning(self, "Ошибка регистрации", str(exc))

    def _do_fetch_question(self) -> None:
        try:
            q = self._auth.get_security_question(self._rec_user.text())
            self._rec_question_lbl.setText(q)
        except Exception as exc:
            QMessageBox.warning(self, "Поиск аккаунта", str(exc))

    def _do_recover(self) -> None:
        try:
            self._auth.recover_password(
                self._rec_user.text(),
                self._rec_answer.text(),
                self._rec_new_pass.text(),
            )
            QMessageBox.information(
                self,
                "Готово",
                "Пароль успешно обновлён. Теперь выполните вход.",
            )
            self._tabs.setCurrentIndex(0)
        except Exception as exc:
            QMessageBox.warning(self, "Сброс пароля", str(exc))


class ProfileDialog(QDialog):
    """Profile editor dialog for authenticated users."""

    def __init__(
        self,
        auth_service: AuthService,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._auth = auth_service
        self.setWindowTitle("Профиль пользователя")
        self.resize(430, 340)
        self._build_ui()

    def _build_ui(self) -> None:
        record = self._auth.get_current_record()
        lay = QVBoxLayout(self)
        if record is None:
            lay.addWidget(QLabel("Профиль недоступен для гостя."))
            return

        role_lbl = QLabel(
            f"Логин: {record.username}   |   "
            f"Роль: {self._auth.current_user.get_role_name()}"
        )
        role_lbl.setObjectName("RoleBadge")
        lay.addWidget(role_lbl)

        form = QFormLayout()
        self._name_edit = QLineEdit(record.display_name)
        self._email_edit = QLineEdit(record.email)
        self._bio_edit = QTextEdit(record.bio)
        self._bio_edit.setFixedHeight(75)
        self._pass_edit = QLineEdit()
        self._pass_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self._pass_edit.setPlaceholderText("Оставьте пустым, если не меняете")

        form.addRow("Имя:", self._name_edit)
        form.addRow("Email:", self._email_edit)
        form.addRow("О себе:", self._bio_edit)
        form.addRow("Новый пароль:", self._pass_edit)
        lay.addLayout(form)

        save_btn = QPushButton("Сохранить изменения")
        save_btn.setObjectName("PrimaryButton")
        save_btn.clicked.connect(self._save)
        lay.addWidget(save_btn)

    def _save(self) -> None:
        try:
            self._auth.update_profile(
                self._name_edit.text(),
                self._email_edit.text(),
                self._bio_edit.toPlainText(),
                self._pass_edit.text(),
            )
            self.accept()
        except Exception as exc:
            QMessageBox.warning(self, "Ошибка сохранения", str(exc))


class RecipeEditorDialog(QDialog):
    """Dialog for creating or editing a recipe (Admin CRUD)."""

    def __init__(
        self,
        admin_service: AdminService,
        auth_service: AuthService,
        recipe: Optional[Recipe] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._admin = admin_service
        self._auth = auth_service
        self._recipe = recipe
        self.setWindowTitle(
            "Редактирование рецепта" if recipe else "Новый рецепт"
        )
        self.resize(540, 560)
        self._build_ui()

    def _build_ui(self) -> None:
        lay = QVBoxLayout(self)
        form = QFormLayout()

        self._title = QLineEdit(self._recipe.title if self._recipe else "")
        self._category = QComboBox()
        self._category.addItems(CATEGORIES)
        if self._recipe and self._recipe.category in CATEGORIES:
            self._category.setCurrentText(self._recipe.category)

        self._difficulty = QComboBox()
        self._difficulty.addItems(DIFFICULTIES)
        if self._recipe and self._recipe.difficulty in DIFFICULTIES:
            self._difficulty.setCurrentText(self._recipe.difficulty)

        self._cook_time = QSpinBox()
        self._cook_time.setRange(1, 600)
        self._cook_time.setValue(
            self._recipe.cook_time_minutes if self._recipe else 30
        )

        self._servings = QSpinBox()
        self._servings.setRange(1, 30)
        self._servings.setValue(self._recipe.servings if self._recipe else 4)

        img_row = QHBoxLayout()
        self._image_edit = QLineEdit(
            self._recipe.image_path if self._recipe else ""
        )
        pick_btn = QPushButton("Выбрать...")
        pick_btn.clicked.connect(self._pick_image)
        img_row.addWidget(self._image_edit, 1)
        img_row.addWidget(pick_btn)

        self._desc = QTextEdit(
            self._recipe.description if self._recipe else ""
        )
        self._desc.setFixedHeight(60)

        self._ingredients = QTextEdit(
            "\n".join(self._recipe.ingredients) if self._recipe else ""
        )
        self._ingredients.setPlaceholderText(
            "Каждый ингредиент с новой строки"
        )
        self._ingredients.setFixedHeight(105)

        self._steps = QTextEdit(
            "\n".join(self._recipe.steps) if self._recipe else ""
        )
        self._steps.setPlaceholderText("Каждый шаг с новой строки")
        self._steps.setFixedHeight(120)

        form.addRow("Название:", self._title)
        form.addRow("Категория:", self._category)
        form.addRow("Сложность:", self._difficulty)
        form.addRow("Время (мин):", self._cook_time)
        form.addRow("Порций:", self._servings)
        form.addRow("Изображение:", img_row)
        form.addRow("Описание:", self._desc)
        form.addRow("Ингредиенты:", self._ingredients)
        form.addRow("Шаги:", self._steps)
        lay.addLayout(form)

        save_btn = QPushButton("Сохранить рецепт")
        save_btn.setObjectName("PrimaryButton")
        save_btn.clicked.connect(self._save)
        lay.addWidget(save_btn)

    def _pick_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Выберите изображение", "", "Images (*.png *.jpg *.jpeg)"
        )
        if path:
            self._image_edit.setText(path)

    def _save(self) -> None:
        ingredients = self._ingredients.toPlainText().splitlines()
        steps = self._steps.toPlainText().splitlines()
        try:
            if self._recipe is None:
                self._admin.create_recipe(
                    actor=self._auth.current_user,
                    title=self._title.text(),
                    category=self._category.currentText(),
                    description=self._desc.toPlainText(),
                    ingredients=ingredients,
                    steps=steps,
                    cook_time_minutes=self._cook_time.value(),
                    difficulty=self._difficulty.currentText(),
                    servings=self._servings.value(),
                    image_path=self._image_edit.text(),
                )
            else:
                self._admin.update_recipe(
                    actor=self._auth.current_user,
                    recipe_id=self._recipe.id,
                    title=self._title.text(),
                    category=self._category.currentText(),
                    description=self._desc.toPlainText(),
                    ingredients=ingredients,
                    steps=steps,
                    cook_time_minutes=self._cook_time.value(),
                    difficulty=self._difficulty.currentText(),
                    servings=self._servings.value(),
                    image_path=self._image_edit.text(),
                )
            self.accept()
        except Exception as exc:
            QMessageBox.warning(self, "Ошибка валидации", str(exc))


class AdminPanelDialog(QDialog):
    """Administration dashboard for Recipe CRUD and Moderation."""

    def __init__(
        self,
        catalog_service: RecipeCatalogService,
        admin_service: AdminService,
        auth_service: AuthService,
        on_data_changed: Optional[Callable[[], None]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._catalog = catalog_service
        self._admin = admin_service
        self._auth = auth_service
        self._on_data_changed = on_data_changed
        self.setWindowTitle("Панель администратора")
        self.resize(840, 560)
        self._build_ui()
        self.reload_all()

    def _build_ui(self) -> None:
        lay = QVBoxLayout(self)
        tabs = QTabWidget()
        lay.addWidget(tabs)

        rec_tab = QWidget()
        rec_tab.setObjectName("TabPage")
        rec_lay = QVBoxLayout(rec_tab)
        btn_row = QHBoxLayout()
        add_btn = QPushButton("+ Добавить рецепт")
        add_btn.setObjectName("PrimaryButton")
        add_btn.clicked.connect(self._add_recipe)
        edit_btn = QPushButton("Редактировать")
        edit_btn.clicked.connect(self._edit_recipe)
        del_btn = QPushButton("Удалить")
        del_btn.setObjectName("DangerButton")
        del_btn.clicked.connect(self._delete_recipe)
        btn_row.addWidget(add_btn)
        btn_row.addWidget(edit_btn)
        btn_row.addWidget(del_btn)
        btn_row.addStretch()
        rec_lay.addLayout(btn_row)

        self._recipe_table = QTableWidget(0, 5)
        self._recipe_table.setHorizontalHeaderLabels(
            ["ID", "Название", "Категория", "Время", "Рейтинг"]
        )
        self._recipe_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self._recipe_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        rec_lay.addWidget(self._recipe_table)
        tabs.addTab(rec_tab, "Рецепты (CRUD)")

        com_tab = QWidget()
        com_tab.setObjectName("TabPage")
        com_lay = QVBoxLayout(com_tab)
        del_c_btn = QPushButton("Удалить выбранный комментарий")
        del_c_btn.setObjectName("DangerButton")
        del_c_btn.clicked.connect(self._delete_comment)
        com_lay.addWidget(del_c_btn)
        self._comment_table = QTableWidget(0, 5)
        self._comment_table.setHorizontalHeaderLabels(
            ["ID", "Рецепт ID", "Автор", "Оценка", "Текст"]
        )
        self._comment_table.horizontalHeader().setSectionResizeMode(
            4, QHeaderView.ResizeMode.Stretch
        )
        self._comment_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        com_lay.addWidget(self._comment_table)
        tabs.addTab(com_tab, "Модерация комментариев")

        usr_tab = QWidget()
        usr_tab.setObjectName("TabPage")
        usr_lay = QVBoxLayout(usr_tab)
        blk_btn = QPushButton("Заблокировать / Разблокировать")
        blk_btn.setObjectName("PrimaryButton")
        blk_btn.clicked.connect(self._toggle_block)
        usr_lay.addWidget(blk_btn)
        self._user_table = QTableWidget(0, 5)
        self._user_table.setHorizontalHeaderLabels(
            ["ID", "Логин", "Имя", "Роль", "Статус"]
        )
        self._user_table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.Stretch
        )
        self._user_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        usr_lay.addWidget(self._user_table)
        tabs.addTab(usr_tab, "Пользователи")

    def reload_all(self) -> None:
        """Reload recipes, comments, and users tables."""
        recipes: List[Recipe] = self._catalog.view_catalog()
        self._recipe_table.setRowCount(len(recipes))
        for row, rec in enumerate(recipes):
            self._recipe_table.setItem(row, 0, QTableWidgetItem(str(rec.id)))
            self._recipe_table.setItem(row, 1, QTableWidgetItem(rec.title))
            self._recipe_table.setItem(
                row, 2, QTableWidgetItem(rec.category)
            )
            self._recipe_table.setItem(
                row, 3, QTableWidgetItem(f"{rec.cook_time_minutes} мин")
            )
            self._recipe_table.setItem(
                row, 4, QTableWidgetItem(f"{rec.rating:.1f}")
            )

        comments = self._admin.list_all_comments(self._auth.current_user)
        self._comment_table.setRowCount(len(comments))
        for row, com in enumerate(comments):
            self._comment_table.setItem(row, 0, QTableWidgetItem(str(com.id)))
            self._comment_table.setItem(
                row, 1, QTableWidgetItem(str(com.recipe_id))
            )
            self._comment_table.setItem(
                row, 2, QTableWidgetItem(com.author_name)
            )
            self._comment_table.setItem(
                row, 3, QTableWidgetItem(str(com.rating))
            )
            self._comment_table.setItem(row, 4, QTableWidgetItem(com.text))

        users = self._admin.list_users(self._auth.current_user)
        self._user_table.setRowCount(len(users))
        for row, usr in enumerate(users):
            status = "Заблокирован" if usr.is_blocked else "Активен"
            self._user_table.setItem(row, 0, QTableWidgetItem(str(usr.id)))
            self._user_table.setItem(row, 1, QTableWidgetItem(usr.username))
            self._user_table.setItem(
                row, 2, QTableWidgetItem(usr.display_name)
            )
            self._user_table.setItem(row, 3, QTableWidgetItem(usr.role))
            self._user_table.setItem(row, 4, QTableWidgetItem(status))

    def _selected_id(self, table: QTableWidget) -> Optional[int]:
        row = table.currentRow()
        if row < 0:
            return None
        item = table.item(row, 0)
        return int(item.text()) if item is not None else None

    def _add_recipe(self) -> None:
        dlg = RecipeEditorDialog(self._admin, self._auth, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.reload_all()
            if self._on_data_changed:
                self._on_data_changed()

    def _edit_recipe(self) -> None:
        rid = self._selected_id(self._recipe_table)
        if rid is None:
            return
        recipe = self._catalog.get_recipe(rid)
        if recipe is None:
            return
        dlg = RecipeEditorDialog(
            self._admin, self._auth, recipe=recipe, parent=self
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.reload_all()
            if self._on_data_changed:
                self._on_data_changed()

    def _delete_recipe(self) -> None:
        rid = self._selected_id(self._recipe_table)
        if rid is None:
            return
        try:
            self._admin.delete_recipe(self._auth.current_user, rid)
            self.reload_all()
            if self._on_data_changed:
                self._on_data_changed()
        except Exception as exc:
            QMessageBox.warning(self, "Ошибка", str(exc))

    def _delete_comment(self) -> None:
        cid = self._selected_id(self._comment_table)
        if cid is None:
            return
        try:
            self._admin.delete_comment(self._auth.current_user, cid)
            self.reload_all()
            if self._on_data_changed:
                self._on_data_changed()
        except Exception as exc:
            QMessageBox.warning(self, "Ошибка", str(exc))

    def _toggle_block(self) -> None:
        uid = self._selected_id(self._user_table)
        if uid is None:
            return
        row = self._user_table.currentRow()
        currently_blocked = (
            self._user_table.item(row, 4).text() == "Заблокирован"
        )
        try:
            self._admin.set_user_blocked(
                self._auth.current_user, uid, not currently_blocked
            )
            self.reload_all()
        except Exception as exc:
            QMessageBox.warning(self, "Модерация", str(exc))
