"""SynapticTransit — Native HiDPI PySide6 (Qt 6) Transit Optimization Studio."""

import os
import sys

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from ui_qt.main_window import MainWindow
from ui_qt.theme import APP_QSS


def main():
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("SynapticTransit")
    app.setStyleSheet(APP_QSS)

    window = MainWindow()
    window.show()
    window.raise_()
    window.activateWindow()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
