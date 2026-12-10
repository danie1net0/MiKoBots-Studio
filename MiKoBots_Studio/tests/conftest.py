import os

import pytest


@pytest.fixture(scope="session")
def qt_application():
    """ A screenless Qt application, so widget tests need no display. """
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    from PyQt5.QtWidgets import QApplication

    application = QApplication.instance()

    if application:
        return application

    return QApplication([])
