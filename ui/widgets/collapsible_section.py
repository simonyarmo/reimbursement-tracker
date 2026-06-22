from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QFrame


class CollapsibleSection(QWidget):
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self._title = title

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._toggle_btn = QPushButton(f"▼  {title}")
        self._toggle_btn.setCheckable(True)
        self._toggle_btn.setChecked(True)
        self._toggle_btn.setStyleSheet(
            "QPushButton { text-align: left; padding: 6px 10px; font-weight: bold; "
            "background: #e8eaf0; border: none; border-radius: 4px; }"
            "QPushButton:hover { background: #d0d4e0; }"
        )
        self._toggle_btn.clicked.connect(self._on_toggle)

        self._content = QFrame()
        self._content.setFrameShape(QFrame.Shape.StyledPanel)
        self._content_layout = QVBoxLayout(self._content)
        self._content_layout.setContentsMargins(10, 8, 10, 8)

        layout.addWidget(self._toggle_btn)
        layout.addWidget(self._content)

    def _on_toggle(self, checked: bool):
        arrow = "▼" if checked else "▶"
        self._toggle_btn.setText(f"{arrow}  {self._title}")
        self._content.setVisible(checked)

    def content_layout(self) -> QVBoxLayout:
        return self._content_layout
