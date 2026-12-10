import asyncio
import json
from pathlib import Path

import pytest

import backend.core.variables as var
from backend.robot_management.communication import communication_bt
from backend.robot_management.communication.communication_bt import TalkThroughBT

LANGUAGE_FILE = Path(__file__).resolve().parents[4] / "assets" / "Language" / "en.json"


class FakeClock:
    """ Keeps the connection timeout from making the test wait four seconds. """

    def __init__(self):
        self.seconds = 0.0

    def time(self):
        self.seconds += 1.0

        return self.seconds

    def sleep(self, seconds):
        pass


@pytest.fixture(autouse=True)
def language_data(monkeypatch):
    data = json.loads(LANGUAGE_FILE.read_text(encoding="utf-8"))
    monkeypatch.setattr(var, "LANGUAGE_DATA", data)

    return data


@pytest.fixture
def shown_errors(monkeypatch):
    messages = []
    monkeypatch.setattr(communication_bt, "ErrorMessage", messages.append)

    return messages


def talker(**wanted):
    """ The real __init__ starts a thread and an event loop, which no test needs. """
    device = TalkThroughBT.__new__(TalkThroughBT)
    device.ROBOT = wanted.get("ROBOT", False)
    device.IO = wanted.get("IO", False)
    device.connect = False
    device.busy = False
    device.wrong_device = None
    device.loop = None
    device.disconnected = False

    def disconnect():
        device.disconnected = True

    device.Disconnect = disconnect

    return device


def read(device, data):
    asyncio.run(device.ReadData(None, data))


def test_an_io_box_answering_a_robot_connection_is_recorded(language_data):
    device = talker(ROBOT=True)

    read(device, b"IO_CONNECTED\n")

    assert device.wrong_device == language_data["message_io_instead_of_robot"]
    assert device.disconnected is True
    assert device.connect is False


def test_a_robot_answering_an_io_connection_is_recorded(language_data):
    device = talker(IO=True)

    read(device, b"ROBOT_CONNECTED\n")

    assert device.wrong_device == language_data["message_robot_instead_of_io"]
    assert device.disconnected is True


def test_the_board_that_was_asked_for_connects(language_data):
    device = talker(ROBOT=True)

    read(device, b"ROBOT_CONNECTED\n")

    assert device.connect is True
    assert device.wrong_device is None
    assert device.disconnected is False


def test_connecting_reports_the_board_that_answered_instead(monkeypatch, shown_errors, language_data, capsys):
    device = talker(ROBOT=True)
    monkeypatch.setattr(communication_bt, "time", FakeClock())
    monkeypatch.setattr(
        communication_bt.asyncio,
        "run_coroutine_threadsafe",
        lambda coroutine, loop: coroutine.close() or read(device, b"IO_CONNECTED\n"),
    )
    published = []
    monkeypatch.setattr(communication_bt.event_manager, "publish", lambda *arguments: published.append(arguments))

    device.Connect("AA:BB:CC:DD:EE:FF")

    assert shown_errors == [language_data["message_io_instead_of_robot"]]
    assert capsys.readouterr().out == f"{language_data['message_io_instead_of_robot']}\n"
    assert published == []


def test_connecting_to_a_silent_board_reports_nothing(monkeypatch, shown_errors):
    device = talker(ROBOT=True)
    monkeypatch.setattr(communication_bt, "time", FakeClock())
    monkeypatch.setattr(communication_bt.asyncio, "run_coroutine_threadsafe", lambda coroutine, loop: coroutine.close())

    device.Connect("AA:BB:CC:DD:EE:FF")

    assert device.wrong_device is None
    assert shown_errors == []
