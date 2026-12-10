import pytest
from PyQt5.QtGui import QShowEvent

from gui.windows import connect_device


class FakePort:
    def __init__(self, device, hwid, description):
        self.device = device
        self.hwid = hwid
        self.description = description

    def __str__(self):
        return f"{self.device} - {self.description}"


ROBOT = FakePort("/dev/ttyUSB0", "USB VID:PID=10C4:EA60", "CP2102 USB to UART Bridge Controller")
UNUSED_STUB = FakePort("/dev/ttyS0", "n/a", "n/a")


@pytest.fixture
def window(qt_application, monkeypatch):
    monkeypatch.setattr(connect_device.list_ports, "comports", lambda: [UNUSED_STUB, ROBOT])
    opened_window = connect_device.ConnectDevice("ROBOT")

    yield opened_window

    opened_window.deleteLater()


def test_the_list_is_empty_until_the_window_is_opened(window):
    assert window.port_list == []
    assert window.list_com.count() == 0


def test_scanning_puts_the_robot_before_the_unused_stubs(window):
    window.refresh_ports()

    assert window.port_list == ["/dev/ttyUSB0", "/dev/ttyS0"]
    assert window.list_com.item(0).text() == "/dev/ttyUSB0 - CP2102 USB to UART Bridge Controller"
    assert window.list_com.item(1).text() == "/dev/ttyS0 - n/a"


def test_opening_the_window_scans_without_pressing_the_button(window):
    window.showEvent(QShowEvent())

    assert window.port_list == ["/dev/ttyUSB0", "/dev/ttyS0"]
    assert window.list_com.count() == 2


def test_opening_the_window_again_does_not_double_the_list(window):
    window.showEvent(QShowEvent())
    window.showEvent(QShowEvent())

    assert window.port_list == ["/dev/ttyUSB0", "/dev/ttyS0"]
    assert window.list_com.count() == 2
