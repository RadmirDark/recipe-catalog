"""Offscreen GUI smoke tests for PyQt6 windows and dialogs."""
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PyQt6.QtGui import QPalette  # noqa: E402
from PyQt6.QtWidgets import QApplication, QWidget  # noqa: E402

from src.app import build_application  # noqa: E402
from src.ui.dialogs import (  # noqa: E402
    AdminPanelDialog,
    AuthDialog,
    RecipeDetailDialog,
    RecipeEditorDialog,
)


@pytest.fixture(scope="session")
def qapp():
    """Provide a single QApplication instance for all GUI tests."""
    app = QApplication.instance()
    return app if app is not None else QApplication([])


def test_gui_windows_instantiate_and_filter(qapp):
    base_dir = Path(__file__).resolve().parent.parent
    ctx, window = build_application(db_path=":memory:", base_dir=base_dir)

    assert (
        qapp.palette().color(QPalette.ColorRole.Window).name().lower()
        == "#faf8f5"
    )

    assert window._grid_layout.count() == 12
    window._search_edit.setText("Борщ")
    assert window._grid_layout.count() == 1
    window.reset_filters()
    assert window._grid_layout.count() == 12

    ctx.auth_service.login("admin", "admin123")
    detail = RecipeDetailDialog(
        1,
        ctx.catalog_service,
        ctx.comment_service,
        ctx.favorite_service,
        ctx.admin_service,
        ctx.auth_service,
        base_dir=base_dir,
    )
    assert "Борщ" in detail.windowTitle()
    assert detail.findChild(QWidget, "ScrollContent") is not None

    auth_dlg = AuthDialog(ctx.auth_service)
    assert auth_dlg._tabs.count() == 3

    admin_dlg = AdminPanelDialog(
        ctx.catalog_service, ctx.admin_service, ctx.auth_service
    )
    assert admin_dlg._recipe_table.rowCount() == 12

    editor = RecipeEditorDialog(ctx.admin_service, ctx.auth_service)
    assert editor.windowTitle() == "Новый рецепт"

    detail.close()
    auth_dlg.close()
    admin_dlg.close()
    editor.close()
    window.close()
    qapp.processEvents()
    ctx.storage.close()
