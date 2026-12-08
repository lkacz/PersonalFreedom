"""Application palette definitions and persistent appearance settings."""

from dataclasses import dataclass
from pathlib import Path

from PySide6 import QtCore, QtGui, QtWidgets

from app_utils import get_app_data_dir


@dataclass(frozen=True)
class AppTheme:
    id: str
    name: str
    background: str
    surface: str
    raised: str
    border: str
    text: str
    muted: str
    primary: str
    on_primary: str
    reward: str
    info: str
    success: str
    warning: str
    danger: str


DEFAULT_THEME_ID = "cobalt"
THEMES = {
    "cobalt": AppTheme(
        id="cobalt", name="Cobalt & Amber", background="#111c33", surface="#192a46",
        raised="#233b5d", border="#7288aa", text="#f5f8ff", muted="#bfd0ec",
        primary="#7bb2ff", on_primary="#08182d", reward="#ffca76", info="#a3d8ff",
        success="#84e9bd", warning="#ffda91", danger="#ff9fad",
    ),
    "plum": AppTheme(
        id="plum", name="Plum & Coral", background="#251728", surface="#36243c",
        raised="#503653", border="#a081a3", text="#fff6fc", muted="#e9cae6",
        primary="#ffa898", on_primary="#2a1424", reward="#ffdc8a", info="#c5b7ff",
        success="#99e7bf", warning="#ffdb9c", danger="#ff9fc4",
    ),
    "spruce": AppTheme(
        id="spruce", name="Spruce & Saffron", background="#122b25", surface="#1a3b32",
        raised="#254d42", border="#81a094", text="#f9f8e9", muted="#d0e0cb",
        primary="#bee887", on_primary="#10251e", reward="#ffd17c", info="#98e2e0",
        success="#9cf0c3", warning="#ffe09c", danger="#ffb3a5",
    ),
    "porcelain": AppTheme(
        id="porcelain", name="Porcelain & Ink", background="#f0eadc", surface="#fffaf0",
        raised="#ebe1d0", border="#806c59", text="#282335", muted="#5b5267",
        primary="#394db1", on_primary="#ffffff", reward="#794703", info="#2c4f96",
        success="#22654e", warning="#784b14", danger="#993751",
    ),
}


def _palette(theme: AppTheme) -> QtGui.QPalette:
    palette = QtGui.QPalette()
    role = QtGui.QPalette.ColorRole
    colors = {
        role.Window: theme.background,
        role.WindowText: theme.text,
        role.Base: theme.surface,
        role.AlternateBase: theme.raised,
        role.Text: theme.text,
        role.PlaceholderText: theme.muted,
        role.Button: theme.raised,
        role.ButtonText: theme.text,
        role.ToolTipBase: theme.raised,
        role.ToolTipText: theme.text,
        role.Highlight: theme.primary,
        role.HighlightedText: theme.on_primary,
        role.Link: theme.info,
        role.LinkVisited: theme.reward,
        role.BrightText: theme.text,
        role.Light: theme.muted,
        role.Midlight: theme.border,
        role.Mid: theme.border,
        role.Dark: theme.border,
        role.Shadow: theme.background,
    }
    if hasattr(role, "Accent"):
        colors[role.Accent] = theme.primary
    for key, color in colors.items():
        palette.setColor(key, QtGui.QColor(color))
    for key in (role.WindowText, role.Text, role.ButtonText, role.HighlightedText):
        palette.setColor(QtGui.QPalette.ColorGroup.Disabled, key, QtGui.QColor(theme.muted))
    palette.setColor(QtGui.QPalette.ColorGroup.Disabled, role.Highlight, QtGui.QColor(theme.raised))
    return palette


