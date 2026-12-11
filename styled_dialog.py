"""Styled Dialog Base Class

Provides a consistent, frameless dialog appearance across the app.
Features:
- No system title bar
- Custom styled header with emoji support  
- Rounded corners with a themed border
- Translucent background effect
- Shared application colors
- Draggable by header
"""

from copy import deepcopy

from PySide6 import QtWidgets, QtCore, QtGui
from typing import Optional

# Import for story-themed slot names
try:
    from gamification import get_slot_display_name, get_selected_story
except ImportError:
    # Fallback if gamification not available
    def get_slot_display_name(slot, story_id=None):
        return slot
    def get_selected_story(adhd_buster):
        return "warrior"


# No-Scroll Widgets - Prevents accidental value changes via scroll wheel
class NoScrollComboBox(QtWidgets.QComboBox):
    """A QComboBox that ignores scroll wheel events."""
    def wheelEvent(self, event: QtGui.QWheelEvent) -> None:
        event.ignore()


class DialogScrollArea(QtWidgets.QScrollArea):
    """Use the body layout's size hints instead of QScrollArea's default viewport size."""

    def __init__(self, content: QtWidgets.QWidget):
        super().__init__()
        self.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.setWidgetResizable(True)
        self.setWidget(content)
        self.viewport().setAutoFillBackground(False)
        content.setAutoFillBackground(False)
        policy = self.sizePolicy()
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def sizeHint(self) -> QtCore.QSize:
        return self.widget().sizeHint()

    def heightForWidth(self, width: int) -> int:
        content_layout = self.widget().layout()
        if content_layout.hasHeightForWidth():
            return content_layout.totalHeightForWidth(width)
        return self.sizeHint().height()


class ScrollableDialog(QtWidgets.QDialog):
    """Fit a dialog's layout to the available screen and scroll overflowing content."""

    def __init__(self, parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)
        self._dialog_scroll_area = None
        self._requested_size_limits = None

    def setVisible(self, visible: bool) -> None:
        opening = visible and not self.isVisible() and self.layout() is not None
        screen_rect = None
        if opening:
            if self._dialog_scroll_area is None:
                # Move the existing layout with its widgets into the scroll viewport.
                focused_widget = self.focusWidget()
                content = QtWidgets.QWidget()
                content.setLayout(self.layout())
                self._dialog_scroll_area = DialogScrollArea(content)
                outer_layout = QtWidgets.QVBoxLayout(self)
                outer_layout.setContentsMargins(0, 0, 0, 0)
                outer_layout.addWidget(self._dialog_scroll_area)
                if focused_widget is not None:
                    focused_widget.setFocus()
            if not self.isFullScreen() and not self.isMaximized():
                screen_rect = self._fit_to_screen()
        super().setVisible(visible)
        if screen_rect is not None:
            self._keep_on_screen(screen_rect)

    @QtCore.Slot()
    def grow_to_content(self) -> None:
        """Expand the visible dialog after a result is revealed."""
        if self._dialog_scroll_area is None or not self.isVisible() or self.isFullScreen() or self.isMaximized():
            return
        screen_rect = self._fit_to_screen(preserve_width=True)
        if screen_rect is not None:
            self._keep_on_screen(screen_rect)

    def _keep_on_screen(self, screen_rect: QtCore.QRect) -> None:
        frame = self.frameGeometry()
        x = max(screen_rect.left(), min(frame.left(), screen_rect.right() - frame.width() + 1))
        y = max(screen_rect.top(), min(frame.top(), screen_rect.bottom() - frame.height() + 1))
        if frame.topLeft() != QtCore.QPoint(x, y):
            self.move(x, y)

    def _fit_to_screen(self, *, preserve_width: bool = False) -> Optional[QtCore.QRect]:
        self.ensurePolished()
        parent = self.parentWidget()
        screen = None
        if self.testAttribute(QtCore.Qt.WA_Moved):
            screen = QtGui.QGuiApplication.screenAt(self.frameGeometry().center())
        if screen is None:
            screen = parent.screen() if parent else self.screen()
        if screen is None:
            return None

        # Leave room for window decorations on dialogs with system title bars.
        screen_rect = screen.availableGeometry()
        available = screen_rect.size() - QtCore.QSize(24, 48)
        if available.isEmpty():
            return None

        if self._requested_size_limits is None:
            self._requested_size_limits = self.minimumSize(), self.maximumSize()
        minimum, maximum = self._requested_size_limits

        layout = self.layout()
        content = self._dialog_scroll_area.widget()
        content.layout().activate()
        self._dialog_scroll_area.updateGeometry()
        layout.invalidate()
        layout.activate()
        frame_width = max(0, self.width() - self._dialog_scroll_area.width())
        minimum_width = max(content.minimumSizeHint().width() + frame_width, layout.minimumSize().width())
        width_limit = min(available.width(), max(maximum.width(), minimum_width))
        height_limit = min(available.height(), maximum.height())
        requested = self.size() if self.testAttribute(QtCore.Qt.WA_Resized) else minimum
        hint = layout.sizeHint()
        width = requested.width() if preserve_width else max(requested.width(), minimum.width(), hint.width())
        width = min(width, width_limit)
        content_height = layout.totalHeightForWidth(width) if layout.hasHeightForWidth() else hint.height()
        if content_height > height_limit and not preserve_width:
            scrollbar_width = self._dialog_scroll_area.verticalScrollBar().sizeHint().width()
            width_limit = min(available.width(), max(maximum.width(), minimum_width + scrollbar_width))
            width = min(width_limit, width + scrollbar_width)

        size_limit = QtCore.QSize(width_limit, height_limit)
        self.setMinimumSize(minimum.boundedTo(size_limit))
        self.setMaximumSize(size_limit)
        self.resize(QtCore.QSize(width, max(content_height, requested.height(), minimum.height())).boundedTo(size_limit))
        return screen_rect


