#!/usr/bin/env python3
"""
PrettyJSON - A desktop JSON validator and formatter
"""

import sys
import json
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QPlainTextEdit, QLabel, QFrame, QFileDialog,
    QStyleFactory
)
from PyQt6.QtCore import Qt, QRegularExpression, QRect, QSize, QEvent
from PyQt6.QtGui import (
    QFont, QSyntaxHighlighter, QTextCharFormat, QColor, QPalette,
    QAction, QKeySequence, QIcon, QTextCursor, QPainter, QPixmap, QPen
)


def is_dark_theme(app):
    """Detect if the system is using a dark theme."""
    palette = app.palette()
    bg_color = palette.color(QPalette.ColorRole.Window)
    # Calculate luminance
    luminance = (0.299 * bg_color.red() + 0.587 * bg_color.green() + 0.114 * bg_color.blue()) / 255
    return luminance < 0.5


class JsonHighlighter(QSyntaxHighlighter):
    """Syntax highlighter for JSON with different colors for keys, values, etc."""

    def __init__(self, parent=None, dark_mode=True):
        super().__init__(parent)
        self._formats = {}
        self._dark_mode = dark_mode
        self._setup_formats()

    def set_dark_mode(self, dark_mode):
        """Update the color scheme for dark/light mode."""
        self._dark_mode = dark_mode
        self._setup_formats()
        self.rehighlight()

    def _setup_formats(self):
        if self._dark_mode:
            colors = {
                'key': "#56B6C2",       # Cyan
                'string': "#98C379",    # Green
                'number': "#D19A66",    # Orange
                'keyword': "#C678DD",   # Purple
                'brace': "#E06C75",     # Red
                'punctuation': "#ABB2BF"  # Gray
            }
        else:
            colors = {
                'key': "#0550AE",       # Blue
                'string': "#0A3069",    # Dark blue
                'number': "#953800",    # Brown/Orange
                'keyword': "#8250DF",   # Purple
                'brace': "#CF222E",     # Red
                'punctuation': "#57606A"  # Gray
            }

        # Keys (property names)
        key_format = QTextCharFormat()
        key_format.setForeground(QColor(colors['key']))
        key_format.setFontWeight(QFont.Weight.Bold)
        self._formats['key'] = key_format

        # String values
        string_format = QTextCharFormat()
        string_format.setForeground(QColor(colors['string']))
        self._formats['string'] = string_format

        # Numbers
        number_format = QTextCharFormat()
        number_format.setForeground(QColor(colors['number']))
        self._formats['number'] = number_format

        # Boolean and null
        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor(colors['keyword']))
        keyword_format.setFontWeight(QFont.Weight.Bold)
        self._formats['keyword'] = keyword_format

        # Braces and brackets
        brace_format = QTextCharFormat()
        brace_format.setForeground(QColor(colors['brace']))
        brace_format.setFontWeight(QFont.Weight.Bold)
        self._formats['brace'] = brace_format

        # Colon and comma
        punctuation_format = QTextCharFormat()
        punctuation_format.setForeground(QColor(colors['punctuation']))
        self._formats['punctuation'] = punctuation_format

    def highlightBlock(self, text):
        # Pattern for keys (property names before colon)
        key_pattern = QRegularExpression(r'"([^"\\]|\\.)*"\s*(?=:)')
        match_iter = key_pattern.globalMatch(text)
        while match_iter.hasNext():
            match = match_iter.next()
            self.setFormat(match.capturedStart(), match.capturedLength(), self._formats['key'])

        # Pattern for string values (strings not followed by colon)
        string_pattern = QRegularExpression(r'"([^"\\]|\\.)*"')
        match_iter = string_pattern.globalMatch(text)
        while match_iter.hasNext():
            match = match_iter.next()
            start = match.capturedStart()
            length = match.capturedLength()
            after = text[start + length:].lstrip()
            if not after.startswith(':'):
                self.setFormat(start, length, self._formats['string'])

        # Numbers
        number_pattern = QRegularExpression(r'\b-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?\b')
        match_iter = number_pattern.globalMatch(text)
        while match_iter.hasNext():
            match = match_iter.next()
            self.setFormat(match.capturedStart(), match.capturedLength(), self._formats['number'])

        # Keywords (true, false, null)
        keyword_pattern = QRegularExpression(r'\b(true|false|null)\b')
        match_iter = keyword_pattern.globalMatch(text)
        while match_iter.hasNext():
            match = match_iter.next()
            self.setFormat(match.capturedStart(), match.capturedLength(), self._formats['keyword'])

        # Braces and brackets
        brace_pattern = QRegularExpression(r'[\[\]{}]')
        match_iter = brace_pattern.globalMatch(text)
        while match_iter.hasNext():
            match = match_iter.next()
            self.setFormat(match.capturedStart(), match.capturedLength(), self._formats['brace'])

        # Colons and commas
        punct_pattern = QRegularExpression(r'[:,]')
        match_iter = punct_pattern.globalMatch(text)
        while match_iter.hasNext():
            match = match_iter.next()
            self.setFormat(match.capturedStart(), match.capturedLength(), self._formats['punctuation'])


