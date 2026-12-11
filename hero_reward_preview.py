"""Layered hero preview for equipment rewards."""

from dataclasses import dataclass
from math import cos, sin, tau

from PySide6 import QtCore, QtGui, QtWidgets

from gamification import ITEM_RARITIES, get_slot_display_name
from hero_svg_system import (
    GEAR_SLOT_ORDER,
    HERO_CANVAS_HEIGHT,
    HERO_CANVAS_WIDTH,
    HeroLayer,
    build_hero_layer_plan,
    load_hero_manifest,
    render_hero_svg_layer,
)


@dataclass(frozen=True)
class _LayerImage:
    pixmap: QtGui.QPixmap
    center: QtCore.QPointF


@dataclass(frozen=True)
class _PreviewLayer:
    current: _LayerImage | None
    previous: _LayerImage | None = None
    start_ms: int | None = None
    accent: QtGui.QColor | None = None


class HeroRewardPreview(QtWidgets.QWidget):
    """Show the current loadout and animate just the layers that have changed."""

    def __init__(
        self, story: str, before: dict, after: dict, parent: QtWidgets.QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("heroRewardPreview")
        self.setAccessibleName("Your hero")
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        self.setMinimumHeight(232)
        self._story = story
        self._manifest = load_hero_manifest(story)
        self._layers: list[_PreviewLayer] = []
        self._elapsed_ms = 0
        self._pending = False
        self._arrival_easing = QtCore.QEasingCurve(QtCore.QEasingCurve.OutCubic)
        self._animation = QtCore.QVariantAnimation(self)
        self._animation.valueChanged.connect(self._set_elapsed)
        self.set_loadout(before, after)

    def set_loadout(self, before: dict, after: dict) -> None:
        """Replace the preview with snapshots taken around an equipment change."""
        self._animation.stop()
        self._layers.clear()
        is_changed = before != after
        old_plan = build_hero_layer_plan(self._story, before, manifest=self._manifest) if is_changed else []
        new_plan = build_hero_layer_plan(self._story, after, manifest=self._manifest)
        old_layers = {layer.slot: layer for layer in old_plan}
        new_layers = {layer.slot: layer for layer in new_plan}
        slot_order = self._manifest.get("gear", {}).get("slot_order", GEAR_SLOT_ORDER)
        change_count = 0
        for slot in (None, *slot_order):
            old_layer = old_layers.get(slot)
            new_layer = new_layers.get(slot)
            current = self._rasterize(new_layer)
            if slot is not None and before.get(slot) != after.get(slot):
                previous = current if old_layer == new_layer else self._rasterize(old_layer)
                if current is not None or previous is not None:
                    rarity = str((after.get(slot) or before.get(slot) or {}).get("rarity", "Common")).title()
                    color = ITEM_RARITIES.get(rarity, ITEM_RARITIES["Common"])["color"]
                    self._layers.append(
                        _PreviewLayer(current, previous, 100 * change_count, QtGui.QColor(color))
                    )
                    change_count += 1
            elif current is not None:
                self._layers.append(_PreviewLayer(current))

        outfit = [
            f"{get_slot_display_name(slot, self._story)}: {after[slot].get('name') or slot}"
            for slot in slot_order
            if after.get(slot)
        ]
        description = "\n".join(outfit) or "No gear equipped"
        self.setToolTip(description)
        self.setAccessibleDescription(description)
        self._pending = bool(change_count)
        self._elapsed_ms = 0
        if self._pending:
            duration = 1080 + 100 * (change_count - 1)
            self._animation.setStartValue(0)
            self._animation.setEndValue(duration)
            self._animation.setDuration(duration)
            if self.isVisible():
                self._start_animation()
        self.update()

    def _rasterize(self, layer: HeroLayer | None) -> _LayerImage | None:
        if layer is None:
            return None
        # Render the full slot canvas to keep the same alignment and stacking as the hero view.
        density = 2
        pixmap = QtGui.QPixmap(HERO_CANVAS_WIDTH * density, HERO_CANVAS_HEIGHT * density)
        pixmap.setDevicePixelRatio(density)
        pixmap.fill(QtCore.Qt.transparent)
        target = QtCore.QRectF(0, 0, HERO_CANVAS_WIDTH, HERO_CANVAS_HEIGHT)
        painter = QtGui.QPainter(pixmap)
        try:
            painter.setRenderHint(QtGui.QPainter.Antialiasing)
            rendered = render_hero_svg_layer(painter, layer, target, self._manifest)
        finally:
            painter.end()
        if not rendered:
            return None
        mask_bounds = QtGui.QRegion(pixmap.mask()).boundingRect()
        center = QtCore.QPointF(mask_bounds.center()) / density if not mask_bounds.isEmpty() else target.center()
        return _LayerImage(pixmap, center)

    def showEvent(self, event: QtGui.QShowEvent) -> None:
        super().showEvent(event)
        if self._pending:
            self._start_animation()

    def hideEvent(self, event: QtGui.QHideEvent) -> None:
        if self._animation.state() == QtCore.QAbstractAnimation.Running:
            self._animation.stop()
            self._set_elapsed(self._animation.endValue())
        super().hideEvent(event)

    def _start_animation(self) -> None:
        self._pending = False
        self._animation.start()

    def _set_elapsed(self, value: int) -> None:
        self._elapsed_ms = value
        self.update()

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:
        painter = QtGui.QPainter(self)
        try:
            painter.setRenderHints(QtGui.QPainter.Antialiasing | QtGui.QPainter.SmoothPixmapTransform)
            panel = QtCore.QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
            gradient = QtGui.QRadialGradient(panel.center(), panel.width() * 0.53)
            gradient.setColorAt(0, self.palette().alternateBase().color())
            gradient.setColorAt(1, self.palette().base().color())
            painter.setBrush(gradient)
            painter.setPen(self.palette().mid().color())
            painter.drawRoundedRect(panel, 9, 9)

            if not self._layers:
                painter.setPen(self.palette().windowText().color())
                painter.drawText(panel, QtCore.Qt.AlignCenter, "Hero preview unavailable")
                return

            clip = QtGui.QPainterPath()
            clip.addRoundedRect(panel.adjusted(1, 1, -1, -1), 8, 8)
            painter.setClipPath(clip)
            scale = min((panel.width() - 12) / 250, (panel.height() - 16) / HERO_CANVAS_HEIGHT)
            painter.translate(panel.center())
            painter.scale(scale, scale)
            painter.translate(-HERO_CANVAS_WIDTH / 2, -HERO_CANVAS_HEIGHT / 2)
            for layer in self._layers:
                self._draw_layer(painter, layer)
        finally:
            painter.end()

    def _draw_layer(self, painter: QtGui.QPainter, layer: _PreviewLayer) -> None:
        if layer.start_ms is None:
            if layer.current is not None:
                painter.drawPixmap(0, 0, layer.current.pixmap)
            return

        elapsed = self._elapsed_ms - layer.start_ms
        if layer.previous is not None and elapsed < 410:
            progress = max(0.0, (elapsed - 130) / 280)
            self._draw_moving_layer(painter, layer.previous, progress ** 2, 1 - progress, incoming=False)

        arrival_start = 405 if layer.previous is not None else 145
        if layer.current is not None and elapsed >= arrival_start:
            progress = min(1.0, (elapsed - arrival_start) / 400)
            distance = 1 - self._arrival_easing.valueForProgress(progress)
            if 0 < progress < 1 and layer.accent is not None:
                self._draw_arrival_trail(painter, layer.current.center, layer.accent, distance, progress)
            self._draw_moving_layer(
                painter, layer.current, distance, min(1.0, progress * 4), incoming=True,
            )
            burst_progress = (elapsed - arrival_start - 325) / 280
            if 0 <= burst_progress < 1 and layer.accent is not None:
                self._draw_sparks(painter, layer.current.center, layer.accent, burst_progress)

    @staticmethod
    def _draw_moving_layer(
        painter: QtGui.QPainter, image: _LayerImage, distance: float, opacity: float, *, incoming: bool,
    ) -> None:
        if opacity <= 0:
            return
        if distance == 0:
            painter.drawPixmap(0, 0, image.pixmap)
            return
        side = -1 if image.center.x() < HERO_CANVAS_WIDTH / 2 else 1
        lift = 65 if incoming else 43
        painter.save()
        painter.setOpacity(opacity)
        painter.translate(image.center + QtCore.QPointF(side * 108 * distance, -lift * distance))
        painter.rotate(side * (24 if incoming else 33) * distance)
        painter.scale(1 - distance * 0.24, 1 - distance * 0.24)
        painter.translate(-image.center)
        painter.drawPixmap(0, 0, image.pixmap)
        painter.restore()

    @staticmethod
    def _draw_arrival_trail(
        painter: QtGui.QPainter, center: QtCore.QPointF, accent: QtGui.QColor, distance: float, progress: float,
    ) -> None:
        side = -1 if center.x() < HERO_CANVAS_WIDTH / 2 else 1
        head = center + QtCore.QPointF(side * 108 * distance, -65 * distance)
        tail = head + QtCore.QPointF(side * 46, -26)
        trail = QtGui.QLinearGradient(head, tail)
        color = accent.lighter(155)
        color.setAlphaF(0.65 * sin(progress * tau / 2))
        trail.setColorAt(0, color)
        color.setAlpha(0)
        trail.setColorAt(1, color)
        painter.save()
        painter.setPen(QtGui.QPen(QtGui.QBrush(trail), 2.4, QtCore.Qt.SolidLine, QtCore.Qt.RoundCap))
        painter.drawLine(head, tail)
        painter.restore()

    @staticmethod
    def _draw_sparks(
        painter: QtGui.QPainter, center: QtCore.QPointF, accent: QtGui.QColor, progress: float,
    ) -> None:
        painter.save()
        glow = QtGui.QRadialGradient(center, 24 + 14 * progress)
        glow_color = QtGui.QColor(accent)
        glow_color.setAlphaF(0.42 * (1 - progress))
        glow.setColorAt(0, glow_color)
        glow_color.setAlpha(0)
        glow.setColorAt(1, glow_color)
        painter.setPen(QtCore.Qt.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(center, glow.radius(), glow.radius())

        spark_color = accent.lighter(155)
        spark_color.setAlphaF(0.9 * (1 - progress))
        painter.setBrush(spark_color)
        for index in range(8):
            angle = tau * index / 8 + 0.22
            radius = 8 + (19 + 3 * (index % 2)) * progress
            point = center + QtCore.QPointF(cos(angle) * radius, sin(angle) * radius)
            if index % 2:
                painter.setPen(QtCore.Qt.NoPen)
                painter.drawEllipse(point, 1.45, 1.45)
            else:
                painter.setPen(QtGui.QPen(spark_color, 1.0, QtCore.Qt.SolidLine, QtCore.Qt.RoundCap))
                painter.drawLine(point - QtCore.QPointF(2.4, 0), point + QtCore.QPointF(2.4, 0))
                painter.drawLine(point - QtCore.QPointF(0, 2.4), point + QtCore.QPointF(0, 2.4))
        painter.restore()