class StyledDialog(ScrollableDialog):
    """Base class for all styled dialogs in the app.
    
    Provides a frameless window with a custom header and application colors.
    Subclasses should override _build_content() to add their widgets.
    """
    
    def __init__(
        self, 
        parent: Optional[QtWidgets.QWidget] = None,
        title: str = "Dialog",
        header_icon: str = "",  # Emoji like "🎉" or ""
        min_width: int = 400,
        max_width: int = 600,
        modal: bool = True,
        closable: bool = True,
    ):
        super().__init__(parent)
        
        self._title = title
        self._header_icon = header_icon
        self._closable = closable
        self._drag_pos = None
        
        # Window setup
        self.setWindowFlags(QtCore.Qt.FramelessWindowHint | QtCore.Qt.Dialog)
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground)
        self.setModal(modal)
        self.setMinimumWidth(min_width)
        self.setMaximumWidth(max_width)
        
        # Build UI
        self._setup_styles()
        self._build_ui()
    
    def _setup_styles(self):
        """Set up the dialog stylesheet."""
        self.setStyleSheet("""
            QDialog {
                background: transparent;
            }
            QFrame#dialogFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 palette(alternate-base), stop:1 palette(window));
                border: 1px solid palette(mid);
                border-radius: 16px;
            }
            QFrame#headerFrame {
                background: transparent;
                border: none;
                border-bottom: 1px solid palette(mid);
            }
            QLabel {
                background: transparent;
            }
            QLabel#headerLabel {
                color: palette(link);
                font-size: 16px;
                font-weight: bold;
                padding: 5px;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 palette(button), stop:1 palette(base));
                color: palette(window-text);
                border: 1px solid palette(mid);
                border-radius: 8px;
                padding: 8px 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 palette(alternate-base), stop:1 palette(base));
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 palette(base), stop:1 palette(mid));
            }
            QPushButton:focus {
                border-color: palette(highlight);
            }
            QPushButton#closeButton {
                background: transparent;
                border: 1px solid transparent;
                color: palette(placeholder-text);
                font-size: 18px;
                font-weight: bold;
                padding: 5px 10px;
                min-width: 30px;
            }
            QPushButton#closeButton:hover {
                color: #FF6B6B;
                background: rgba(255, 100, 100, 0.1);
                border-radius: 4px;
            }
            QPushButton#closeButton:focus {
                border-color: palette(highlight);
            }
            QPushButton#primaryButton {
                background: palette(highlight);
                color: palette(highlighted-text);
                border: 1px solid palette(highlight);
            }
            QPushButton#primaryButton:hover, QPushButton#primaryButton:focus {
                border: 1px solid palette(highlighted-text);
            }
            QPushButton#dangerButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #8B0000, stop:1 #5C0000);
                color: #FFFFFF;
                border: 1px solid #FF4444;
            }
            QPushButton#dangerButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #AA0000, stop:1 #6C0000);
            }
            QPushButton#dangerButton:focus {
                border-color: #FFFFFF;
            }
            QPushButton:disabled, QPushButton#primaryButton:disabled,
            QPushButton#dangerButton:disabled {
                color: palette(placeholder-text);
                background: palette(base);
                border: 1px solid palette(mid);
            }
            QLineEdit, QTextEdit, QPlainTextEdit {
                background: palette(base);
                color: palette(window-text);
                border: 1px solid palette(mid);
                border-radius: 6px;
                padding: 8px;
                selection-background-color: palette(highlight);
                selection-color: palette(highlighted-text);
            }
            QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
                border: 1px solid palette(highlight);
            }
            QComboBox {
                background: palette(base);
                color: palette(window-text);
                border: 1px solid palette(mid);
                border-radius: 6px;
                padding: 8px;
            }
            QComboBox:focus {
                border: 1px solid palette(highlight);
            }
            QComboBox::drop-down {
                border: none;
                width: 30px;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 6px solid palette(window-text);
                margin-right: 10px;
            }
            QComboBox QAbstractItemView {
                background: palette(window);
                color: palette(window-text);
                selection-background-color: palette(highlight);
                selection-color: palette(highlighted-text);
                border: 1px solid palette(mid);
            }
            QCheckBox {
                color: palette(window-text);
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
            }
            QCheckBox::indicator:unchecked {
                border: 1px solid palette(mid);
                background: palette(alternate-base);
            }
            QCheckBox::indicator:checked {
                border: 1px solid palette(highlight);
                background: palette(button);
            }
            QCheckBox::indicator:checked::after {
                content: "✓";
            }
            QRadioButton {
                color: palette(window-text);
                spacing: 8px;
            }
            QRadioButton::indicator {
                width: 18px;
                height: 18px;
                border-radius: 9px;
            }
            QRadioButton::indicator:unchecked {
                border: 1px solid palette(mid);
                background: palette(alternate-base);
            }
            QRadioButton::indicator:checked {
                border: 1px solid palette(highlight);
                background: palette(button);
            }
            QSpinBox, QDoubleSpinBox {
                background: palette(base);
                color: palette(window-text);
                border: 1px solid palette(mid);
                border-radius: 6px;
                padding: 6px;
            }
            QSpinBox:focus, QDoubleSpinBox:focus {
                border: 1px solid palette(highlight);
            }
            QGroupBox {
                color: palette(window-text);
                border: 1px solid palette(mid);
                border-radius: 8px;
                margin-top: 12px;
                padding-top: 10px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 10px;
                padding: 0 5px;
            }
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical {
                background: palette(window);
                width: 12px;
                border-radius: 6px;
            }
            QScrollBar::handle:vertical {
                background: palette(button);
                border-radius: 6px;
                min-height: 30px;
            }
            QScrollBar::handle:vertical:hover {
                background: palette(alternate-base);
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QListWidget {
                background: palette(base);
                color: palette(window-text);
                border: 1px solid palette(mid);
                border-radius: 6px;
                padding: 4px;
            }
            QListWidget::item {
                padding: 6px;
                border-radius: 4px;
            }
            QListWidget::item:selected {
                background: palette(highlight);
                color: palette(highlighted-text);
            }
            QListWidget::item:hover {
                background: palette(alternate-base);
            }
            QTableWidget {
                background: palette(base);
                color: palette(window-text);
                border: 1px solid palette(mid);
                border-radius: 6px;
                gridline-color: palette(mid);
            }
            QTableWidget::item {
                padding: 6px;
            }
            QTableWidget::item:selected {
                background: palette(highlight);
                color: palette(highlighted-text);
            }
            QHeaderView::section {
                background: palette(alternate-base);
                color: palette(window-text);
                padding: 8px;
                border: none;
                border-bottom: 1px solid palette(mid);
            }
            QProgressBar {
                background: palette(base);
                border: 1px solid palette(mid);
                border-radius: 6px;
                text-align: center;
                color: palette(window-text);
            }
            QProgressBar::chunk {
                background: palette(highlight);
                border-radius: 5px;
            }
            QSlider::groove:horizontal {
                background: palette(base);
                height: 8px;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: palette(highlight);
                width: 18px;
                height: 18px;
                margin: -5px 0;
                border-radius: 9px;
            }
            QSlider::sub-page:horizontal {
                background: palette(highlight);
                border-radius: 4px;
            }
        """)
    
    def _build_ui(self):
        """Build the dialog UI structure."""
        # Outer layout (no margins for transparent background)
        outer_layout = QtWidgets.QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        
        # Main frame with border and background
        self._frame = QtWidgets.QFrame()
        self._frame.setObjectName("dialogFrame")
        outer_layout.addWidget(self._frame)
        
        # Frame layout
        frame_layout = QtWidgets.QVBoxLayout(self._frame)
        frame_layout.setContentsMargins(0, 0, 0, 0)
        frame_layout.setSpacing(0)
        
        # Header frame (draggable)
        self._header_frame = QtWidgets.QFrame()
        self._header_frame.setObjectName("headerFrame")
        self._header_frame.setCursor(QtCore.Qt.OpenHandCursor)
        header_layout = QtWidgets.QHBoxLayout(self._header_frame)
        header_layout.setContentsMargins(20, 15, 10, 10)
        
        # Header text
        header_text = self._title
        if self._header_icon:
            header_text = f"{self._header_icon} {self._title} {self._header_icon}"
        self._header_label = QtWidgets.QLabel(header_text)
        self._header_label.setObjectName("headerLabel")
        self._header_label.setWordWrap(True)
        header_layout.addWidget(self._header_label, 1)
        
        # Close button (optional)
        if self._closable:
            close_btn = QtWidgets.QPushButton("✕")
            close_btn.setObjectName("closeButton")
            close_btn.setCursor(QtCore.Qt.PointingHandCursor)
            close_btn.clicked.connect(self.reject)
            header_layout.addWidget(close_btn)
        
        frame_layout.addWidget(self._header_frame)
        
        # Content area
        self._content_widget = QtWidgets.QWidget()
        self._content_layout = QtWidgets.QVBoxLayout(self._content_widget)
        self._content_layout.setContentsMargins(25, 15, 25, 20)
        self._content_layout.setSpacing(15)
        self._dialog_scroll_area = DialogScrollArea(self._content_widget)
        frame_layout.addWidget(self._dialog_scroll_area, 1)

        # Build content (override in subclass)
        self._build_content(self._content_layout)
    
    def _build_content(self, layout: QtWidgets.QVBoxLayout):
        """Override in subclass to add dialog content.
        
        Args:
            layout: The content layout to add widgets to
        """
        pass
    
    def set_header(self, title: str, icon: str = ""):
        """Update the header text and icon."""
        self._title = title
        self._header_icon = icon
        header_text = title
        if icon:
            header_text = f"{icon} {title} {icon}"
        self._header_label.setText(header_text)
    
    def add_button_row(
        self, 
        layout: QtWidgets.QVBoxLayout,
        buttons: list[tuple[str, str, callable]],  # (text, style, callback)
        centered: bool = True
    ) -> dict[str, QtWidgets.QPushButton]:
        """Add a row of buttons to the layout.
        
        Args:
            layout: Layout to add buttons to
            buttons: List of (text, style, callback) tuples
                     style can be: "primary", "danger", "default"
            centered: Whether to center the buttons
            
        Returns:
            Dict mapping button text to QPushButton widgets
        """
        btn_layout = QtWidgets.QHBoxLayout()
        if centered:
            btn_layout.addStretch()
        
        button_widgets = {}
        for text, style, callback in buttons:
            btn = QtWidgets.QPushButton(text)
            if style == "primary":
                btn.setObjectName("primaryButton")
            elif style == "danger":
                btn.setObjectName("dangerButton")
            if callback:
                btn.clicked.connect(callback)
            btn_layout.addWidget(btn)
            button_widgets[text] = btn
        
        if centered:
            btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        return button_widgets
    
    # Dragging support
    def mousePressEvent(self, event: QtGui.QMouseEvent):
        if event.button() == QtCore.Qt.LeftButton:
            # Check if clicking on header
            header_rect = self._header_frame.geometry()
            if header_rect.contains(event.pos()):
                self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
                self._header_frame.setCursor(QtCore.Qt.ClosedHandCursor)
                event.accept()
    
    def mouseMoveEvent(self, event: QtGui.QMouseEvent):
        if self._drag_pos is not None and event.buttons() == QtCore.Qt.LeftButton:
            self.move(event.globalPos() - self._drag_pos)
            event.accept()
    
    def mouseReleaseEvent(self, event: QtGui.QMouseEvent):
        self._drag_pos = None
        self._header_frame.setCursor(QtCore.Qt.OpenHandCursor)