def _stylesheet(theme: AppTheme) -> str:
    return f"""
        QMainWindow, QDialog, QStatusBar {{
            background: {theme.background};
            color: {theme.text};
        }}
        QToolTip, QMenu {{
            background: {theme.raised};
            color: {theme.text};
            border: 1px solid {theme.border};
        }}
        QMenu::item {{ padding: 5px 16px; }}
        QMenu::item:selected {{
            background: {theme.primary};
            color: {theme.on_primary};
        }}
        QScrollArea {{ border: none; }}
        QTabWidget::pane {{
            border: 1px solid {theme.border};
            border-radius: 6px;
            background: {theme.background};
        }}
        QTabBar::tab {{
            background: {theme.surface};
            color: {theme.muted};
            border: 1px solid {theme.border};
            border-bottom: 2px solid {theme.border};
            border-top-left-radius: 6px;
            border-top-right-radius: 6px;
            padding: 6px 9px;
        }}
        QTabBar::tab:hover {{ background: {theme.raised}; color: {theme.text}; }}
        QTabBar::tab:selected {{
            background: {theme.raised};
            color: {theme.text};
            border-bottom: 2px solid {theme.primary};
        }}
        QGroupBox {{
            background: {theme.surface};
            border: 1px solid {theme.border};
            border-radius: 8px;
            margin-top: 12px;
            padding: 10px 6px 5px;
            font-weight: 600;
        }}
        QGroupBox::title {{
            color: {theme.text};
            subcontrol-origin: margin;
            subcontrol-position: top left;
            left: 10px;
            padding: 0 5px;
        }}
        QPushButton {{
            background: {theme.raised};
            color: {theme.text};
            border: 1px solid {theme.border};
            border-radius: 6px;
            padding: 5px 10px;
        }}
        QPushButton:hover {{ border-color: {theme.primary}; }}
        QPushButton:pressed {{ background: {theme.surface}; }}
        QPushButton[themeRole="primary"], QPushButton:default {{
            background: {theme.primary}; color: {theme.on_primary};
            border: 1px solid {theme.primary}; font-weight: 650;
        }}
        QPushButton[themeRole="primary"]:hover, QPushButton:default:hover {{
            border-color: {theme.text};
        }}
        QPushButton[themeRole="primary"]:pressed, QPushButton:default:pressed {{
            border-color: {theme.on_primary};
        }}
        QPushButton[themeRole="danger"] {{
            background: {theme.danger}; color: {theme.on_primary};
            border: 1px solid {theme.danger}; font-weight: 650;
        }}
        QPushButton:disabled {{
            background: {theme.surface}; color: {theme.muted};
            border-color: {theme.border}; font-weight: 400;
        }}
        QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QAbstractSpinBox,
        QListView, QTreeView, QTableView {{
            background: {theme.surface}; color: {theme.text};
            border: 1px solid {theme.border}; border-radius: 5px;
            selection-background-color: {theme.primary}; selection-color: {theme.on_primary};
        }}
        QLineEdit, QComboBox, QAbstractSpinBox {{ padding: 4px; }}
        QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus,
        QAbstractSpinBox:focus, QPushButton:focus {{ border: 1px solid {theme.primary}; }}
        QPushButton[themeRole="primary"]:focus, QPushButton[themeRole="danger"]:focus,
        QPushButton:default:focus {{ border-color: {theme.on_primary}; }}
        QLineEdit:disabled, QTextEdit:disabled, QComboBox:disabled, QAbstractSpinBox:disabled {{
            color: {theme.muted}; background: {theme.background};
        }}
        QHeaderView::section {{
            background: {theme.raised}; color: {theme.text};
            border: none; border-bottom: 1px solid {theme.border}; padding: 5px;
        }}
        QLabel[themeRole="muted"] {{ color: {theme.muted}; }}
        QLabel[themeRole="info"] {{ color: {theme.info}; }}
        QLabel[themeRole="success"] {{ color: {theme.success}; }}
        QLabel[themeRole="warning"] {{ color: {theme.warning}; }}
        QLabel[themeRole="danger"] {{ color: {theme.danger}; }}
        QLabel[themeRole="reward"] {{ color: {theme.reward}; }}
    """


class ThemeController(QtCore.QObject):
    """Apply and persist one appearance choice for the desktop application."""

    changed = QtCore.Signal()

    def __init__(self, app: QtWidgets.QApplication, settings_path: Path | None = None):
        super().__init__(app)
        self._app = app
        self._settings_path = settings_path if settings_path is not None else get_app_data_dir() / "appearance.ini"
        key = self._open_settings().value("theme", DEFAULT_THEME_ID, type=str)
        self.current = THEMES.get(key, THEMES[DEFAULT_THEME_ID])
        app.setStyle("Fusion")
        self._apply()

    def _apply(self) -> None:
        self._app.setPalette(_palette(self.current))
        # Reapplying QSS also refreshes existing widgets that use palette() brushes.
        self._app.setStyleSheet(_stylesheet(self.current))

    def _open_settings(self) -> QtCore.QSettings:
        return QtCore.QSettings(str(self._settings_path), QtCore.QSettings.Format.IniFormat)

    def select(self, theme_id: str) -> bool:
        theme = THEMES.get(theme_id)
        if theme is None:
            return False
        if theme is self.current:
            return True

        # QSettings retains its first error. Open a fresh instance for each attempt.
        settings = self._open_settings()
        old_value = settings.value("theme")
        settings.setValue("theme", theme.id)
        settings.sync()
        if settings.status() != QtCore.QSettings.Status.NoError:
            if old_value is None:
                settings.remove("theme")
            else:
                settings.setValue("theme", old_value)
            return False

        self.current = theme
        self._apply()
        self.changed.emit()
        return True


def theme_controller(app: QtWidgets.QApplication | None = None) -> ThemeController:
    if app is None:
        app = QtWidgets.QApplication.instance()
    if not isinstance(app, QtWidgets.QApplication):
        raise RuntimeError("The application theme requires a QApplication")

    controller = app.findChild(ThemeController, options=QtCore.Qt.FindChildOption.FindDirectChildrenOnly)
    if controller is None:
        controller = ThemeController(app)
    return controller


def current_theme() -> AppTheme:
    """Return the active palette or the startup default before Qt is configured."""
    app = QtWidgets.QApplication.instance()
    if isinstance(app, QtWidgets.QApplication):
        controller = app.findChild(ThemeController, options=QtCore.Qt.FindChildOption.FindDirectChildrenOnly)
        if controller is not None:
            return controller.current
    return THEMES[DEFAULT_THEME_ID]
