import sys
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QPixmap


def resource_path(filename: str) -> Path:
    base_path = Path(
        getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)
    )
    return base_path / filename


def load_logo_pixmap(size: QSize) -> QPixmap:
    for filename in ("meadotapet-logo.png", "meadotapet.ico", "abrace-ong.png"):
        path = resource_path(filename)
        if path.is_file():
            pixmap = QPixmap(str(path))
            if not pixmap.isNull():
                return pixmap.scaled(
                    size,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
    raise FileNotFoundError("Não foi possível carregar o logotipo do MeAdotaPet.")