class StyledMessageBox(StyledDialog):
    """Styled replacement for QMessageBox."""
    
    # Message types
    INFORMATION = "info"
    WARNING = "warning"
    ERROR = "error"
    QUESTION = "question"
    
    # Icons for each type
    TYPE_ICONS = {
        INFORMATION: "ℹ️",
        WARNING: "⚠️",
        ERROR: "❌",
        QUESTION: "❓",
    }
    
    TYPE_TITLES = {
        INFORMATION: "Information",
        WARNING: "Warning",
        ERROR: "Error",
        QUESTION: "Question",
    }
    
    def __init__(
        self,
        parent: Optional[QtWidgets.QWidget] = None,
        msg_type: str = INFORMATION,
        title: str = "",
        message: str = "",
        detail: str = "",
        buttons: list[str] = None,  # ["OK"], ["Yes", "No"], etc.
    ):
        self._msg_type = msg_type
        self._message = message
        self._detail = detail
        self._buttons = buttons or ["OK"]
        self._result_button = None
        
        # Auto-generate title if not provided
        if not title:
            title = self.TYPE_TITLES.get(msg_type, "Dialog")
        
        super().__init__(
            parent=parent,
            title=title,
            header_icon=self.TYPE_ICONS.get(msg_type, ""),
            min_width=350,
            max_width=500,
        )
    
    def _build_content(self, layout: QtWidgets.QVBoxLayout):
        # Message
        msg_label = QtWidgets.QLabel(self._message)
        msg_label.setWordWrap(True)
        msg_label.setAlignment(QtCore.Qt.AlignCenter)
        msg_label.setFont(QtGui.QFont("Segoe UI", 11))
        layout.addWidget(msg_label)
        
        # Detail (if any)
        if self._detail:
            detail_label = QtWidgets.QLabel(self._detail)
            detail_label.setWordWrap(True)
            detail_label.setStyleSheet("color: palette(placeholder-text); font-size: 10px;")
            layout.addWidget(detail_label)
        
        layout.addSpacing(10)
        
        # Buttons
        btn_layout = QtWidgets.QHBoxLayout()
        btn_layout.addStretch()
        
        for i, btn_text in enumerate(self._buttons):
            btn = QtWidgets.QPushButton(btn_text)
            # First button is primary for most dialogs
            if i == 0 and self._msg_type != self.QUESTION:
                btn.setObjectName("primaryButton")
            elif btn_text.lower() in ("yes", "ok", "confirm", "save"):
                btn.setObjectName("primaryButton")
            elif btn_text.lower() in ("delete", "remove", "cancel"):
                pass  # Default style
            
            btn.clicked.connect(lambda checked, t=btn_text: self._button_clicked(t))
            btn_layout.addWidget(btn)
        
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
    
    def _button_clicked(self, button_text: str):
        self._result_button = button_text
        if button_text.lower() in ("yes", "ok", "confirm", "save"):
            self.accept()
        else:
            self.reject()
    
    def get_result(self) -> str:
        """Get which button was clicked."""
        return self._result_button
    
    @classmethod
    def information(cls, parent, title: str, message: str, detail: str = "") -> str:
        """Show an information message box."""
        dlg = cls(parent, cls.INFORMATION, title, message, detail, ["OK"])
        dlg.exec()
        return dlg.get_result()
    
    @classmethod
    def warning(cls, parent, title: str, message: str, detail: str = "") -> str:
        """Show a warning message box."""
        dlg = cls(parent, cls.WARNING, title, message, detail, ["OK"])
        dlg.exec()
        return dlg.get_result()
    
    @classmethod
    def error(cls, parent, title: str, message: str, detail: str = "") -> str:
        """Show an error message box."""
        dlg = cls(parent, cls.ERROR, title, message, detail, ["OK"])
        dlg.exec()
        return dlg.get_result()
    
    @classmethod
    def question(cls, parent, title: str, message: str, buttons: list[str] = None) -> str:
        """Show a question message box with custom buttons."""
        if buttons is None:
            buttons = ["Yes", "No"]
        dlg = cls(parent, cls.QUESTION, title, message, "", buttons)
        dlg.exec()
        return dlg.get_result()


class StyledInputDialog(StyledDialog):
    """Styled replacement for QInputDialog."""
    
    def __init__(
        self,
        parent: Optional[QtWidgets.QWidget] = None,
        title: str = "Input",
        header_icon: str = "✏️",
        prompt: str = "Enter value:",
        default_value: str = "",
        placeholder: str = "",
    ):
        self._prompt = prompt
        self._default_value = default_value
        self._placeholder = placeholder
        self._input_widget = None
        self._result_value = None
        
        super().__init__(
            parent=parent,
            title=title,
            header_icon=header_icon,
            min_width=350,
            max_width=450,
        )
    
    def _build_content(self, layout: QtWidgets.QVBoxLayout):
        # Prompt
        prompt_label = QtWidgets.QLabel(self._prompt)
        prompt_label.setWordWrap(True)
        layout.addWidget(prompt_label)
        
        # Input field
        self._input_widget = QtWidgets.QLineEdit()
        self._input_widget.setText(self._default_value)
        self._input_widget.setPlaceholderText(self._placeholder)
        self._input_widget.returnPressed.connect(self._on_ok)
        layout.addWidget(self._input_widget)
        
        layout.addSpacing(10)
        
        # Buttons
        self.add_button_row(layout, [
            ("Cancel", "default", self.reject),
            ("OK", "primary", self._on_ok),
        ])
        
        # Focus input
        self._input_widget.setFocus()
        self._input_widget.selectAll()
    
    def _on_ok(self):
        self._result_value = self._input_widget.text()
        self.accept()
    
    def get_value(self) -> Optional[str]:
        """Get the entered value (None if cancelled)."""
        return self._result_value if self.result() == QtWidgets.QDialog.Accepted else None
    
    @classmethod
    def get_text(
        cls, 
        parent, 
        title: str, 
        prompt: str, 
        default: str = "",
        placeholder: str = "",
        icon: str = "✏️"
    ) -> tuple[str, bool]:
        """Show input dialog and get text.
        
        Returns:
            Tuple of (text, ok_pressed)
        """
        dlg = cls(parent, title, icon, prompt, default, placeholder)
        result = dlg.exec()
        return (dlg._result_value or "", result == QtWidgets.QDialog.Accepted)


