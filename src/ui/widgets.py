"""Reusable UI widgets for the Recipe Catalog."""
from pathlib import Path
from typing import Callable, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.domain.entities import Recipe


def load_dish_pixmap(
    image_path: str, width: int, height: int, base_dir: Optional[Path] = None
) -> QPixmap:
    """Load and scale dish illustration, returning a fallback if missing."""
    root = base_dir or Path.cwd()
    candidate = Path(image_path) if image_path else None
    if candidate is not None and not candidate.is_absolute():
        candidate = root / candidate

    if candidate is not None and candidate.exists():
        pix = QPixmap(str(candidate))
        if not pix.isNull():
            return pix.scaled(
                width,
                height,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )

    fallback = QPixmap(width, height)
    fallback.fill(Qt.GlobalColor.lightGray)
    return fallback


class RecipeCard(QFrame):
    """Card widget displaying a recipe summary in the catalog grid."""

    def __init__(
        self,
        recipe: Recipe,
        is_favorite: bool,
        can_favorite: bool,
        on_open: Callable[[int], None],
        on_toggle_favorite: Callable[[int], None],
        base_dir: Optional[Path] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("RecipeCard")
        self.setFixedWidth(292)
        self._recipe = recipe
        self._on_open = on_open
        self._on_toggle_favorite = on_toggle_favorite
        self._build_ui(is_favorite, can_favorite, base_dir)

    def _build_ui(
        self,
        is_favorite: bool,
        can_favorite: bool,
        base_dir: Optional[Path],
    ) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        img_label = QLabel()
        img_label.setFixedSize(266, 152)
        img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        img_label.setPixmap(
            load_dish_pixmap(self._recipe.image_path, 266, 152, base_dir)
        )
        layout.addWidget(img_label)

        title_label = QLabel(self._recipe.title)
        title_label.setObjectName("CardTitle")
        title_label.setWordWrap(True)
        layout.addWidget(title_label)

        desc_text = self._recipe.description
        if len(desc_text) > 78:
            desc_text = desc_text[:75].rstrip() + "..."
        desc_label = QLabel(desc_text)
        desc_label.setObjectName("CardMeta")
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)

        meta_row = QHBoxLayout()
        time_label = QLabel(
            f"{self._recipe.cook_time_minutes} мин  |  "
            f"{self._recipe.difficulty}"
        )
        time_label.setObjectName("CardMeta")
        meta_row.addWidget(time_label)
        meta_row.addStretch()

        rating_str = (
            f"★ {self._recipe.rating:.1f} ({self._recipe.ratings_count})"
            if self._recipe.ratings_count > 0
            else "★ Новый"
        )
        rating_badge = QLabel(rating_str)
        rating_badge.setObjectName("RatingBadge")
        meta_row.addWidget(rating_badge)
        layout.addLayout(meta_row)

        actions_row = QHBoxLayout()
        open_btn = QPushButton("Открыть рецепт")
        open_btn.setObjectName("PrimaryButton")
        open_btn.clicked.connect(lambda: self._on_open(self._recipe.id))
        actions_row.addWidget(open_btn, 1)

        if can_favorite:
            fav_btn = QPushButton("♥ В избр." if is_favorite else "♡")
            fav_btn.setObjectName("FavButton")
            fav_btn.setToolTip("Добавить или убрать из избранного")
            fav_btn.clicked.connect(
                lambda: self._on_toggle_favorite(self._recipe.id)
            )
            actions_row.addWidget(fav_btn)

        layout.addLayout(actions_row)
