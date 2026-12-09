import json
from pathlib import Path

import pytest

import backend.core.variables as var
from backend.robot_management.communication.device_mismatch import wrong_device_message

LANGUAGE_FILE = Path(__file__).resolve().parents[4] / "assets" / "Language" / "en.json"


@pytest.fixture(autouse=True)
def language_data(monkeypatch):
    data = json.loads(LANGUAGE_FILE.read_text(encoding="utf-8"))
    monkeypatch.setattr(var, "LANGUAGE_DATA", data)

    return data


def test_a_robot_answering_an_io_connection_says_it_is_the_robot(language_data):
    message = wrong_device_message("ROBOT_CONNECTED")

    assert message == language_data["message_robot_instead_of_io"]


def test_an_io_box_answering_a_robot_connection_says_it_is_the_io_module(language_data):
    message = wrong_device_message("IO_CONNECTED")

    assert message == language_data["message_io_instead_of_robot"]


def test_each_board_reports_its_own_direction(language_data):
    """ The bug this replaces was both cases reporting the same one. """
    assert wrong_device_message("ROBOT_CONNECTED") != wrong_device_message("IO_CONNECTED")


def test_a_greeting_that_is_not_a_board_is_not_reported_as_one():
    """ Only the two greetings reach this; anything else is a mistake, not a message. """
    with pytest.raises(KeyError):
        wrong_device_message("home")
