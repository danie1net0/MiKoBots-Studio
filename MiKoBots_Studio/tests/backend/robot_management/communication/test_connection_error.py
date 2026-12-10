import errno
import json
from pathlib import Path

import pytest
import serial

import backend.core.variables as var
from backend.robot_management.communication.connection_error import (
    connection_failure_message,
    no_answer_message,
)

LANGUAGE_FILE = Path(__file__).resolve().parents[4] / "assets" / "Language" / "en.json"


@pytest.fixture(autouse=True)
def language_data(monkeypatch):
    data = json.loads(LANGUAGE_FILE.read_text(encoding="utf-8"))
    monkeypatch.setattr(var, "LANGUAGE_DATA", data)

    return data


def serial_error(error_number):
    error = serial.SerialException(f"could not open port /dev/ttyUSB0: [Errno {error_number}]")
    error.errno = error_number

    return error


def test_permission_denied_tells_the_user_about_the_dialout_group(language_data):
    message = connection_failure_message("/dev/ttyUSB0", serial_error(errno.EACCES))

    assert message == (
        f"{language_data['message_failed_connection_com']} (/dev/ttyUSB0): "
        f"{language_data['message_failed_connection_com_permission']}"
    )


def test_missing_port_tells_the_user_to_check_the_cable(language_data):
    message = connection_failure_message("/dev/ttyUSB9", serial_error(errno.ENOENT))

    assert message == (
        f"{language_data['message_failed_connection_com']} (/dev/ttyUSB9): "
        f"{language_data['message_failed_connection_com_not_found']}"
    )


def test_busy_port_tells_the_user_another_program_holds_it(language_data):
    message = connection_failure_message("COM3", serial_error(errno.EBUSY))

    assert message == (
        f"{language_data['message_failed_connection_com']} (COM3): "
        f"{language_data['message_failed_connection_com_in_use']}"
    )


def test_unknown_error_number_keeps_the_original_error_text(language_data):
    error = serial_error(errno.EIO)

    message = connection_failure_message("/dev/ttyUSB0", error)

    assert message == f"{language_data['message_failed_connection_com']} (/dev/ttyUSB0): {error}"


def test_error_without_a_number_keeps_the_original_error_text(language_data):
    error = serial.SerialException("something else went wrong")

    message = connection_failure_message("/dev/ttyUSB0", error)

    assert error.errno is None
    assert message == f"{language_data['message_failed_connection_com']} (/dev/ttyUSB0): {error}"


def test_no_answer_tells_the_user_to_check_the_firmware(language_data):
    message = no_answer_message("/dev/ttyUSB0")

    assert message == (
        f"{language_data['message_failed_connection_com']} (/dev/ttyUSB0): "
        f"{language_data['message_failed_connection_com_no_answer']}"
    )


def test_the_real_permission_error_raised_by_pyserial_is_recognised(language_data, tmp_path):
    unreadable_port = tmp_path / "ttyFake"
    unreadable_port.touch(mode=0o000)

    with pytest.raises(serial.SerialException) as raised:
        serial.Serial(str(unreadable_port), baudrate=57600)

    message = connection_failure_message(str(unreadable_port), raised.value)

    assert language_data["message_failed_connection_com_permission"] in message
