# SPDX-License-Identifier: GPL-2.0-or-later
import os

import traceback

from PyQt5 import QtWidgets, QtCore
from PyQt5.QtCore import pyqtSignal

import sys
import json

from main_window import MainWindow


# http://timlehr.com/python-exception-hooks-with-qt-message-box/
from util import init_logger

window = None


def _focused_clipboard_widget():
    return QtWidgets.QApplication.focusWidget()


def on_browser_clipboard_copy():
    widget = _focused_clipboard_widget()
    if widget is not None and hasattr(widget, "copy"):
        widget.copy()


def on_browser_clipboard_cut():
    widget = _focused_clipboard_widget()
    if widget is not None and hasattr(widget, "cut"):
        widget.cut()


def on_browser_clipboard_sync(text):
    QtWidgets.QApplication.clipboard().setText(text)


def on_browser_clipboard_paste(text):
    on_browser_clipboard_sync(text)
    widget = _focused_clipboard_widget()
    if widget is not None and hasattr(widget, "paste"):
        widget.paste()


def on_qt_clipboard_changed():
    import vialglue
    vialglue.clipboard_write(QtWidgets.QApplication.clipboard().text())

def show_exception_box(log_msg):
    if QtWidgets.QApplication.instance() is not None:
        global errorbox

        errorbox = QtWidgets.QMessageBox()
        errorbox.setText(log_msg)
        errorbox.setModal(True)
        errorbox.show()


class UncaughtHook(QtCore.QObject):
    _exception_caught = pyqtSignal(object)

    def __init__(self, *args, **kwargs):
        super(UncaughtHook, self).__init__(*args, **kwargs)

        # this registers the exception_hook() function as hook with the Python interpreter
        sys._excepthook = sys.excepthook
        sys.excepthook = self.exception_hook

        # connect signal to execute the message box function always on main thread
        self._exception_caught.connect(show_exception_box)

    def exception_hook(self, exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            # ignore keyboard interrupt to support console applications
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
        else:
            log_msg = '\n'.join([''.join(traceback.format_tb(exc_traceback)),
                                 '{0}: {1}'.format(exc_type.__name__, exc_value)])

            # trigger message box show
            self._exception_caught.emit(log_msg)
        sys._excepthook(exc_type, exc_value, exc_traceback)


def web_get_resource(name):
    return "/usr/local/" + name


def main(app):
    font = app.font()
    font.setPointSize(10)
    app.setFont(font)

    app.get_resource = web_get_resource
    with open(app.get_resource("build_settings.json"), "r") as inf:
        app.build_settings = json.loads(inf.read())
    qt_exception_hook = UncaughtHook()
    app.clipboard().dataChanged.connect(on_qt_clipboard_changed)

    # Not sure of the best way to do this.
    global window
    window = MainWindow(app)
    window.show()

    app.processEvents()
