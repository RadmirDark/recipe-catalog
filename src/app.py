"""Application composition root wiring repositories, services, and GUI."""
import sys
from pathlib import Path
from typing import Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QApplication

from src.database.seed import seed_database
from src.patterns.observer import EventBus
from src.repositories.sqlite_storage import SQLiteStorage
from src.services.admin_service import AdminService
from src.services.auth_service import AuthService
from src.services.catalog_service import RecipeCatalogService
from src.services.comment_service import CommentService
from src.services.favorite_service import FavoriteService
from src.ui.main_window import MainWindow


class AppContext:
    """Container holding wired services and storage for the application."""

    def __init__(self, db_path: str, base_dir: Path) -> None:
        self.base_dir = base_dir
        self.storage = SQLiteStorage(db_path)
        self.event_bus = EventBus()
        seed_database(
            recipe_reader=self.storage,
            recipe_writer=self.storage,
            user_repo=self.storage,
            comment_repo=self.storage,
            favorite_repo=self.storage,
        )
        self.auth_service = AuthService(self.storage, self.event_bus)
        self.catalog_service = RecipeCatalogService(self.storage)
        self.favorite_service = FavoriteService(
            self.storage, self.storage, self.event_bus
        )
        self.comment_service = CommentService(self.storage, self.event_bus)
        self.admin_service = AdminService(
            recipe_reader=self.storage,
            recipe_writer=self.storage,
            comment_repo=self.storage,
            user_repo=self.storage,
            event_bus=self.event_bus,
        )


def apply_light_theme(app: QApplication, qss_path: Path) -> None:
    """Force a consistent light Fusion palette independent of OS dark mode."""
    app.setStyle("Fusion")
    if hasattr(Qt, "ColorScheme") and hasattr(
        app.styleHints(), "setColorScheme"
    ):
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)

    palette = QPalette()
    color_roles = {
        QPalette.ColorRole.Window: "#FAF8F5",
        QPalette.ColorRole.WindowText: "#262322",
        QPalette.ColorRole.Base: "#FFFFFF",
        QPalette.ColorRole.AlternateBase: "#F5F0E8",
        QPalette.ColorRole.ToolTipBase: "#FFFFFF",
        QPalette.ColorRole.ToolTipText: "#262322",
        QPalette.ColorRole.Text: "#262322",
        QPalette.ColorRole.Button: "#F2EDE4",
        QPalette.ColorRole.ButtonText: "#262322",
        QPalette.ColorRole.BrightText: "#FFFFFF",
        QPalette.ColorRole.Highlight: "#D95D39",
        QPalette.ColorRole.HighlightedText: "#FFFFFF",
        QPalette.ColorRole.PlaceholderText: "#8C857F",
    }
    for role, hex_color in color_roles.items():
        palette.setColor(role, QColor(hex_color))
    app.setPalette(palette)

    if qss_path.exists():
        app.setStyleSheet(qss_path.read_text(encoding="utf-8"))


def build_application(
    db_path: str = "data/recipes.db",
    base_dir: Path = Path(__file__).resolve().parent.parent,
) -> Tuple[AppContext, MainWindow]:
    """Initialize services, load stylesheet, and create MainWindow."""
    ctx = AppContext(db_path=db_path, base_dir=base_dir)
    qss_path = Path(__file__).resolve().parent / "ui" / "styles.qss"
    app = QApplication.instance()
    if app is not None:
        apply_light_theme(app, qss_path)

    window = MainWindow(
        catalog_service=ctx.catalog_service,
        auth_service=ctx.auth_service,
        favorite_service=ctx.favorite_service,
        comment_service=ctx.comment_service,
        admin_service=ctx.admin_service,
        event_bus=ctx.event_bus,
        base_dir=base_dir,
    )
    return ctx, window


def main() -> int:
    """Run the PyQt6 desktop application."""
    app = QApplication(sys.argv)
    base_dir = Path(__file__).resolve().parent.parent
    db_path = str(base_dir / "data" / "recipes.db")
    ctx, window = build_application(db_path=db_path, base_dir=base_dir)
    window.show()
    exit_code = app.exec()
    ctx.storage.close()
    return exit_code
