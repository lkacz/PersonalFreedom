"""Resolve and render the entity portraits shared by collection and reward views."""

from pathlib import Path

from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtSvgWidgets import QSvgWidget

from app_utils import get_resource_path

from .entity import Entity


ENTITY_ICONS_PATH = get_resource_path("icons", "entities")


def resolve_entity_svg_path(entity: Entity, is_exceptional: bool = False) -> str | None:
    """Find bundled artwork by stable entity ID, allowing the display name to change."""
    root = ENTITY_ICONS_PATH
    name = entity.name.lower().replace(" ", "_").replace("-", "_").replace("'", "")
    if is_exceptional:
        exceptional = root / "exceptional"
        for variant in (f"{entity.id}_{name}_exceptional.svg", f"{entity.id}_exceptional.svg"):
            path = exceptional / variant
            if path.is_file():
                return str(path)
        for path in sorted(exceptional.glob(f"{entity.id}_*_exceptional.svg")):
            if path.is_file():
                return str(path)

    custom_path = getattr(entity, "icon_path", "")
    if custom_path:
        custom = Path(custom_path)
        if custom.suffix.lower() == ".svg":
            for path in (get_resource_path(custom), custom):
                if path.is_file():
                    return str(path.resolve())

    for candidate in (root / f"{entity.id}_{name}.svg", root / f"{entity.id}.svg"):
        if candidate.is_file():
            return str(candidate)
    for path in sorted(root.glob(f"{entity.id}_*.svg")):
        if path.is_file() and not path.stem.endswith("_exceptional"):
            return str(path)
    return None


def render_svg_pixmap(renderer: QSvgRenderer, size: tuple[int, int], device_pixel_ratio: float) -> QtGui.QPixmap:
    """Paint a transparent, aspect-correct portrait at the display's physical resolution."""
    width, height = (round(dimension * device_pixel_ratio) for dimension in size)
    pixmap = QtGui.QPixmap(width, height)
    pixmap.fill(QtCore.Qt.transparent)
    renderer.setAspectRatioMode(QtCore.Qt.KeepAspectRatio)
    painter = QtGui.QPainter(pixmap)
    try:
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        renderer.render(painter, QtCore.QRectF(0, 0, width, height))
    finally:
        painter.end()
    pixmap.setDevicePixelRatio(device_pixel_ratio)
    return pixmap


def load_entity_pixmap(entity: Entity, is_exceptional: bool, size: int, device_pixel_ratio: float) -> QtGui.QPixmap | None:
    svg_path = resolve_entity_svg_path(entity, is_exceptional)
    if not svg_path:
        return None
    renderer = QSvgRenderer(svg_path)
    if not renderer.isValid():
        return None
    return render_svg_pixmap(renderer, (size, size), device_pixel_ratio)


def static_svg_portrait(
    svg_path: str | None, size: int, parent: QtWidgets.QWidget, placeholder: str = "✨",
) -> QtWidgets.QWidget:
    """Return a native Qt portrait or a visible placeholder for missing artwork."""
    if svg_path:
        portrait = QSvgWidget(svg_path, parent)
        renderer = portrait.renderer()
        if renderer.isValid():
            renderer.setAspectRatioMode(QtCore.Qt.KeepAspectRatio)
            portrait.setFixedSize(size, size)
            portrait.setStyleSheet("border: none; background: transparent;")
            return portrait
        portrait.deleteLater()

    label = QtWidgets.QLabel(placeholder, parent)
    label.setAlignment(QtCore.Qt.AlignCenter)
    label.setFixedSize(size, size)
    label.setStyleSheet(f"font-size: {size // 2}px; border: none; background: transparent;")
    return label