class ItemRewardDialog(StyledDialog):
    """Unified dialog for showing item rewards with comparison to currently equipped gear.
    
    Scalable for 1 or many items. Features:
    - Hero preview with equipment transitions
    - Gear cards with room for their full details
    - Side-by-side comparison with equipped gear
    - Upgrade detection with "UPGRADE AVAILABLE!" indicator
    - Click-to-equip functionality
    - Coins display
    - Motivational messages
    """
    
    # Signal emitted when an item is equipped from this dialog
    item_equipped = QtCore.Signal(str, dict)  # slot, item
    
    RARITY_COLORS = {
        "Common": "#9e9e9e",
        "Uncommon": "#4caf50", 
        "Rare": "#2196f3",
        "Epic": "#9c27b0",
        "Legendary": "#ff9800",
        "Celestial": "#00e5ff",
    }
    
    RARITY_ORDER = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Celestial"]
    
    MOTIVATIONAL_MESSAGES = {
        "Common": ["Every item counts! 💪", "Building your arsenal!", "Nice find!"],
        "Uncommon": ["Nice find! 🌟", "Your focus is paying off!", "Quality gear!"],
        "Rare": ["Rare drop! You're on fire! 🔥", "Sweet loot! ⚡", "Excellent!"],
        "Epic": ["EPIC! Your dedication shows! 💜", "Champion tier! 👑", "Incredible!"],
        "Legendary": ["LEGENDARY! Unstoppable! ⭐", "GODLIKE FOCUS! 🏆", "You are a legend!"],
        "Celestial": ["CELESTIAL! Beyond Legendary. Beyond limits.", "Reality bends to your discipline.", "A new apex tier has arrived."],
    }
    
    def __init__(
        self,
        parent: Optional[QtWidgets.QWidget] = None,
        title: str = "🎁 Item Reward!",
        header_emoji: str = "🎁",
        source_label: str = "",  # e.g., "Activity", "Sleep", "Focus Session"
        items_earned: list = None,  # List of item dicts
        equipped: dict = None,  # Current equipped items by slot BEFORE award
        equipped_after: dict = None,  # Current equipped items by slot AFTER award (for accurate display)
        auto_equipped_slots: list = None,  # List of slots that were auto-equipped
        coins_earned: int = 0,
        extra_messages: list = None,  # Additional info messages
        game_state=None,  # GameStateManager for equipping items
        adhd_buster: dict = None,  # Alternative to game_state for themed slot names
        session_minutes: int = 0,  # Optional: for focus session context
        streak_days: int = 0,  # Optional: for streak display
        show_celebration: bool = True,  # Show visual celebration (stars, etc.)
        entity_perk_contributors: list = None,  # Entity perks that helped with rarity/drop
    ):
        self._source_label = source_label
        self._items_earned = items_earned or []
        profile = getattr(game_state, "adhd_buster", None)
        if profile is None:
            profile = adhd_buster or {}
        current_equipped = equipped_after if equipped_after is not None else profile.get("equipped", equipped)
        self._story_id = get_selected_story(profile) if profile else "warrior"
        self._equipped_after = deepcopy(current_equipped or {})
        self._equipped_before = self._equipped_after
        if equipped is not None and equipped_after is not None:
            self._equipped_before = deepcopy(equipped)
        self._auto_equipped_slots = set(auto_equipped_slots or [])
        self._coins_earned = coins_earned
        self._extra_messages = extra_messages or []
        self._game_state = game_state
        self._hero_preview = None
        self._session_minutes = session_minutes
        self._streak_days = streak_days
        self._show_celebration = show_celebration
        self._entity_perk_contributors = entity_perk_contributors or []  # Entity perks that helped
        
        # Determine best rarity for title/celebration
        self._best_rarity = self._get_best_rarity()
        
        # Auto-generate title based on best rarity if default
        if title == "🎁 Item Reward!" and self._items_earned:
            title, header_emoji = self._get_dynamic_title()
        if header_emoji:
            title = title.removeprefix(f"{header_emoji} ")
        
        super().__init__(parent, title, header_emoji, 480, 700, closable=True)
        
        # Play celebration sound for top-tier drops.
        if self._show_celebration and self._best_rarity in ["Epic", "Legendary", "Celestial"]:
            QtCore.QTimer.singleShot(100, self._play_celebration)
    
    def _get_best_rarity(self) -> str:
        """Get the highest rarity among earned items."""
        best_idx = 0
        rarity_index = {r.lower(): idx for idx, r in enumerate(self.RARITY_ORDER)}
        for item in self._items_earned:
            rarity = str(item.get("rarity", "Common")).strip().lower()
            idx = rarity_index.get(rarity)
            if idx is not None and idx > best_idx:
                best_idx = idx
        return self.RARITY_ORDER[best_idx]
    
    def _get_dynamic_title(self) -> tuple:
        """Generate title and emoji based on best rarity."""
        rarity = self._best_rarity
        # Check for lucky upgrade
        has_lucky = any(item.get("lucky_upgrade") for item in self._items_earned)
        
        if has_lucky:
            return "🍀 LUCKY UPGRADE!", "🍀"
        elif rarity == "Celestial":
            return "✨ CELESTIAL DROP!", "✨"
        elif rarity == "Legendary":
            return "⭐ LEGENDARY DROP!", "⭐"
        elif rarity == "Epic":
            return "💎 EPIC DROP!", "💎"
        elif rarity == "Rare":
            return "💠 RARE FIND!", "💠"
        elif rarity == "Uncommon":
            return "✨ ITEM ACQUIRED!", "✨"
        else:
            return "🎁 Item Reward!", "🎁"
    
    def _play_celebration(self):
        """Play celebration sound."""
        try:
            from lottery_sounds import play_win_sound
            play_win_sound()
        except Exception:
            pass
    
    def _build_content(self, layout: QtWidgets.QVBoxLayout) -> None:
        """Build the item reward content with comparisons."""
        
        # Source label if provided
        if self._source_label:
            source_lbl = QtWidgets.QLabel(f"<b>{self._source_label}</b>")
            source_lbl.setAlignment(QtCore.Qt.AlignCenter)
            source_lbl.setWordWrap(True)
            source_lbl.setProperty("themeRole", "reward")
            source_lbl.setStyleSheet("font-size: 14px;")
            layout.addWidget(source_lbl)
            layout.addSpacing(5)
        
        if self._items_earned:
            from hero_reward_preview import HeroRewardPreview

            hero_label = QtWidgets.QLabel("Your hero")
            hero_label.setAlignment(QtCore.Qt.AlignCenter)
            hero_label.setStyleSheet("font-weight: bold; color: palette(window-text);")
            layout.addWidget(hero_label)
            self._hero_preview = HeroRewardPreview(self._story_id, self._equipped_before, self._equipped_after)
            layout.addWidget(self._hero_preview)

            self._item_cards = QtWidgets.QVBoxLayout()
            self._item_cards.setSpacing(12)
            layout.addLayout(self._item_cards)
            self._refresh_item_cards()
        
        # Coins earned
        if self._coins_earned > 0:
            layout.addSpacing(5)
            coins_lbl = QtWidgets.QLabel(f"💰 <b>+{self._coins_earned} Coins earned!</b>")
            coins_lbl.setAlignment(QtCore.Qt.AlignCenter)
            coins_lbl.setProperty("themeRole", "reward")
            coins_lbl.setStyleSheet("font-size: 13px;")
            layout.addWidget(coins_lbl)
        
        # Entity perk bonus section - show when entities helped boost rarity
        if self._entity_perk_contributors:
            self._add_entity_perk_section(layout)
        
        # Motivational message based on best rarity
        if self._show_celebration:
            import random
            msg = random.choice(self.MOTIVATIONAL_MESSAGES.get(self._best_rarity, ["Nice!"]))
            msg_lbl = QtWidgets.QLabel(msg)
            msg_lbl.setAlignment(QtCore.Qt.AlignCenter)
            msg_lbl.setStyleSheet("font-weight: bold; color: palette(placeholder-text); font-size: 12px;")
            layout.addWidget(msg_lbl)
        
        # Extra messages (including city construction feedback)
        if self._extra_messages:
            layout.addSpacing(5)
            for msg in self._extra_messages:
                msg_lbl = QtWidgets.QLabel(msg)
                msg_lbl.setWordWrap(True)
                msg_lbl.setAlignment(QtCore.Qt.AlignCenter)
                
                # Highlight city construction messages more prominently
                if "🏗️" in msg or "🎉" in msg:
                    # Active construction or completion - bright and prominent
                    msg_lbl.setProperty("themeRole", "info")
                    msg_lbl.setStyleSheet("font-size: 12px; font-weight: bold;")
                elif "⚠️" in msg:
                    # Warning (no construction) - muted orange
                    msg_lbl.setProperty("themeRole", "warning")
                    msg_lbl.setStyleSheet("font-size: 11px;")
                else:
                    # Default styling
                    msg_lbl.setStyleSheet("color: palette(placeholder-text); font-size: 11px;")
                layout.addWidget(msg_lbl)
        
        footer = QtWidgets.QWidget()
        footer_layout = QtWidgets.QVBoxLayout(footer)
        footer_layout.setContentsMargins(25, 0, 25, 15)
        self.add_button_row(footer_layout, [("✓ Continue", "primary", self.accept)])
        self._frame.layout().addWidget(footer)
    
    def _refresh_item_cards(self) -> None:
        while self._item_cards.count():
            widget = self._item_cards.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()
        for item in self._items_earned:
            self._item_cards.addWidget(self._create_item_card(item))
    
    def _create_item_card(self, item: dict) -> QtWidgets.QWidget:
        """Create a card showing the new item and comparison to equipped."""
        rarity = str(item.get("rarity") or "Common").title()
        name = item.get("name") or "Unknown Item"
        slot = item.get("slot") or "Unknown"
        power = item.get("power") or 0
        color = self.RARITY_COLORS.get(rarity, "#9e9e9e")
        display_slot = get_slot_display_name(slot, self._story_id)

        card = QtWidgets.QFrame()
        card.setObjectName("itemRewardCard")
        card.setStyleSheet(f"""
            QFrame#itemRewardCard {{
                background: palette(base);
                border: 1px solid palette(mid);
                border-left: 3px solid {color};
                border-radius: 8px;
            }}
        """)
        card_layout = QtWidgets.QVBoxLayout(card)
        card_layout.setSpacing(5)
        card_layout.setContentsMargins(13, 10, 10, 10)

        name_lbl = QtWidgets.QLabel(str(name))
        name_lbl.setTextFormat(QtCore.Qt.PlainText)
        name_lbl.setWordWrap(True)
        name_lbl.setStyleSheet("font-weight: bold; font-size: 15px; color: palette(window-text);")
        card_layout.addWidget(name_lbl)
        
        info_lbl = QtWidgets.QLabel(f"{rarity} · {display_slot} · {power} Power")
        info_lbl.setTextFormat(QtCore.Qt.PlainText)
        info_lbl.setWordWrap(True)
        info_lbl.setStyleSheet("font-size: 13px; color: palette(window-text);")
        card_layout.addWidget(info_lbl)
        
        # Lucky options if present
        lucky_options = item.get("lucky_options") or {}
        if lucky_options:
            lucky_parts = []
            if lucky_options.get("coin_discount"):
                lucky_parts.append(f"💰 -{lucky_options['coin_discount']}% Merge")
            if lucky_options.get("xp_bonus"):
                lucky_parts.append(f"✨ +{lucky_options['xp_bonus']}% XP")
            if lucky_options.get("merge_luck"):
                lucky_parts.append(f"🎲 +{lucky_options['merge_luck']}% Merge Luck")
            if lucky_parts:
                lucky_lbl = QtWidgets.QLabel(" | ".join(lucky_parts))
                lucky_lbl.setWordWrap(True)
                lucky_lbl.setProperty("themeRole", "reward")
                lucky_lbl.setStyleSheet("font-size: 12px;")
                card_layout.addWidget(lucky_lbl)
        
        # Separator
        sep = QtWidgets.QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background: palette(mid); border: none;")
        card_layout.addWidget(sep)
        
        currently_equipped = self._equipped_after.get(slot)
        is_this_item_equipped = False
        if currently_equipped:
            item_id = item.get("item_id")
            eq_id = currently_equipped.get("item_id")
            if item_id and eq_id:
                is_this_item_equipped = item_id == eq_id
            else:
                is_this_item_equipped = all(
                    item.get(key) == currently_equipped.get(key) for key in ("name", "rarity", "power")
                )
        
        if is_this_item_equipped:
            status = "✓ Auto-equipped" if slot in self._auto_equipped_slots else "✓ Equipped"
            equipped_lbl = QtWidgets.QLabel(status)
            equipped_lbl.setProperty("themeRole", "success")
            equipped_lbl.setStyleSheet("font-weight: bold; font-size: 13px;")
            card_layout.addWidget(equipped_lbl)
        elif currently_equipped and isinstance(currently_equipped, dict):
            eq_name = currently_equipped.get("name") or "Unknown"
            eq_power = currently_equipped.get("power") or 0
            eq_lucky = currently_equipped.get("lucky_options") or {}
            
            power_diff = power - eq_power
            
            # Calculate lucky options score for comparison
            new_lucky_score = sum([
                lucky_options.get("coin_discount", 0),
                lucky_options.get("xp_bonus", 0),
                lucky_options.get("merge_luck", 0)
            ])
            eq_lucky_score = sum([
                eq_lucky.get("coin_discount", 0),
                eq_lucky.get("xp_bonus", 0),
                eq_lucky.get("merge_luck", 0)
            ])
            
            # Determine if this item is "better"
            is_better = power_diff > 0 or (power_diff == 0 and new_lucky_score > eq_lucky_score)
            
            diff_sign = "+" if power_diff > 0 else ""
            
            if is_better:
                upgrade_label = QtWidgets.QLabel("Upgrade available")
                upgrade_label.setProperty("themeRole", "reward")
                upgrade_label.setStyleSheet("font-weight: bold; font-size: 13px;")
                card_layout.addWidget(upgrade_label)

            eq_lbl = QtWidgets.QLabel(f"Currently equipped · {eq_name} · {eq_power} Power")
            eq_lbl.setTextFormat(QtCore.Qt.PlainText)
            eq_lbl.setWordWrap(True)
            eq_lbl.setStyleSheet("color: palette(placeholder-text); font-size: 12px;")
            card_layout.addWidget(eq_lbl)
            
            diff_lbl = QtWidgets.QLabel(f"{diff_sign}{power_diff} Power")
            if power_diff:
                diff_lbl.setProperty("themeRole", "success" if power_diff > 0 else "danger")
            diff_lbl.setStyleSheet("font-weight: bold; font-size: 12px;")
            card_layout.addWidget(diff_lbl)
            
            # Lucky options comparison
            if lucky_options or eq_lucky:
                lucky_diffs = []
                for key, label in [("coin_discount", "💰 Merge"), ("xp_bonus", "✨ XP"), ("merge_luck", "🎲 Luck")]:
                    new_val = lucky_options.get(key, 0)
                    old_val = eq_lucky.get(key, 0)
                    if new_val != old_val:
                        diff = new_val - old_val
                        d_sign = "+" if diff > 0 else ""
                        lucky_diffs.append(f"{label}: {d_sign}{diff}%")
                
                if lucky_diffs:
                    luck_diff_lbl = QtWidgets.QLabel(" | ".join(lucky_diffs))
                    luck_diff_lbl.setWordWrap(True)
                    luck_diff_lbl.setStyleSheet("color: palette(window-text); font-size: 12px;")
                    card_layout.addWidget(luck_diff_lbl)
            
            if is_better and self._game_state:
                self._add_equip_button(card_layout, item, slot)
        else:
            equipped_lbl = QtWidgets.QLabel("Added to inventory")
            equipped_lbl.setStyleSheet("color: palette(placeholder-text); font-size: 12px;")
            card_layout.addWidget(equipped_lbl)
            if self._game_state and slot != "Unknown":
                self._add_equip_button(card_layout, item, slot)
        
        return card
    
    def _add_equip_button(self, layout: QtWidgets.QVBoxLayout, item: dict, slot: str) -> None:
        button = QtWidgets.QPushButton("Equip This Item")
        button.setObjectName("primaryButton")
        button.setAutoDefault(False)
        button.setCursor(QtCore.Qt.PointingHandCursor)
        button.clicked.connect(lambda: self._equip_item(item, slot, button))
        layout.addWidget(button)

    def _equip_item(self, item: dict, slot: str, button: QtWidgets.QPushButton) -> None:
        """Equip an item and animate the actual loadout change."""
        before = deepcopy(self._game_state.adhd_buster.get("equipped") or {})
        try:
            equipped = self._game_state.equip_item(slot, item)
        except Exception as error:
            button.setToolTip(str(error))
            equipped = False
        if not equipped:
            button.setText("Could not equip item")
            return

        self._equipped_after = deepcopy(self._game_state.adhd_buster.get("equipped") or {})
        self._auto_equipped_slots.discard(slot)
        self._refresh_item_cards()
        if self._hero_preview is not None:
            self._hero_preview.set_loadout(before, self._equipped_after)
            self._dialog_scroll_area.ensureWidgetVisible(self._hero_preview, 0, 12)
        self.item_equipped.emit(slot, item)

    def _add_entity_perk_section(self, layout: QtWidgets.QVBoxLayout) -> None:
        """Add section showing entity perks that helped with this drop."""
        try:
            if not self._entity_perk_contributors:
                return
            
            # Calculate total bonus
            total_rarity = sum(c.get("value", 0) for c in self._entity_perk_contributors 
                              if c.get("perk_type") == "rarity_bias")
            total_drop = sum(c.get("value", 0) for c in self._entity_perk_contributors 
                            if c.get("perk_type") == "drop_luck")
            
            if total_rarity <= 0 and total_drop <= 0:
                return
            
            layout.addSpacing(5)
            
            # Create section container
            section = QtWidgets.QFrame()
            section.setStyleSheet("""
                QFrame {
                    background-color: rgba(59, 130, 246, 0.1);
                    border: 1px solid #3b82f6;
                    border-radius: 6px;
                    padding: 4px;
                }
            """)
            section_layout = QtWidgets.QVBoxLayout(section)
            section_layout.setContentsMargins(8, 6, 8, 6)
            section_layout.setSpacing(4)
            
            # Check if there are city bonuses
            has_city = any(c.get("is_city", False) for c in self._entity_perk_contributors)
            
            # Header
            bonus_parts = []
            if total_rarity > 0:
                bonus_parts.append(f"+{total_rarity}% rare finds")
            if total_drop > 0:
                bonus_parts.append(f"+{total_drop}% drop luck")
            
            if has_city:
                header_text = "🐾 Patrons & City: " + ", ".join(bonus_parts)
            else:
                header_text = "🐾 Entity Patrons: " + ", ".join(bonus_parts)
            
            header = QtWidgets.QLabel(header_text)
            header.setStyleSheet("color: #7986cb; font-weight: bold; font-size: 11px; background: transparent;")
            header.setAlignment(QtCore.Qt.AlignCenter)
            section_layout.addWidget(header)
            
            # Helper function to create an entity card
            def create_entity_card(entity_data: dict) -> QtWidgets.QFrame:
                card = QtWidgets.QFrame()
                is_exceptional = entity_data.get("is_exceptional", False)
                card.setStyleSheet("""
                    QFrame {
                        background-color: #2a2a2a;
                        border: 1px solid #444;
                        border-radius: 4px;
                    }
                """)
                
                card_layout = QtWidgets.QHBoxLayout(card)
                card_layout.setContentsMargins(4, 2, 4, 2)
                card_layout.setSpacing(3)
                
                # Entity name and bonus
                name = entity_data.get("name", "Unknown")
                value = entity_data.get("value", 0)
                perk_type = entity_data.get("perk_type", "")
                is_city = entity_data.get("is_city", False)
                icon = "🎲" if perk_type == "rarity_bias" else "🍀"
                display_name = name[:10] + "..." if len(name) > 10 else name
                
                if is_city:
                    # City building - use different style
                    style = "color: #7fdbff; font-weight: bold; font-size: 10px; background: transparent;"
                    prefix = "🏛️ "
                elif is_exceptional:
                    style = "color: #ffd700; font-weight: bold; font-size: 10px; background: transparent;"
                    prefix = "⭐"
                else:
                    style = "color: #ccc; font-size: 10px; background: transparent;"
                    prefix = ""
                
                text_lbl = QtWidgets.QLabel(f"{prefix}{display_name} {icon}+{value}%")
                text_lbl.setStyleSheet(style)
                text_lbl.setToolTip(entity_data.get("description", f"{name}: +{value}%"))
                card_layout.addWidget(text_lbl)
                
                return card
            
            # Entity mini-cards in horizontal layout (first 4)
            cards_container = QtWidgets.QWidget()
            cards_container.setStyleSheet("background: transparent;")
            cards_layout = QtWidgets.QHBoxLayout(cards_container)
            cards_layout.setContentsMargins(0, 0, 0, 0)
            cards_layout.setSpacing(6)
            cards_layout.addStretch()
            
            for entity_data in self._entity_perk_contributors[:4]:
                card = create_entity_card(entity_data)
                cards_layout.addWidget(card)
            
            # If more than 4 contributors, add expandable section
            has_more = len(self._entity_perk_contributors) > 4
            expanded_container = None
            toggle_btn = None
            
            if has_more:
                # Create toggle button
                remaining_count = len(self._entity_perk_contributors) - 4
                toggle_btn = QtWidgets.QPushButton(f"▶ +{remaining_count} more")
                toggle_btn.setStyleSheet("""
                    QPushButton {
                        color: #7986cb;
                        background: transparent;
                        border: 1px solid #7986cb;
                        border-radius: 4px;
                        font-size: 10px;
                        padding: 2px 6px;
                    }
                    QPushButton:hover {
                        background: rgba(121, 134, 203, 0.2);
                    }
                """)
                toggle_btn.setCursor(QtCore.Qt.PointingHandCursor)
                cards_layout.addWidget(toggle_btn)
                
                # Create expanded container (initially hidden)
                expanded_container = QtWidgets.QWidget()
                expanded_container.setStyleSheet("background: transparent;")
                expanded_container.setVisible(False)
                expanded_layout = QtWidgets.QVBoxLayout(expanded_container)
                expanded_layout.setContentsMargins(0, 4, 0, 0)
                expanded_layout.setSpacing(4)
                
                # Add remaining entities in rows of 4
                remaining_entities = self._entity_perk_contributors[4:]
                for i in range(0, len(remaining_entities), 4):
                    row_widget = QtWidgets.QWidget()
                    row_widget.setStyleSheet("background: transparent;")
                    row_layout = QtWidgets.QHBoxLayout(row_widget)
                    row_layout.setContentsMargins(0, 0, 0, 0)
                    row_layout.setSpacing(6)
                    row_layout.addStretch()
                    
                    for entity_data in remaining_entities[i:i+4]:
                        card = create_entity_card(entity_data)
                        row_layout.addWidget(card)
                    
                    row_layout.addStretch()
                    expanded_layout.addWidget(row_widget)
                
                # Toggle function
                def toggle_expanded():
                    is_visible = expanded_container.isVisible()
                    expanded_container.setVisible(not is_visible)
                    if is_visible:
                        toggle_btn.setText(f"▶ +{remaining_count} more")
                    else:
                        toggle_btn.setText(f"▼ Hide {remaining_count}")
                
                toggle_btn.clicked.connect(toggle_expanded)
            
            cards_layout.addStretch()
            section_layout.addWidget(cards_container)
            
            # Add expanded container after main row
            if expanded_container:
                section_layout.addWidget(expanded_container)
            
            layout.addWidget(section)
            
        except Exception as e:
            print(f"[ItemRewardDialog] Error adding entity perk section: {e}")


