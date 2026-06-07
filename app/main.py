from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from app.core.services.undo_manager import UndoManager
from app.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Fluent File Organizer")
    undo_manager = UndoManager()
    window = MainWindow(undo_manager=undo_manager)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