class LineNumberArea(QWidget):
    """Widget for displaying line numbers."""

    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor

    def sizeHint(self):
        return QSize(self.editor.line_number_area_width(), 0)

    def paintEvent(self, event):
        self.editor.line_number_area_paint_event(event)


class JsonEditor(QPlainTextEdit):
    """Custom text editor with JSON highlighting and line numbers."""

    def __init__(self, dark_mode=True, parent=None):
        super().__init__(parent)
        self.dark_mode = dark_mode
        self._setup_editor()
        self.highlighter = JsonHighlighter(self.document(), dark_mode)

        # Line number area
        self.line_number_area = LineNumberArea(self)
        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.update_line_number_area_width(0)

    def _setup_editor(self):
        font = QFont("JetBrains Mono, Fira Code, Consolas, Monaco, monospace")
        font.setPointSize(11)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.setFont(font)
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(' ') * 4)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)

    def line_number_area_width(self):
        digits = len(str(max(1, self.blockCount())))
        space = 20 + self.fontMetrics().horizontalAdvance('9') * digits
        return space

    def update_line_number_area_width(self, _):
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def update_line_number_area(self, rect, dy):
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(0, rect.y(), self.line_number_area.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self.update_line_number_area_width(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        cr = self.contentsRect()
        self.line_number_area.setGeometry(QRect(cr.left(), cr.top(), self.line_number_area_width(), cr.height()))

    def line_number_area_paint_event(self, event):
        painter = QPainter(self.line_number_area)

        # Background
        if self.dark_mode:
            painter.fillRect(event.rect(), QColor("#181825"))
            text_color = QColor("#6C7086")
        else:
            painter.fillRect(event.rect(), QColor("#F6F8FA"))
            text_color = QColor("#656D76")

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = round(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + round(self.blockBoundingRect(block).height())

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                painter.setPen(text_color)
                painter.drawText(0, top, self.line_number_area.width() - 8,
                                self.fontMetrics().height(), Qt.AlignmentFlag.AlignRight, number)
            block = block.next()
            top = bottom
            bottom = top + round(self.blockBoundingRect(block).height())
            block_number += 1

    def set_dark_mode(self, dark_mode):
        """Update the color scheme for dark/light mode."""
        self.dark_mode = dark_mode
        self.highlighter.set_dark_mode(dark_mode)
        self.line_number_area.update()


class PrettyJsonApp(QMainWindow):
    """Main application window."""

    def __init__(self, dark_mode=True):
        super().__init__()
        self.dark_mode = dark_mode
        self.setWindowTitle("PrettyJSON - JSON Validator & Formatter")
        self.setMinimumSize(900, 600)

        # Set icon
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets/prettyjson.svg")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self._setup_ui()
        self._setup_menu()
        self._apply_style()

    def changeEvent(self, event):
        """Handle system theme changes."""
        if event.type() == QEvent.Type.PaletteChange:
            app = QApplication.instance()
            if app:
                new_dark_mode = is_dark_theme(app)
                if new_dark_mode != self.dark_mode:
                    self._update_theme(new_dark_mode)
        super().changeEvent(event)

    def _update_theme(self, dark_mode):
        """Update all theme-dependent elements."""
        self.dark_mode = dark_mode
        self._apply_style()
        self.editor.set_dark_mode(dark_mode)

        # Update icon button colors
        icon_color = QColor("#CDD6F4") if dark_mode else QColor("#24292F")
        self.copy_btn.setIcon(self._create_copy_icon(icon_color))
        self.clear_btn.setIcon(self._create_clear_icon(icon_color))

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Header
        header = QLabel("PrettyJSON")
        header.setObjectName("header")
        layout.addWidget(header)

        # Subtitle
        subtitle = QLabel("Validate and format your JSON with style")
        subtitle.setObjectName("subtitle")
        layout.addWidget(subtitle)

        # Button bar
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        self.validate_btn = QPushButton("Validate")
        self.validate_btn.setObjectName("validateBtn")
        self.validate_btn.clicked.connect(self.validate_json)

        self.minify_btn = QPushButton("Minify")
        self.minify_btn.setObjectName("secondaryBtn")
        self.minify_btn.clicked.connect(self.minify_json)

        btn_layout.addWidget(self.validate_btn)
        btn_layout.addWidget(self.minify_btn)
        btn_layout.addStretch()

        # Icon-only buttons on the right (outlined)
        icon_color = QColor("#CDD6F4") if self.dark_mode else QColor("#24292F")

        self.copy_btn = QPushButton()
        self.copy_btn.setIcon(self._create_copy_icon(icon_color))
        self.copy_btn.setObjectName("outlinedBtn")
        self.copy_btn.setToolTip("Copy to clipboard")
        self.copy_btn.clicked.connect(self.copy_to_clipboard)

        self.clear_btn = QPushButton()
        self.clear_btn.setIcon(self._create_clear_icon(icon_color))
        self.clear_btn.setObjectName("outlinedBtn")
        self.clear_btn.setToolTip("Clear editor")
        self.clear_btn.clicked.connect(self.clear_editor)

        btn_layout.addWidget(self.copy_btn)
        btn_layout.addWidget(self.clear_btn)

        layout.addLayout(btn_layout)

        # Editor
        self.editor = JsonEditor(self.dark_mode)
        self.editor.setPlaceholderText("Paste your JSON here...")
        layout.addWidget(self.editor, 1)

        # Status bar
        self.status_frame = QFrame()
        self.status_frame.setObjectName("statusFrame")
        status_layout = QHBoxLayout(self.status_frame)
        status_layout.setContentsMargins(12, 8, 12, 8)

        self.status_icon = QLabel()
        self.status_icon.setObjectName("statusIcon")

        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("statusLabel")

        self.line_count_label = QLabel("Lines: 0")
        self.line_count_label.setObjectName("lineCount")

        status_layout.addWidget(self.status_icon)
        status_layout.addWidget(self.status_label)
        status_layout.addStretch()
        status_layout.addWidget(self.line_count_label)

        layout.addWidget(self.status_frame)

        self.editor.textChanged.connect(self._update_line_count)
        self.editor.textChanged.connect(self._clear_error_highlight)

    def _create_copy_icon(self, color):
        """Create a copy/clipboard icon."""
        pixmap = QPixmap(24, 24)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(color)
        pen.setWidth(2)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        # Back rectangle
        painter.drawRoundedRect(3, 3, 12, 12, 2, 2)
        # Front rectangle
        painter.drawRoundedRect(9, 9, 12, 12, 2, 2)
        painter.end()
        return QIcon(pixmap)

    def _create_clear_icon(self, color):
        """Create an X/clear icon."""
        pixmap = QPixmap(24, 24)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(color)
        pen.setWidth(2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        # X shape
        painter.drawLine(6, 6, 18, 18)
        painter.drawLine(18, 6, 6, 18)
        painter.end()
        return QIcon(pixmap)

    def _setup_menu(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu("&File")

        open_action = QAction("&Open...", self)
        open_action.setShortcut(QKeySequence.StandardKey.Open)
        open_action.triggered.connect(self.open_file)
        file_menu.addAction(open_action)

        save_action = QAction("&Save As...", self)
        save_action.setShortcut(QKeySequence.StandardKey.SaveAs)
        save_action.triggered.connect(self.save_file)
        file_menu.addAction(save_action)

        file_menu.addSeparator()

        quit_action = QAction("&Quit", self)
        quit_action.setShortcut(QKeySequence.StandardKey.Quit)
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        edit_menu = menubar.addMenu("&Edit")

        validate_action = QAction("&Validate", self)
        validate_action.setShortcut("Ctrl+Return")
        validate_action.triggered.connect(self.validate_json)
        edit_menu.addAction(validate_action)

        minify_action = QAction("&Minify", self)
        minify_action.setShortcut("Ctrl+M")
        minify_action.triggered.connect(self.minify_json)
        edit_menu.addAction(minify_action)

    def _apply_style(self):
        if self.dark_mode:
            self.setStyleSheet("""
                QMainWindow {
                    background-color: #1E1E2E;
                }
                QWidget {
                    background-color: #1E1E2E;
                    color: #CDD6F4;
                }
                QMenuBar {
                    background-color: #181825;
                    color: #CDD6F4;
                    border-bottom: 1px solid #313244;
                    padding: 4px;
                }
                QMenuBar::item:selected {
                    background-color: #45475A;
                    border-radius: 4px;
                }
                QMenu {
                    background-color: #181825;
                    color: #CDD6F4;
                    border: 1px solid #313244;
                    border-radius: 8px;
                    padding: 4px;
                }
                QMenu::item {
                    padding: 6px 24px;
                    border-radius: 4px;
                }
                QMenu::item:selected {
                    background-color: #45475A;
                }
                #header {
                    font-size: 28px;
                    font-weight: bold;
                    color: #89B4FA;
                    padding: 0;
                    margin: 0;
                }
                #subtitle {
                    font-size: 14px;
                    color: #6C7086;
                    padding: 0;
                    margin-bottom: 8px;
                }
                QPushButton {
                    padding: 10px 20px;
                    border-radius: 8px;
                    font-size: 13px;
                    font-weight: bold;
                    border: none;
                }
                #validateBtn {
                    background-color: #89B4FA;
                    color: #1E1E2E;
                    padding: 10px 24px;
                }
                #validateBtn:hover {
                    background-color: #B4BEFE;
                }
                #validateBtn:pressed {
                    background-color: #74C7EC;
                }
                #secondaryBtn {
                    background-color: #313244;
                    color: #CDD6F4;
                }
                #secondaryBtn:hover {
                    background-color: #45475A;
                }
                #secondaryBtn:pressed {
                    background-color: #585B70;
                }
                #outlinedBtn {
                    background-color: transparent;
                    border: 1px solid #45475A;
                    padding: 8px 12px;
                    border-radius: 6px;
                }
                #outlinedBtn:hover {
                    background-color: #313244;
                    border-color: #6C7086;
                }
                #outlinedBtn:pressed {
                    background-color: #45475A;
                }
                QPlainTextEdit {
                    background-color: #181825;
                    color: #CDD6F4;
                    border: 2px solid #313244;
                    border-radius: 12px;
                    padding: 16px;
                    selection-background-color: #45475A;
                }
                QPlainTextEdit:focus {
                    border-color: #89B4FA;
                }
                #statusFrame {
                    background-color: #181825;
                    border: 1px solid #313244;
                    border-radius: 8px;
                }
                #statusIcon {
                    font-size: 12px;
                    color: #6C7086;
                    background-color: transparent;
                }
                #statusLabel {
                    font-size: 13px;
                    color: #CDD6F4;
                    background-color: transparent;
                }
                #lineCount {
                    font-size: 12px;
                    color: #6C7086;
                    background-color: transparent;
                }
                QScrollBar:vertical {
                    background-color: #181825;
                    width: 12px;
                    border-radius: 6px;
                }
                QScrollBar::handle:vertical {
                    background-color: #45475A;
                    border-radius: 6px;
                    min-height: 30px;
                }
                QScrollBar::handle:vertical:hover {
                    background-color: #585B70;
                }
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                    height: 0;
                }
                QScrollBar:horizontal {
                    background-color: #181825;
                    height: 12px;
                    border-radius: 6px;
                }
                QScrollBar::handle:horizontal {
                    background-color: #45475A;
                    border-radius: 6px;
                    min-width: 30px;
                }
                QScrollBar::handle:horizontal:hover {
                    background-color: #585B70;
                }
                QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                    width: 0;
                }
            """)
        else:
            self.setStyleSheet("""
                QMainWindow {
                    background-color: #FFFFFF;
                }
                QWidget {
                    background-color: #FFFFFF;
                    color: #24292F;
                }
                QMenuBar {
                    background-color: #F6F8FA;
                    color: #24292F;
                    border-bottom: 1px solid #D0D7DE;
                    padding: 4px;
                }
                QMenuBar::item:selected {
                    background-color: #D0D7DE;
                    border-radius: 4px;
                }
                QMenu {
                    background-color: #FFFFFF;
                    color: #24292F;
                    border: 1px solid #D0D7DE;
                    border-radius: 8px;
                    padding: 4px;
                }
                QMenu::item {
                    padding: 6px 24px;
                    border-radius: 4px;
                }
                QMenu::item:selected {
                    background-color: #F3F4F6;
                }
                #header {
                    font-size: 28px;
                    font-weight: bold;
                    color: #0550AE;
                    padding: 0;
                    margin: 0;
                }
                #subtitle {
                    font-size: 14px;
                    color: #656D76;
                    padding: 0;
                    margin-bottom: 8px;
                }
                QPushButton {
                    padding: 10px 20px;
                    border-radius: 8px;
                    font-size: 13px;
                    font-weight: bold;
                    border: none;
                }
                #validateBtn {
                    background-color: #1A7F37;
                    color: #FFFFFF;
                    padding: 10px 24px;
                }
                #validateBtn:hover {
                    background-color: #2DA44E;
                }
                #validateBtn:pressed {
                    background-color: #116329;
                }
                #secondaryBtn {
                    background-color: #F3F4F6;
                    color: #24292F;
                    border: 1px solid #D0D7DE;
                }
                #secondaryBtn:hover {
                    background-color: #E8E8E8;
                }
                #secondaryBtn:pressed {
                    background-color: #D0D7DE;
                }
                #outlinedBtn {
                    background-color: transparent;
                    border: 1px solid #D0D7DE;
                    padding: 8px 12px;
                    border-radius: 6px;
                }
                #outlinedBtn:hover {
                    background-color: #F3F4F6;
                    border-color: #AFB8C1;
                }
                #outlinedBtn:pressed {
                    background-color: #E8E8E8;
                }
                QPlainTextEdit {
                    background-color: #F6F8FA;
                    color: #24292F;
                    border: 2px solid #D0D7DE;
                    border-radius: 12px;
                    padding: 16px;
                    selection-background-color: #B6E3FF;
                }
                QPlainTextEdit:focus {
                    border-color: #0969DA;
                }
                #statusFrame {
                    background-color: #F6F8FA;
                    border: 1px solid #D0D7DE;
                    border-radius: 8px;
                }
                #statusIcon {
                    font-size: 12px;
                    color: #656D76;
                    background-color: transparent;
                }
                #statusLabel {
                    font-size: 13px;
                    color: #24292F;
                    background-color: transparent;
                }
                #lineCount {
                    font-size: 12px;
                    color: #656D76;
                    background-color: transparent;
                }
                QScrollBar:vertical {
                    background-color: #F6F8FA;
                    width: 12px;
                    border-radius: 6px;
                }
                QScrollBar::handle:vertical {
                    background-color: #D0D7DE;
                    border-radius: 6px;
                    min-height: 30px;
                }
                QScrollBar::handle:vertical:hover {
                    background-color: #AFB8C1;
                }
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                    height: 0;
                }
                QScrollBar:horizontal {
                    background-color: #F6F8FA;
                    height: 12px;
                    border-radius: 6px;
                }
                QScrollBar::handle:horizontal {
                    background-color: #D0D7DE;
                    border-radius: 6px;
                    min-width: 30px;
                }
                QScrollBar::handle:horizontal:hover {
                    background-color: #AFB8C1;
                }
                QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                    width: 0;
                }
            """)

    def _update_line_count(self):
        lines = self.editor.document().blockCount()
        self.line_count_label.setText(f"Lines: {lines}")

    def _set_status(self, message, status_type="info"):
        if self.dark_mode:
            colors = {
                "success": "#A6E3A1",
                "error": "#F38BA8",
                "info": "#6C7086",
                "warning": "#F9E2AF"
            }
        else:
            colors = {
                "success": "#1A7F37",
                "error": "#CF222E",
                "info": "#656D76",
                "warning": "#9A6700"
            }
        color = colors.get(status_type, colors["info"])
        self.status_icon.setStyleSheet(f"color: {color};")
        self.status_icon.setText("\u25cf")
        self.status_label.setText(message)

    def validate_json(self):
        """Validate and auto-format JSON."""
        text = self.editor.toPlainText().strip()
        if not text:
            self._set_status("Please enter some JSON to validate", "warning")
            return

        # Clear any previous error highlighting
        self._clear_error_highlight()

        try:
            parsed = json.loads(text)
            # Auto-format on successful validation
            formatted = json.dumps(parsed, indent=4, ensure_ascii=False)
            self.editor.setPlainText(formatted)
            self._set_status("Valid JSON - formatted!", "success")
        except json.JSONDecodeError as e:
            self._highlight_error(e.lineno, e.colno)
            self._set_status(f"Invalid JSON: {e.msg} at line {e.lineno}, column {e.colno}", "error")

    def _clear_error_highlight(self):
        """Clear error highlighting from editor."""
        self.editor.setExtraSelections([])

    def _highlight_error(self, line, col):
        """Highlight the line with error and show indicator at exact column."""
        from PyQt6.QtWidgets import QTextEdit

        selections = []

        # Create cursor for line highlight
        line_cursor = self.editor.textCursor()
        line_cursor.movePosition(QTextCursor.MoveOperation.Start)
        for _ in range(line - 1):
            line_cursor.movePosition(QTextCursor.MoveOperation.NextBlock)

        # Line background highlight
        line_cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
        line_cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)

        line_selection = QTextEdit.ExtraSelection()
        line_bg = QColor("#F38BA8") if self.dark_mode else QColor("#FFCDD2")
        line_bg.setAlpha(40)
        line_selection.format.setBackground(line_bg)
        line_selection.format.setProperty(QTextCharFormat.Property.FullWidthSelection, True)
        line_selection.cursor = line_cursor
        selections.append(line_selection)

        # Column indicator - highlight the specific character with underline
        col_cursor = self.editor.textCursor()
        col_cursor.movePosition(QTextCursor.MoveOperation.Start)
        for _ in range(line - 1):
            col_cursor.movePosition(QTextCursor.MoveOperation.NextBlock)
        col_cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)

        # Move to error column
        block_length = col_cursor.block().length()
        target_col = min(col - 1, block_length - 1) if block_length > 0 else 0
        for _ in range(target_col):
            col_cursor.movePosition(QTextCursor.MoveOperation.NextCharacter)

        # Select one character (or position at end if at line end)
        if col_cursor.position() < col_cursor.block().position() + block_length - 1:
            col_cursor.movePosition(QTextCursor.MoveOperation.NextCharacter, QTextCursor.MoveMode.KeepAnchor)
        else:
            # At end of line, just mark the position
            col_cursor.movePosition(QTextCursor.MoveOperation.PreviousCharacter)
            col_cursor.movePosition(QTextCursor.MoveOperation.NextCharacter, QTextCursor.MoveMode.KeepAnchor)

        col_selection = QTextEdit.ExtraSelection()
        error_color = QColor("#F38BA8") if self.dark_mode else QColor("#CF222E")
        col_selection.format.setBackground(error_color)
        col_selection.format.setForeground(QColor("#FFFFFF") if self.dark_mode else QColor("#FFFFFF"))
        col_selection.format.setFontWeight(QFont.Weight.Bold)
        col_selection.format.setUnderlineStyle(QTextCharFormat.UnderlineStyle.WaveUnderline)
        col_selection.format.setUnderlineColor(error_color)
        col_selection.cursor = col_cursor
        selections.append(col_selection)

        self.editor.setExtraSelections(selections)

        # Position cursor at error column
        cursor = self.editor.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        for _ in range(line - 1):
            cursor.movePosition(QTextCursor.MoveOperation.NextBlock)
        cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
        for _ in range(target_col):
            cursor.movePosition(QTextCursor.MoveOperation.NextCharacter)

        self.editor.setTextCursor(cursor)
        self.editor.ensureCursorVisible()

    def minify_json(self):
        text = self.editor.toPlainText().strip()
        if not text:
            self._set_status("Please enter some JSON to minify", "warning")
            return

        try:
            parsed = json.loads(text)
            minified = json.dumps(parsed, separators=(',', ':'), ensure_ascii=False)
            self.editor.setPlainText(minified)
            self._set_status("JSON minified!", "success")
        except json.JSONDecodeError as e:
            self._set_status(f"Invalid JSON: {e.msg} at line {e.lineno}, column {e.colno}", "error")

    def clear_editor(self):
        self.editor.clear()
        self._set_status("Ready", "info")

    def copy_to_clipboard(self):
        text = self.editor.toPlainText()
        if text:
            QApplication.clipboard().setText(text)
            self._set_status("Copied to clipboard!", "success")
        else:
            self._set_status("Nothing to copy", "warning")

    def open_file(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, "Open JSON File", "",
            "JSON Files (*.json);;All Files (*)"
        )
        if filename:
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    self.editor.setPlainText(f.read())
                self._set_status(f"Opened: {filename}", "success")
            except Exception as e:
                self._set_status(f"Error opening file: {e}", "error")

    def save_file(self):
        filename, _ = QFileDialog.getSaveFileName(
            self, "Save JSON File", "",
            "JSON Files (*.json);;All Files (*)"
        )
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(self.editor.toPlainText())
                self._set_status(f"Saved: {filename}", "success")
            except Exception as e:
                self._set_status(f"Error saving file: {e}", "error")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("PrettyJSON")
    app.setOrganizationName("PrettyJSON")

    # Set app icon
    icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets/prettyjson.svg")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    # Detect system theme
    dark_mode = is_dark_theme(app)

    window = PrettyJsonApp(dark_mode)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