class OptimizeGearDialog(StyledDialog):
    """Styled dialog for gear optimization strategy selection."""
    
    def __init__(
        self,
        parent,
        current_coins: int,
        optimize_cost: int,
        has_entity_perk: bool = False,
        perk_description: str = "",
    ):
        self.current_coins = current_coins
        self.optimize_cost = optimize_cost
        self.has_entity_perk = has_entity_perk
        self.perk_description = perk_description
        self.selected_mode = "power"
        self.selected_target = "all"
        super().__init__(parent, "⚡ Optimize Gear", header_icon="⚔️")
    
    def _build_content(self, layout):
        """Build the optimization strategy selection UI."""
        # Coin balance display at top with remaining calculation
        coin_layout = QtWidgets.QHBoxLayout()
        coin_layout.addStretch()
        coin_layout.addWidget(QtWidgets.QLabel("🪙"))
        coin_label = QtWidgets.QLabel(f"<b>{self.current_coins:,}</b>")
        coin_label.setProperty("themeRole", "reward")
        coin_layout.addWidget(coin_label)
        
        # Calculate remaining and add tooltip
        remaining_after = self.current_coins - self.optimize_cost
        can_afford = remaining_after >= 0
        
        cost_breakdown = [
            "💰 Cost Breakdown:",
            "─" * 18,
            f"Optimization cost: {self.optimize_cost} 🪙",
        ]
        if self.has_entity_perk:
            cost_breakdown.append(f"Entity perk: {self.perk_description}")
        cost_breakdown.extend([
            "─" * 18,
            f"Current balance: {self.current_coins} 🪙",
            f"After optimize: {remaining_after} 🪙"
        ])
        coin_label.setToolTip("\n".join(cost_breakdown))
        
        layout.addLayout(coin_layout)
        
        # Cost info (with entity perk if applicable) - color-coded by affordability
        if self.has_entity_perk:
            cost_text = self.perk_description
            cost_role = "success" if self.optimize_cost == 0 else "reward"
        else:
            cost_text = f"Cost: {self.optimize_cost} coins → {remaining_after} remaining"
            cost_role = "success" if can_afford else "danger"
        
        cost_label = QtWidgets.QLabel(cost_text)
        cost_label.setProperty("themeRole", cost_role)
        cost_label.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(cost_label)
        
        # Strategy selection label
        select_label = QtWidgets.QLabel("Select an optimization strategy:")
        select_label.setStyleSheet("font-size: 13px; color: palette(window-text);")
        layout.addWidget(select_label)
        
        # Radio buttons for strategy
        self.btn_group = QtWidgets.QButtonGroup(self)
        
        rb_power = QtWidgets.QRadioButton("Maximize Power (Default)")
        rb_power.setToolTip("Equip items that give the highest total power, considering set bonuses.")
        rb_power.setChecked(True)
        rb_power.setStyleSheet(self._radio_style())
        self.btn_group.addButton(rb_power, 0)
        layout.addWidget(rb_power)
        
        rb_options = QtWidgets.QRadioButton("Maximize Lucky Options")
        rb_options.setToolTip("Equip items with the best lucky bonuses (Coins, XP, etc). Power is secondary.")
        rb_options.setStyleSheet(self._radio_style())
        self.btn_group.addButton(rb_options, 1)
        layout.addWidget(rb_options)
        
        rb_balanced = QtWidgets.QRadioButton("Balanced (Power + Options)")
        rb_balanced.setToolTip("Find a balance between raw power and lucky bonuses.")
        rb_balanced.setStyleSheet(self._radio_style())
        self.btn_group.addButton(rb_balanced, 2)
        layout.addWidget(rb_balanced)
        
        # Options sub-selection (hidden unless Options/Balanced selected)
        self.options_frame = QtWidgets.QFrame()
        self.options_frame.setStyleSheet("background: transparent;")
        options_layout = QtWidgets.QHBoxLayout(self.options_frame)
        options_layout.setContentsMargins(20, 5, 0, 5)
        
        target_label = QtWidgets.QLabel("Target:")
        target_label.setStyleSheet("color: palette(placeholder-text);")
        options_layout.addWidget(target_label)
        
        self.combo_target = NoScrollComboBox()
        self.combo_target.addItems([
            "All Lucky Options 🍀",
            "Coin Discount 💰",
            "XP Bonus ✨",
            "Merge Luck ⚒️"
        ])
        self.combo_target.setStyleSheet("""
            QComboBox {
                border-radius: 4px;
                padding: 5px 10px;
                min-width: 150px;
            }
            QComboBox:hover { border-color: palette(highlight); }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
        """)
        options_layout.addWidget(self.combo_target)
        options_layout.addStretch()
        
        layout.addWidget(self.options_frame)
        self.options_frame.setVisible(False)
        
        # Toggle visibility of target combo
        rb_power.toggled.connect(self._update_options_visibility)
        rb_options.toggled.connect(self._update_options_visibility)
        rb_balanced.toggled.connect(self._update_options_visibility)
        
        # Buttons
        layout.addSpacing(10)
        self.add_button_row(
            layout,
            [
                ("Cancel", "default", self.reject),
                ("Optimize ⚡", "primary", self._on_accept),
            ]
        )
    
    def _radio_style(self) -> str:
        """Return stylesheet for radio buttons."""
        return """
            QRadioButton {
                font-size: 12px;
                spacing: 8px;
            }
            QRadioButton::indicator {
                width: 16px;
                height: 16px;
                border-radius: 8px;
            }
        """
    
    def _update_options_visibility(self):
        """Show/hide target combo based on selected strategy."""
        btn = self.btn_group.checkedButton()
        show_options = btn and btn.text() != "Maximize Power (Default)"
        self.options_frame.setVisible(show_options)
    
    def _on_accept(self):
        """Store selected values and accept dialog."""
        btn_id = self.btn_group.checkedId()
        mode_map = {0: "power", 1: "options", 2: "balanced"}
        self.selected_mode = mode_map.get(btn_id, "power")
        
        target_map = {
            0: "all",
            1: "coin_discount",
            2: "xp_bonus", 
            3: "merge_luck"
        }
        self.selected_target = target_map.get(self.combo_target.currentIndex(), "all")
        
        self.accept()
    
    def get_selections(self) -> tuple:
        """Return the selected mode and target.
        
        Returns:
            (mode, target) tuple where mode is 'power', 'options', or 'balanced'
            and target is 'all', 'coin_discount', 'xp_bonus', or 'merge_luck'
        """
        return self.selected_mode, self.selected_target


