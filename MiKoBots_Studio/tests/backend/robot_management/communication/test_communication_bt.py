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


class PostRecorder:
    """ Stands in for the bridge to the interface thread and keeps what was posted. """

    def __init__(self):
        self.events = []

    def post(self, *event):
        self.events.append(event)


class FakeClient:
    def __init__(self):
        self.disconnected = False

    async def disconnect(self):
        self.disconnected = True


class FoundDevice:
    def __init__(self, name):
        self.name = name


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


@pytest.fixture
def posted(monkeypatch):
    recorder = PostRecorder()
    monkeypatch.setattr(communication_bt, "interface_events", recorder)

    return recorder.events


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


def test_a_finished_home_is_posted_to_the_interface(posted):
    device = talker(ROBOT=True)

    read(device, b"home")

    assert device.robot_home is True
    assert posted == [("request_robot_home_button_color", True)]


def test_the_state_of_the_tool_is_posted_to_the_interface(posted):
    device = talker(ROBOT=True)

    read(device, b"Tool state HIGH")
    read(device, b"Tool state LOW")

    assert posted == [("request_set_tool_state", True), ("request_set_tool_state", False)]


def test_the_state_of_an_input_is_posted_to_the_interface(posted):
    device = talker(ROBOT=True)

    read(device, b"Input 2 1")
    read(device, b"Input 2 0")

    assert posted == [
        ("request_set_io_state_input", 2, True),
        ("request_set_io_state_input", 2, False),
    ]


def test_a_position_is_stored_and_posted_to_the_interface(monkeypatch, posted):
    monkeypatch.setattr(var, "NUMBER_OF_JOINTS", 3)
    monkeypatch.setattr(var, "NAME_JOINTS", ["J1", "J2", "J3"])
    monkeypatch.setattr(var, "NAME_AXIS", ["X", "Y", "Z"])
    monkeypatch.setattr(var, "UNIT_JOINT", ["deg", "deg", "deg"])
    monkeypatch.setattr(var, "UNIT_AXIS", ["mm", "mm", "mm"])
    monkeypatch.setattr(var, "POS_JOINT", [0, 0, 0])
    monkeypatch.setattr(var, "POS_AXIS", [0, 0, 0])
    monkeypatch.setattr(var, "TOOL_POS", 0)
    device = talker(ROBOT=True)

    read(device, b"POS: X 1.5 J2 20 G 5")

    assert var.POS_AXIS == [1.5, 0, 0]
    assert var.POS_JOINT == [0, 20.0, 0]
    assert var.TOOL_POS == 5.0
    assert len(posted) == 21
    assert posted[0] == ("request_set_tool_pos", 0)
    assert posted[-3:] == [
        ("request_set_tool_pos", 5.0),
        ("request_label_pos_joint", [0, 20.0, 0], ["J1", "J2", "J3"], ["deg", "deg", "deg"]),
        ("request_label_pos_axis", [1.5, 0, 0], ["X", "Y", "Z"], ["mm", "mm", "mm"]),
    ]


def test_disconnecting_a_robot_posts_both_of_its_buttons_as_off(posted):
    device = talker(ROBOT=True)
    device.connect = True
    device.client_bt = FakeClient()

    asyncio.run(device._Disconnect())

    assert device.client_bt.disconnected is True
    assert device.connect is False
    assert device.robot_home is False
    assert posted == [
        ("request_robot_connect_button_color", False),
        ("request_robot_home_button_color", False),
    ]


def test_disconnecting_an_io_module_posts_its_button_as_off(posted):
    device = talker(IO=True)
    device.client_bt = FakeClient()

    asyncio.run(device._Disconnect())

    assert posted == [("request_io_connect_button_color", False)]


def test_the_named_devices_of_a_scan_are_posted_to_the_interface(monkeypatch, posted):
    named = FoundDevice("MiKo mini")

    async def discover():
        return [FoundDevice(None), named]

    monkeypatch.setattr(communication_bt.BleakScanner, "discover", discover)

    asyncio.run(talker()._ScanForDevices())

    assert posted == [("request_bt_channels", [named])]
