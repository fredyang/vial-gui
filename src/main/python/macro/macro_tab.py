# SPDX-License-Identifier: GPL-2.0-or-later
import json

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import QPushButton, QGridLayout, QHBoxLayout, QToolButton, QVBoxLayout, \
    QWidget, QMenu, QScrollArea, QFrame, QLabel, QPlainTextEdit

from keycodes.keycodes import Keycode
from macro.macro_action import ActionTap
from macro.macro_action_ui import ActionTextUI, ActionTapUI, ui_action, tag_to_action
from macro.macro_line import MacroLine
from protocol.constants import VIAL_PROTOCOL_EXT_MACROS
from tabbed_keycodes import keycode_filter_masked
from util import tr, make_scrollable


class MacroTab(QVBoxLayout):

    changed = pyqtSignal()
    record = pyqtSignal(object, bool)
    record_stop = pyqtSignal()
    description_changed = pyqtSignal(str)

    def __init__(self, parent, enable_recorder):
        super().__init__()

        self.parent = parent

        self.lines = []
        self.applying_source = False

        self.container = QGridLayout()

        self.lbl_description = QLabel(tr("MacroRecorder", "Description:"))
        self.txt_description = QPlainTextEdit()
        self.txt_description.setMaximumHeight(90)
        self.txt_description.textChanged.connect(
            lambda: self.description_changed.emit(self.description())
        )

        menu_record = QMenu()
        menu_record.addAction(tr("MacroRecorder", "Append to current"))\
            .triggered.connect(lambda: self.record.emit(self, True))
        menu_record.addAction(tr("MacroRecorder", "Replace everything"))\
            .triggered.connect(lambda: self.record.emit(self, False))

        self.btn_record = QPushButton(tr("MacroRecorder", "Record macro"))
        self.btn_record.setMenu(menu_record)
        if not enable_recorder:
            self.btn_record.hide()

        self.btn_record_stop = QPushButton(tr("MacroRecorder", "Stop recording"))
        self.btn_record_stop.clicked.connect(lambda: self.record_stop.emit())
        self.btn_record_stop.hide()

        self.btn_add = QToolButton()
        self.btn_add.setText(tr("MacroRecorder", "Add action"))
        self.btn_add.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.btn_add.clicked.connect(self.on_add)

        self.btn_tap_enter = QToolButton()
        self.btn_tap_enter.setText(tr("MacroRecorder", "Tap Enter"))
        self.btn_tap_enter.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.btn_tap_enter.clicked.connect(self.on_tap_enter)

        self.lbl_source = QLabel(tr("MacroRecorder", "Macro source (JSON):"))
        self.txt_source = QPlainTextEdit()
        self.txt_source.setMaximumHeight(150)
        self.txt_source.textChanged.connect(self.on_source_edited)

        self.lbl_source_error = QLabel()
        self.lbl_source_error.setStyleSheet("QLabel { color: red; }")

        self.btn_apply_source = QToolButton()
        self.btn_apply_source.setText(tr("MacroRecorder", "Apply"))
        self.btn_apply_source.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.btn_apply_source.clicked.connect(self.on_apply_source)

        source_buttons = QHBoxLayout()
        source_buttons.addWidget(self.btn_apply_source)
        source_buttons.addWidget(self.lbl_source_error)
        source_buttons.addStretch()

        layout_buttons = QHBoxLayout()
        layout_buttons.addWidget(self.btn_add)
        layout_buttons.addWidget(self.btn_tap_enter)
        layout_buttons.addWidget(self.btn_record)
        layout_buttons.addWidget(self.btn_record_stop)
        layout_buttons.addStretch()

        vbox = QVBoxLayout()
        vbox.addLayout(self.container)
        vbox.addSpacing(8)
        vbox.addLayout(layout_buttons)
        vbox.addStretch()

        self.addWidget(self.lbl_description)
        self.addWidget(self.txt_description)
        self.addWidget(make_scrollable(vbox))
        self.addWidget(self.lbl_source)
        self.addWidget(self.txt_source)
        self.addLayout(source_buttons)

        self.refresh_source()

    def description(self):
        return self.txt_description.toPlainText().strip()

    def set_description(self, description):
        self.txt_description.blockSignals(True)
        self.txt_description.setPlainText(description)
        self.txt_description.blockSignals(False)

    def add_action(self, act):
        if self.parent.keyboard.vial_protocol < VIAL_PROTOCOL_EXT_MACROS:
            act.set_keycode_filter(keycode_filter_masked)
        line = MacroLine(self, act)
        line.changed.connect(self.on_change)
        self.lines.append(line)
        line.insert(len(self.lines) - 1)
        self.on_change()

    def on_add(self):
        self.add_action(ActionTextUI(self.container))

    def on_remove(self, obj):
        for line in self.lines:
            if line == obj:
                line.remove()
                line.delete()
        self.lines.remove(obj)
        for line in self.lines:
            line.remove()
        for x, line in enumerate(self.lines):
            line.insert(x)
        self.on_change()

    def clear(self):
        for line in self.lines[:]:
            self.on_remove(line)

    def on_move(self, obj, offset):
        if offset == 0:
            return
        index = self.lines.index(obj)
        if index + offset < 0 or index + offset >= len(self.lines):
            return
        other = self.lines.index(self.lines[index + offset])
        self.lines[index].remove()
        self.lines[other].remove()
        self.lines[index], self.lines[other] = self.lines[other], self.lines[index]
        self.lines[index].insert(index)
        self.lines[other].insert(other)
        self.on_change()

    def refresh_source(self):
        macro_text = json.dumps([act.save() for act in self.actions()], indent=2)
        self.txt_source.blockSignals(True)
        self.txt_source.setPlainText(macro_text)
        self.txt_source.blockSignals(False)
        self.btn_apply_source.setEnabled(False)
        self.lbl_source_error.clear()

    def on_source_edited(self):
        self.btn_apply_source.setEnabled(True)
        self.lbl_source_error.clear()

    def on_apply_source(self):
        try:
            macro_load = json.loads(self.txt_source.toPlainText() or "[]")
            if not isinstance(macro_load, list):
                raise ValueError(tr("MacroRecorder", "Macro source must be a JSON array"))

            actions = []
            for act in macro_load:
                if not isinstance(act, list) or not act or act[0] not in tag_to_action:
                    raise ValueError(tr("MacroRecorder", "Unknown or malformed macro action"))
                obj = tag_to_action[act[0]]()
                obj.restore(act)
                actions.append(obj)
        except (TypeError, ValueError, IndexError, KeyError, RuntimeError) as error:
            self.lbl_source_error.setText(str(error))
            return

        self.applying_source = True
        self.clear()
        for obj in actions:
            self.add_action(ui_action[type(obj)](self.container, obj))
        self.applying_source = False
        self.refresh_source()
        self.changed.emit()

    def on_change(self):
        if self.applying_source:
            return
        self.refresh_source()
        self.changed.emit()

    def on_tap_enter(self):
        self.add_action(ActionTapUI(self.container, ActionTap(["KC_ENTER"])))

    def pre_record(self):
        self.btn_record.hide()
        self.btn_add.hide()
        self.btn_tap_enter.hide()
        self.txt_source.setEnabled(False)
        self.btn_apply_source.setEnabled(False)
        self.btn_record_stop.show()

    def post_record(self):
        self.btn_record.show()
        self.btn_add.show()
        self.btn_tap_enter.show()
        self.txt_source.setEnabled(True)
        self.refresh_source()
        self.btn_record_stop.hide()

    def actions(self):
        return [line.action.act for line in self.lines]