# Helper functions for easy use
def styled_info(parent, title: str, message: str, detail: str = None) -> str:
    return StyledMessageBox.information(parent, title, message, detail)

def styled_warning(parent, title: str, message: str, detail: str = None) -> str:
    return StyledMessageBox.warning(parent, title, message, detail)

def styled_error(parent, title: str, message: str, detail: str = None):
    return StyledMessageBox.error(parent, title, message, detail)

def styled_question(parent, title: str, message: str, buttons: list[str] = None) -> str:
    return StyledMessageBox.question(parent, title, message, buttons)

def styled_input(parent, title: str, prompt: str, default: str = "", icon: str = "✏️") -> tuple[str, bool]:
    return StyledInputDialog.get_text(parent, title, prompt, default, "", icon)


# ═══════════════════════════════════════════════════════════════════════════════
# Tab Help System - "?" button that explains what each tab does with sarcastic humor
# ═══════════════════════════════════════════════════════════════════════════════

# Help content for each tab - sarcastic but informative
TAB_HELP_CONTENT = {
    "timer": {
        "title": "⏱ Timer Tab",
        "icon": "⏱",
        "content": """<b>What it does:</b><br>
Start focus sessions that block distracting websites. 
Yes, it's that simple. No, you can't cheat.<br><br>

<b>Modes:</b><br>
• <b>Normal:</b> For people with self-control (rare species)<br>
• <b>Strict 🔐:</b> Needs password to quit. Good luck remembering it.<br>
• <b>Hardcore 💪:</b> Solve math problems to escape. Panicked arithmetic!<br>
• <b>Pomodoro 🍅:</b> 25 min work, 5 min break. The Italian way.<br><br>

<b>Bonus features:</b><br>
• <b>Priority check-ins:</b> Periodic prompts to log what you worked on<br>
• <b>Strategic priorities:</b> Get 2.5x coins for important tasks!<br>
• Presets: Quick-start 15/25/45/60 min sessions<br><br>

<b>Pro tip:</b> The timer keeps running even if you close the app. We're onto you. 👀"""
    },
    "sites": {
        "title": "🌐 Sites Tab",
        "icon": "🌐",
        "content": """<b>What it does:</b><br>
Manage which websites get blocked or whitelisted. 
Your nemesis list, basically.<br><br>

<b>Features:</b><br>
• <b>Blocked Sites:</b> Add sites that ruin your productivity. You know which ones.<br>
• <b>Whitelist:</b> Sites that NEVER get blocked. Use responsibly (you won't).<br>
• <b>Import/Export:</b> Share your shame list with friends!<br><br>

<b>Pro tip:</b> "reddit.com" counts as one site. "reddit.com/r/cats", "reddit.com/r/memes" - still same site. Nice try. 🙄"""
    },
    "categories": {
        "title": "📁 Categories Tab",
        "icon": "📁",
        "content": """<b>What it does:</b><br>
Pre-made bundles of sites to block. For when listing sites one-by-one 
feels like cataloging your failures.<br><br>

<b>Why use this:</b><br>
• Enable "Social Media" = goodbye Facebook, Twitter, Instagram, etc.<br>
• Enable "Video Streaming" = bye Netflix, YouTube, Twitch...<br>
• One click, maximum protection from yourself.<br><br>

<b>Pro tip:</b> Yes, we know about that "educational" YouTube excuse. 
Still gets blocked. 📚🚫"""
    },
    "schedule": {
        "title": "📅 Schedule Tab",
        "icon": "📅",
        "content": """<b>What it does:</b><br>
Set up automatic blocking schedules. Like a responsible adult. 
Or like someone who knows they can't be trusted. Same thing.<br><br>

<b>How it works:</b><br>
• Pick days (Mon-Sun)<br>
• Pick time range (e.g., 9 AM - 5 PM)<br>
• Blocking activates automatically<br>
• No willpower required!<br><br>

<b>Pro tip:</b> "I'll just disable the schedule" - That's future-you's problem, 
and past-you clearly didn't trust them. 🗓️"""
    },
    "stats": {
        "title": "📊 Productivity Tab",
        "icon": "📊",
        "content": """<b>What it does:</b><br>
Shows your focus stats so you can feel proud or 
deeply concerned about your life choices.<br><br>

<b>Metrics:</b><br>
• <b>⏱️ Total Focus Time:</b> All your hard work, quantified<br>
• <b>✅ Sessions Completed:</b> How often you actually tried<br>
• <b>🔥 Streak:</b> Consecutive focus days<br>
• <b>🎯 Weekly/Monthly Goals:</b> Set targets, feel accomplished<br>
• <b>📊 Weekly Chart:</b> Daily breakdown of focus time<br>
• <b>📈 Productivity Analytics:</b> Trends, patterns, charts<br><br>

<b>Pro tip:</b> Stats update in real-time. 
Refreshing won't make bad numbers better. 
Only actual focus sessions do that. Sorry! 📈"""
    },
    "settings": {
        "title": "⚙ Settings Tab",
        "icon": "⚙",
        "content": """<b>What it does:</b><br>
All the knobs and buttons for power users 
(and people who break things).<br><br>

<b>Features:</b><br>
• <b>👤 User Profile:</b> Switch between users<br>
• <b>🔐 Password:</b> Set one for Strict Mode. Write it down. Lose the paper. Cry.<br>
• <b>🍅 Pomodoro:</b> Customize work/break durations<br>
• <b>💾 Backup/Restore:</b> Save your data before experimenting<br>
• <b>🧹 Emergency Cleanup:</b> The "I broke everything" button<br>
• <b>🎙️ Voice Settings:</b> Pick TTS voice for routines<br>
• <b>🖥️ System Tray:</b> Hide to tray on close<br>
• <b>🚨 Factory Reset:</b> Nuclear option. Think twice.<br><br>

<b>Pro tip:</b> "Emergency Cleanup" removes blocked sites. 
It's for bugs, not for cheating. We're watching. 🔧"""
    },
    "weight": {
        "title": "⚖ Weight Tab",
        "icon": "⚖",
        "content": """<b>What it does:</b><br>
Track your weight over time. The app won't judge. 
(The mirror, however...)<br><br>

<b>Features:</b><br>
• Log daily weight<br>
• Set goal weight (optional guilt trip)<br>
• Pretty charts showing trends<br>
• BMI calculation (for what it's worth)<br>
• Earn coins for consistency!<br><br>

<b>Pro tip:</b> Weight fluctuates 1-2 kg daily from water alone. 
Don't panic. Unless you ate an entire cake. Then maybe a little panic. 🍰"""
    },
    "activity": {
        "title": "🏃 Activity Tab",
        "icon": "🏃",
        "content": """<b>What it does:</b><br>
Log physical activities and earn rewards. 
Yes, walking to the fridge counts (barely).<br><br>

<b>Features:</b><br>
• Log various activities (walking, running, swimming, etc.)<br>
• Track duration and intensity<br>
• Earn coins and XP for moving<br>
• Weekly summaries<br><br>

<b>Pro tip:</b> "Aggressive keyboard typing" is not an activity type. 
We checked. ⌨️"""
    },
    "sleep": {
        "title": "😴 Sleep Tab",
        "icon": "😴",
        "content": """<b>What it does:</b><br>
Track your sleep because apparently we all need reminders 
that 3 AM is not a reasonable bedtime.<br><br>

<b>Features:</b><br>
• Log bedtime and wake time<br>
• Rate sleep quality<br>
• Track disruptions (kids, pets, existential dread...)<br>
• Earn rewards for good sleep habits<br><br>

<b>Pro tip:</b> 7-9 hours is recommended. 
"But I function fine on 4 hours" - No, you don't. 
Your coworkers are just too polite to say it. 💤"""
    },
    "water": {
        "title": "💧 Water Tab",
        "icon": "💧",
        "content": """<b>What it does:</b><br>
Track water intake. Because apparently we need an app 
to remember that drinking water is a thing.<br><br>

<b>Features:</b><br>
• Log glasses of water (max 5/day for safety)<br>
• 2-hour cooldown between logs (to prevent gaming the system)<br>
• Earn rewards for staying hydrated<br>
• Timeline showing when you drank<br><br>

<b>Pro tip:</b> Coffee is not water. 
Energy drinks are not water. 
Beer is definitely not water. 
We're onto you. 🚰"""
    },
    "eye": {
        "title": "👁️ Eyes Tab",
        "icon": "👁",
        "content": """<b>What it does:</b><br>
Guided eye exercises AND breathing routines. 
Your optometrist AND your yoga instructor would be proud.<br><br>

<b>The 2-step routine:</b><br>
1. <b>Gentle Blinks:</b> 5 slow blinks. Close, hold, open. Repeat. Surprisingly relaxing.<br>
2. <b>Far Gaze + Breathing:</b> Look 20+ feet away for 20 seconds while doing:<br>
&nbsp;&nbsp;&nbsp;• 4 seconds inhale (rising bar)<br>
&nbsp;&nbsp;&nbsp;• 6 seconds exhale (falling bar)<br>
3. <b>Done!</b> Earn rewards. Eyes feel less like sandpaper.<br><br>

<b>Pro tip:</b> Voice guidance available! Or sound effects. Or silence, 
if you're in a meeting pretending to pay attention. 👁️👁️"""
    },
    "hero": {
        "title": "🦸 Hero Tab",
        "icon": "🦸",
        "content": """<b>What it does:</b><br>
Your character, equipment, and inventory! 
Yes, we turned productivity into an RPG. You're welcome.<br><br>

<b>Features:</b><br>
• <b>Equip gear</b> to boost your Power level<br>
• <b>Merge duplicates</b> for better gear (3 items → 1 upgraded)<br>
• <b>Set bonuses:</b> Matching items = extra power<br>
• <b>Entity Patrons:</b> Collected entities boost your hero!<br>
• <b>🔍 Analysis button:</b> See exactly how your power is calculated<br>
• <b>Story selection:</b> Choose your adventure theme<br><br>

<b>Pro tip:</b> Use "⚡ Optimize Gear" to auto-equip best items. 
We did the math so you don't have to. ⚔️"""
    },
    "entitidex": {
        "title": "📖 Entitidex Tab",
        "icon": "📖",
        "content": """<b>What it does:</b><br>
Your collection of discovered entities! 
Gotta catch 'em all. Wait, wrong franchise.<br><br>

<b>Features:</b><br>
• View all entities organized by story theme<br>
• See which ones you've encountered (uncollected = silhouettes)<br>
• <b>✨ Active Perks:</b> Entities give permanent bonuses!<br>
• <b>📦 Saved Encounters:</b> Replay any encounter later<br>
• Track completion progress per theme<br><br>

<b>Entity Perks:</b> Each entity gives unique bonuses:<br>
&nbsp;• Extra XP, coins, or Power<br>
&nbsp;• Better merge luck<br>
&nbsp;• Free optimize gear, and more!<br><br>

<b>Pro tip:</b> Collect entities by completing focus sessions. 
The rarer the entity, the better the perk! 🎴"""
    },
    "ai": {
        "title": "🧠 AI Insights Tab",
        "icon": "🧠",
        "content": """<b>What it does:</b><br>
AI-powered productivity analysis. 
It's like having a very judgmental robot coach.<br><br>

<b>Features:</b><br>
• <b>💡 Productivity Insights:</b> AI analyzes your habits<br>
• <b>🏆 Achievements:</b> Unlock trophies for milestones<br>
• <b>🎯 Daily Challenges:</b> Fresh goals every day<br>
• <b>📋 Custom Goals:</b> Set and track your own targets<br>
• <b>📈 AI Statistics:</b> Deep analysis of your patterns<br><br>

<b>Note:</b> Requires AI dependencies to be installed.
Without them, you get a lonely "AI not available" message.<br><br>

<b>Pro tip:</b> The AI knows when you're procrastinating. 
It just doesn't say it out loud. Much. 🤖"""
    },
    "dev": {
        "title": "🛠️ Dev Tab",
        "icon": "🛠️",
        "content": """<b>What it does:</b><br>
Developer cheats and testing tools. 
If you're here, you either know what you're doing 
or you're about to break something.<br><br>

<b>Features:</b><br>
• Generate items (any rarity)<br>
• Add coins and XP<br>
• Reset cooldowns<br>
• Test entity encounters<br>
• Basically: god mode<br><br>

<b>Pro tip:</b> Using these defeats the purpose of the gamification system. 
But we're not your mom. Do what you want. 🔓"""
    },
    "city": {
        "title": "🏰 City Tab",
        "icon": "🏰",
        "content": """<b>What it does:</b><br>
Build your personal city where healthy habits fuel real progress!
Your daily activities literally construct buildings. 
Yes, we gamified hydration. You're welcome.<br><br>

<b>🚀 Quick Start:</b><br>
1. Earn resources through your habits:<br>
&nbsp;&nbsp;• 💧 Log water in Hydration tab (your kidneys approve)<br>
&nbsp;&nbsp;• 🧱 Log weight in Body tab (the scale is not the enemy)<br>
2. Click an empty slot to place a building<br>
3. Keep up your healthy routine!<br>
&nbsp;&nbsp;• 🏃 Activities power construction<br>
&nbsp;&nbsp;• 🎯 Focus sessions complete buildings<br>
4. Enjoy bonuses from completed buildings!<br>
&nbsp;&nbsp;(Your city works for you now. Well deserved.)<br><br>

<b>💰 Resource Types:</b><br>
<b>Stockpile</b> (paid upfront - like a deposit, but fun):<br>
&nbsp;&nbsp;• 💧 <b>Water</b>: Log hydration<br>
&nbsp;&nbsp;• 🧱 <b>Materials</b>: Log weight (hitting goals)<br><br>
<b>Effort</b> (flows automatically - no micromanaging needed):<br>
&nbsp;&nbsp;• 🏃 <b>Activity</b>: Log physical activities<br>
&nbsp;&nbsp;• 🎯 <b>Focus</b>: Complete focus sessions (1 per 30 min)<br><br>

<b>✨ Building Bonuses:</b><br>
• Goldmine: Earn coins when you exercise (more effort = more gold)<br>
• Royal Mint: Earn coins from focus sessions (time is money, literally)<br>
• Power, XP, and merge success bonuses<br>
• Entity encounter and catch rate boosts<br>
• Upgrade buildings for stronger effects!<br>
&nbsp;&nbsp;(More levels = more bragging rights)<br><br>

<b>🔗 Synergies:</b><br>
Collected entities matching a building's theme boost its output!<br>
Normal: +5% | Exceptional ⭐: +10% | Max: +50%<br>
(The entities are surprisingly helpful. Don't ask why.)<br><br>

<b>Pro tip:</b> Only one building can be under construction at a time.
The tiny construction workers have strong union rules. 🏗️"""
    },
}


