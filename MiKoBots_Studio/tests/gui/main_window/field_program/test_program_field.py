import importlib

import pytest
from PyQt5.QtWidgets import QWidget

from gui.main_window.field_program.example_program import EXAMPLE_PROGRAM

program_field_module = importlib.import_module("gui.main_window.field_program")


class WebSettings:
    def setAttribute(self, attribute, enabled):
        pass


class StillWebView(QWidget):
    """ Stands in for the Blockly view, so no browser engine starts in a test. """

    def settings(self):
        return WebSettings()

    def setUrl(self, url):
        pass


@pytest.fixture
def program_field(qt_application, monkeypatch):
    monkeypatch.setattr(program_field_module, "QWebEngineView", StillWebView)

    return program_field_module.ProgramField()


def test_a_new_program_field_starts_with_the_example_program(program_field):
    assert program_field.PROGRAM_TEXT_WIDGET.toPlainText() == EXAMPLE_PROGRAM
