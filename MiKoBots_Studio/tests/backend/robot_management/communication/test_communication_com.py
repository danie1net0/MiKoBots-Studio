import errno
import json
from pathlib import Path

import pytest
import serial

import backend.core.variables as var
from backend.robot_management.communication import communication_com
from backend.robot_management.communication.communication_com import TalkThroughCOM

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


class FakePort:
    def __init__(self):
        self.dtr = None
        self.closed = False

    def setRTS(self, value):
        pass

    def close(self):
        self.closed = True


class GreetingPort(FakePort):
    """ Answers the reader with one greeting, then reads as closed so it stops. """

    def __init__(self, greeting):
        super().__init__()
        self.lines = [greeting]
        self.is_open = True

    def readline(self):
        if not self.lines:
            self.is_open = False

            return b""

        return self.lines.pop(0)

    def close(self):
        super().close()
        self.is_open = False


@pytest.fixture(autouse=True)
def language_data(monkeypatch):
    data = json.loads(LANGUAGE_FILE.read_text(encoding="utf-8"))
    monkeypatch.setattr(var, "LANGUAGE_DATA", data)

    return data


@pytest.fixture
def shown_errors(monkeypatch):
    messages = []
    monkeypatch.setattr(communication_com, "ErrorMessage", messages.append)

    return messages


class ImmediateThread:
    """ Runs the reader on the spot, so the test never races with it. """

    def __init__(self, target):
        self.target = target

    def start(self):
        self.target()


class FakeThreading:
    Thread = ImmediateThread


@pytest.fixture
def silent_reader(monkeypatch):
    monkeypatch.setattr(TalkThroughCOM, "ReadDate", lambda self: None)
    monkeypatch.setattr(communication_com, "time", FakeClock())


@pytest.fixture
def answering_robot(monkeypatch):
    def answer(talker):
        talker.connect = True

    monkeypatch.setattr(TalkThroughCOM, "ReadDate", answer)
    monkeypatch.setattr(communication_com, "time", FakeClock())
    monkeypatch.setattr(communication_com, "threading", FakeThreading)

    published = []
    monkeypatch.setattr(
        communication_com.event_manager,
        "publish",
        lambda name, value: published.append((name, value)),
    )

    sent = []
    for step in ["SendToolFrame", "SendSettingsRobot", "SendSettingsIO"]:
        monkeypatch.setattr(TalkThroughCOM, step, lambda self, name=step: sent.append(name))

    return published, sent


def test_permission_denied_is_reported_with_its_reason(monkeypatch, shown_errors, language_data):
    def refuse_to_open(port, baudrate):
        error = serial.SerialException(f"could not open port {port}")
        error.errno = errno.EACCES

        raise error

    monkeypatch.setattr(serial, "Serial", refuse_to_open)
    talker = TalkThroughCOM(ROBOT=True)

    talker.Connect("/dev/ttyUSB0")

    assert talker.connect is False
    assert shown_errors == [
        f"{language_data['message_failed_connection_com']} (/dev/ttyUSB0): "
        f"{language_data['message_failed_connection_com_permission']}"
    ]


def test_a_silent_robot_is_reported_and_the_port_is_closed(monkeypatch, shown_errors, silent_reader, language_data):
    port = FakePort()
    monkeypatch.setattr(serial, "Serial", lambda port_name, baudrate: port)
    talker = TalkThroughCOM(ROBOT=True)

    talker.Connect("/dev/ttyUSB0")

    assert talker.connect is False
    assert port.closed is True
    assert shown_errors == [
        f"{language_data['message_failed_connection_com']} (/dev/ttyUSB0): "
        f"{language_data['message_failed_connection_com_no_answer']}"
    ]


def test_a_robot_that_answers_gets_its_settings(monkeypatch, shown_errors, answering_robot):
    published, sent = answering_robot
    monkeypatch.setattr(serial, "Serial", lambda port_name, baudrate: FakePort())
    talker = TalkThroughCOM(ROBOT=True)

    talker.Connect("/dev/ttyUSB0", settings="robot settings")

    assert talker.connect is True
    assert talker.wrong_device is None
    assert talker.settings == "robot settings"
    assert published == [("request_robot_connect_button_color", True)]
    assert sent == ["SendToolFrame", "SendSettingsRobot"]
    assert shown_errors == []


def test_an_io_module_that_answers_gets_its_settings(monkeypatch, shown_errors, answering_robot, capsys):
    published, sent = answering_robot
    monkeypatch.setattr(serial, "Serial", lambda port_name, baudrate: FakePort())
    talker = TalkThroughCOM(IO=True)

    talker.Connect("/dev/ttyUSB0", settings="io settings")

    assert talker.connect is True
    assert published == [("request_io_connect_button_color", True)]
    assert sent == ["SendSettingsIO"]
    assert capsys.readouterr().out == "Send IO settings\n"
    assert shown_errors == []


@pytest.fixture
def reading_connection(monkeypatch):
    """ Runs the real reader, on the spot, against a port that answers one greeting. """
    monkeypatch.setattr(communication_com, "time", FakeClock())
    monkeypatch.setattr(communication_com, "threading", FakeThreading)
    monkeypatch.setattr(communication_com.event_manager, "publish", lambda *arguments: None)

    def connect_to(greeting, **wanted):
        port = GreetingPort(greeting)
        monkeypatch.setattr(serial, "Serial", lambda port_name, baudrate: port)
        talker = TalkThroughCOM(**wanted)

        talker.Connect("/dev/ttyUSB0")

        return talker, port

    return connect_to


def test_an_io_box_answering_a_robot_connection_says_so(reading_connection, shown_errors, language_data):
    talker, port = reading_connection(b"IO_CONNECTED\n", ROBOT=True)

    assert talker.connect is False
    assert port.closed is True
    assert shown_errors == [language_data["message_io_instead_of_robot"]]


def test_a_robot_answering_an_io_connection_says_so(reading_connection, shown_errors, language_data):
    talker, _ = reading_connection(b"ROBOT_CONNECTED\n", IO=True)

    assert talker.connect is False
    assert shown_errors == [language_data["message_robot_instead_of_io"]]


def test_a_new_attempt_does_not_report_the_board_of_the_previous_one(reading_connection, shown_errors, language_data):
    talker, _ = reading_connection(b"IO_CONNECTED\n", ROBOT=True)

    talker.Connect("/dev/ttyUSB0")

    assert talker.wrong_device is None
    assert shown_errors == [
        language_data["message_io_instead_of_robot"],
        f"{language_data['message_failed_connection_com']} (/dev/ttyUSB0): "
        f"{language_data['message_failed_connection_com_no_answer']}",
    ]


def test_report_failure_prints_the_message_and_drops_the_connection(shown_errors, capsys):
    talker = TalkThroughCOM(ROBOT=True)
    talker.connect = True

    talker.ReportFailure("port is on fire")

    assert talker.connect is False
    assert capsys.readouterr().out == "port is on fire\n"
    assert shown_errors == ["port is on fire"]
