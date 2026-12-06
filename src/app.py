"""Application composition root wiring repositories, services, and GUI."""
import sys
from pathlib import Path
from typing import Tuple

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


def build_application(
    db_path: str = "data/recipes.db",
    base_dir: Path = Path(__file__).resolve().parent.parent,
) -> Tuple[AppContext, MainWindow]:
    """Initialize services, load stylesheet, and create MainWindow."""
    ctx = AppContext(db_path=db_path, base_dir=base_dir)
    qss_path = Path(__file__).resolve().parent / "ui" / "styles.qss"
    app = QApplication.instance()
    if app is not None and qss_path.exists():
        app.setStyleSheet(qss_path.read_text(encoding="utf-8"))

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
