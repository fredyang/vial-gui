# SPDX-License-Identifier: GPL-2.0-or-later

from PyQt5.QtCore import QRect, QSize, Qt
from PyQt5.QtWidgets import QPushButton, QLabel, QHBoxLayout

class SquareButton(QPushButton):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.scale = 1.2
        self.label = None
        self.word_wrap = False
        self.fit_text = False
        self.text = ""
        self.text_width_limit = None

    def setRelSize(self, ratio):
        self.scale = ratio
        self.updateGeometry()

    def setWordWrap(self, state):
        self.word_wrap = state
        self.setText(self.text)

    def setFitText(self, state):
        self.fit_text = state
        self.updateGeometry()

    def setTextWidthLimit(self, width):
        self.text_width_limit = width
        self.updateGeometry()

    def sizeHint(self):
        size = int(round(self.fontMetrics().height() * self.scale))
        width = size
        height = size
        if self.fit_text and self.text:
            text_width = max(self.fontMetrics().horizontalAdvance(line) for line in self.text.split("\n"))
            if self.word_wrap and self.text_width_limit:
                content_width = min(text_width, self.text_width_limit)
                text_rect = self.fontMetrics().boundingRect(
                    QRect(0, 0, content_width, 10000),
                    Qt.AlignCenter | Qt.TextWordWrap,
                    self.text,
                )
                width = max(width, min(text_width + 12, self.text_width_limit + 12))
                height = max(height, text_rect.height() + 12)
            else:
                width = max(width, text_width + 12)
        return QSize(width, height)

    # Override setText to facilitate automatic word wrapping
    def setText(self, text):
        self.text = text
        if self.word_wrap:
            super().setText("")
            if self.label is None:
                self.label = QLabel(text, self)
                self.label.setWordWrap(True)
                self.label.setAlignment(Qt.AlignCenter)
                layout = QHBoxLayout(self)
                layout.setContentsMargins(0, 0, 0, 0)
                layout.addWidget(self.label,0,Qt.AlignCenter)
            else:
                self.label.setText(text)
        else:
            if self.label is not None:
                self.label.hide()
                self.label.deleteLater()
            super().setText(text)
        self.updateGeometry()