def _is_help_read(tab_id: str) -> bool:
    """Check if help for this tab has been read."""
    from PySide6.QtCore import QSettings
    settings = QSettings("PersonalLiberty", "HelpStatus")
    return settings.value(f"help_read_{tab_id}", False, type=bool)


def _mark_help_read(tab_id: str) -> None:
    """Mark help for this tab as read."""
    from PySide6.QtCore import QSettings
    settings = QSettings("PersonalLiberty", "HelpStatus")
    settings.setValue(f"help_read_{tab_id}", True)


def create_tab_help_button(tab_id: str, parent: QtWidgets.QWidget = None) -> QtWidgets.QPushButton:
    """Create a styled ? help button for a tab.
    
    Button appearance and placement changes after first read:
    - Unread: Highlighted, larger (28x28), positioned at top
    - Read: Dimmer gray, smaller (20x20), positioned at bottom
    
    Args:
        tab_id: Key in TAB_HELP_CONTENT dict (e.g., "timer", "sites")
        parent: Parent widget
        
    Returns:
        QPushButton configured as help button with 'is_read' property
    """
    is_read = _is_help_read(tab_id)
    
    btn = QtWidgets.QPushButton("?")
    btn.setProperty("is_read", is_read)  # Store read state for layout logic
    
    if is_read:
        # Smaller, dimmer style for read buttons
        btn.setFixedSize(20, 20)
        btn.setToolTip("Help (already read)")
        btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 palette(alternate-base), stop:1 palette(base));
                color: palette(placeholder-text);
                border: 1px solid palette(mid);
                border-radius: 10px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 palette(button), stop:1 palette(alternate-base));
                border-color: palette(placeholder-text);
                color: palette(window-text);
            }
            QPushButton:pressed {
                background: palette(base);
            }
        """)
    else:
        # Bright, prominent style for unread buttons
        btn.setFixedSize(28, 28)
        btn.setToolTip("❓ NEW! Click for help about this tab")
        btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 palette(alternate-base), stop:1 palette(base));
                color: palette(link-visited);
                border: 2px solid palette(link-visited);
                border-radius: 14px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 palette(button), stop:1 #3A3A5A);
                border-color: palette(link);
            }
            QPushButton:pressed {
                background: palette(base);
            }
        """)
    
    btn.setCursor(QtCore.Qt.PointingHandCursor)
    
    def show_help():
        help_data = TAB_HELP_CONTENT.get(tab_id, {})
        if not help_data:
            return
        
        title = help_data.get("title", "Help")
        content = help_data.get("content", "No help available.")
        icon = help_data.get("icon", "❓")
        
        # Mark as read when opened and update button appearance
        was_unread = not _is_help_read(tab_id)
        if was_unread:
            _mark_help_read(tab_id)
        
        # Create custom help dialog
        dialog = TabHelpDialog(parent, title, icon, content, tab_id)
        dialog.exec()
        
        # Update button style to "read" state after dialog closes
        if was_unread:
            btn.setProperty("is_read", True)
            btn.setFixedSize(20, 20)
            btn.setToolTip("Help (already read)")
            btn.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                        stop:0 palette(alternate-base), stop:1 palette(base));
                    color: palette(placeholder-text);
                    border: 1px solid palette(mid);
                    border-radius: 10px;
                    font-size: 12px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                        stop:0 palette(button), stop:1 palette(alternate-base));
                    border-color: palette(placeholder-text);
                    color: palette(window-text);
                }
                QPushButton:pressed {
                    background: palette(base);
                }
            """)
    
    btn.clicked.connect(show_help)
    return btn


class TabHelpDialog(StyledDialog):
    """Dialog for displaying tab help content with sarcastic flair."""
    
    def __init__(
        self,
        parent: Optional[QtWidgets.QWidget] = None,
        title: str = "Help",
        icon: str = "❓",
        content: str = "",
        tab_id: str = "",
    ):
        self._help_content = content
        self._tab_id = tab_id
        super().__init__(
            parent=parent,
            title=title,
            header_icon=icon,
            min_width=420,
            max_width=500,
            modal=True,
        )
    
    def _build_content(self, layout: QtWidgets.QVBoxLayout) -> None:
        """Build the help content area."""
        # Scrollable content area
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMaximumHeight(350)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
        """)
        
        content_widget = QtWidgets.QWidget()
        content_layout = QtWidgets.QVBoxLayout(content_widget)
        content_layout.setContentsMargins(5, 5, 5, 5)
        
        # Help text
        help_label = QtWidgets.QLabel(self._help_content)
        help_label.setWordWrap(True)
        help_label.setStyleSheet("""
            QLabel {
                color: palette(window-text);
                font-size: 12px;
                line-height: 1.5;
                padding: 10px;
                background: palette(base);
                border-radius: 8px;
            }
        """)
        help_label.setTextFormat(QtCore.Qt.RichText)
        content_layout.addWidget(help_label)
        
        # Add note about button relocation if this is first read
        if self._tab_id and not _is_help_read(self._tab_id):
            note_label = QtWidgets.QLabel(
                "<i style='font-size: 11px;'>"
                "💡 The help button will move to the bottom of this tab after you close this dialog."
                "</i>"
            )
            note_label.setWordWrap(True)
            note_label.setTextFormat(QtCore.Qt.RichText)
            note_label.setStyleSheet("color: palette(placeholder-text); padding: 5px; margin-top: 10px;")
            content_layout.addWidget(note_label)
        
        content_layout.addStretch()
        
        scroll.setWidget(content_widget)
        layout.addWidget(scroll)
        
        # Got it button
        layout.addSpacing(10)
        self.add_button_row(layout, [("Got it! 👍", "primary", self.accept)])


