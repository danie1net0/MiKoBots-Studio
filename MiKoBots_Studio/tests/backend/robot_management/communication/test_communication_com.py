import errno
import json
import threading
from pathlib import Path

import pytest
import serial

import backend.core.variables as var
from backend.core.event_manager import event_manager
from backend.core.interface_events import InterfaceEvents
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


ROBOT_DISCONNECTED = [
    ("request_robot_connect_button_color", False),
    ("request_robot_home_button_color", False),
]


class PostRecorder:
    """ Stands in for the bridge to the interface thread and keeps what was posted. """

    def __init__(self):
        self.events = []

    def post(self, *event):
        self.events.append(event)


def port_answering(lines):
    port = GreetingPort(b"")
    port.lines = list(lines)

    return port


def read_from_robot(lines, **wanted):
    """ Runs the reader, on the spot, over the lines a board answered. """
    talker = TalkThroughCOM(**wanted)
    talker.com_ser = port_answering(lines)

    talker.ReadDate()

    return talker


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
def posted(monkeypatch):
    recorder = PostRecorder()
    monkeypatch.setattr(communication_com, "interface_events", recorder)

    return recorder.events


@pytest.fixture
def reading_connection(monkeypatch, posted):
    """ Runs the real reader, on the spot, against a port that answers one greeting. """
    monkeypatch.setattr(communication_com, "time", FakeClock())
    monkeypatch.setattr(communication_com, "threading", FakeThreading)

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


def test_disconnecting_a_robot_posts_both_of_its_buttons_as_off(posted):
    talker = TalkThroughCOM(ROBOT=True)
    talker.connect = True

    talker.DisConnect()

    assert talker.connect is False
    assert posted == ROBOT_DISCONNECTED


def test_disconnecting_an_io_module_posts_its_button_as_off(posted):
    talker = TalkThroughCOM(IO=True)

    talker.DisConnect()

    assert posted == [("request_io_connect_button_color", False)]


def test_a_reader_that_finds_the_port_closed_posts_the_disconnection(posted):
    talker = read_from_robot([], ROBOT=True)

    assert talker.connect is False
    assert posted == ROBOT_DISCONNECTED


def test_a_finished_home_is_posted_to_the_interface(posted):
    read_from_robot([b"home\n"], ROBOT=True)

    assert posted == [("request_robot_home_button_color", True)] + ROBOT_DISCONNECTED


def test_the_state_of_the_tool_is_posted_to_the_interface(posted):
    read_from_robot([b"Tool state HIGH\n", b"Tool state LOW\n"], ROBOT=True)

    assert posted == [("request_set_tool_state", True), ("request_set_tool_state", False)] + ROBOT_DISCONNECTED


def test_the_state_of_an_input_is_posted_to_the_interface(posted):
    read_from_robot([b"Input 2 1\n", b"Input 2 0\n"], ROBOT=True)

    assert posted == [
        ("request_set_io_state_input", 2, True),
        ("request_set_io_state_input", 2, False),
    ] + ROBOT_DISCONNECTED


def test_a_position_is_stored_and_posted_to_the_interface(monkeypatch, posted):
    monkeypatch.setattr(var, "NUMBER_OF_JOINTS", 3)
    monkeypatch.setattr(var, "NAME_JOINTS", ["J1", "J2", "J3"])
    monkeypatch.setattr(var, "NAME_AXIS", ["X", "Y", "Z"])
    monkeypatch.setattr(var, "UNIT_JOINT", ["deg", "deg", "deg"])
    monkeypatch.setattr(var, "UNIT_AXIS", ["mm", "mm", "mm"])
    monkeypatch.setattr(var, "POS_JOINT", [0, 0, 0])
    monkeypatch.setattr(var, "POS_AXIS", [0, 0, 0])
    monkeypatch.setattr(var, "TOOL_POS", 0)

    read_from_robot([b"POS: X 1.5 J2 20 G 5\n"], ROBOT=True)

    position_events = posted[:-2]

    assert var.POS_AXIS == [1.5, 0, 0]
    assert var.POS_JOINT == [0, 20.0, 0]
    assert var.TOOL_POS == 5.0
    assert len(position_events) == 21
    assert position_events[0] == ("request_set_tool_pos", 0)
    assert position_events[-3:] == [
        ("request_set_tool_pos", 5.0),
        ("request_label_pos_joint", [0, 20.0, 0], ["J1", "J2", "J3"], ["deg", "deg", "deg"]),
        ("request_label_pos_axis", [1.5, 0, 0], ["X", "Y", "Z"], ["mm", "mm", "mm"]),
    ]


def test_a_port_closed_under_the_reader_repaints_the_buttons_on_the_interface_thread(qt_application, monkeypatch):
    repainted = []

    def listener_of(button):
        return lambda state: repainted.append((button, state, threading.get_ident()))

    monkeypatch.setitem(event_manager.subscribers, "request_robot_connect_button_color", [listener_of("connect")])
    monkeypatch.setitem(event_manager.subscribers, "request_robot_home_button_color", [listener_of("home")])
    monkeypatch.setattr(communication_com, "interface_events", InterfaceEvents())
    reader = threading.Thread(target=read_from_robot, args=([],), kwargs={"ROBOT": True})

    reader.start()
    reader.join()

    assert repainted == []

    qt_application.processEvents()

    assert repainted == [
        ("connect", False, threading.get_ident()),
        ("home", False, threading.get_ident()),
    ]