def add_help_button_to_header(
    layout: QtWidgets.QHBoxLayout,
    tab_id: str,
    parent: QtWidgets.QWidget = None,
    add_stretch_before: bool = True
) -> QtWidgets.QPushButton:
    """Helper to add a ? button to an existing header row layout.
    
    DEPRECATED: Use add_tab_help_button() instead for automatic top/bottom placement.
    
    Args:
        layout: The QHBoxLayout header row to add to
        tab_id: Key in TAB_HELP_CONTENT
        parent: Parent widget for the dialog
        add_stretch_before: Whether to add stretch before the button
        
    Returns:
        The created help button
    """
    if add_stretch_before:
        layout.addStretch()
    
    btn = create_tab_help_button(tab_id, parent)
    layout.addWidget(btn)
    return btn


def add_tab_help_button(
    tab_layout: QtWidgets.QVBoxLayout,
    tab_id: str,
    parent: QtWidgets.QWidget = None
) -> QtWidgets.QPushButton:
    """Add a help button to a tab layout.
    
    Placement depends on read status:
    - Unread: Top-right of tab (inserted at position 0)
    - Read: Bottom-right of tab (appended at end)
    
    Args:
        tab_layout: The main QVBoxLayout of the tab
        tab_id: Key in TAB_HELP_CONTENT
        parent: Parent widget for the dialog
        
    Returns:
        The created help button
    """
    btn = create_tab_help_button(tab_id, parent)
    is_read = btn.property("is_read")
    
    # Create horizontal layout with stretch to push button right
    help_row = QtWidgets.QHBoxLayout()
    help_row.addStretch()
    help_row.addWidget(btn)
    
    if is_read:
        # Place at bottom for read buttons
        tab_layout.addLayout(help_row)
    else:
        # Place at top for unread buttons
        tab_layout.insertLayout(0, help_row)
    
    return btn
