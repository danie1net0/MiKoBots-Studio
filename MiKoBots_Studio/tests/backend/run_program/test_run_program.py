import importlib
import json
import sys
from pathlib import Path

import pytest

import backend.core.variables as var

# The package binds the name run_program to an instance, which shadows the module.
run_program_module = importlib.import_module("backend.run_program.run_program")

LANGUAGE_FILE = Path(__file__).resolve().parents[3] / "assets" / "Language" / "en.json"
TEXT_PROGRAM = "robot.JogJoint([10, 0, 0], 50, 50)"


class Desk:
    """ Stands in for the windows and devices the runner asks before it starts a program. """

    def __init__(self):
        self.simulation_enabled = False
        self.robot_connected = False
        self.io_connected = False
        self.blockly_program = False
        self.error_messages = []
        self.published = []
        self.executed = []

    def publish(self, event_name, *arguments):
        self.published.append(event_name)
        answers = {
            "request_get_program_type": [self.blockly_program],
            "request_program_field_get": [TEXT_PROGRAM],
        }

        return answers.get(event_name, [None])


@pytest.fixture
def desk(monkeypatch):
    desk = Desk()
    language_data = json.loads(LANGUAGE_FILE.read_text(encoding="utf-8"))

    monkeypatch.setattr(var, "LANGUAGE_DATA", language_data)
    monkeypatch.setattr(run_program_module, "check_simulation_on", lambda: desk.simulation_enabled)
    monkeypatch.setattr(run_program_module, "connect_robot_check", lambda: desk.robot_connected)
    monkeypatch.setattr(run_program_module, "connect_io_check", lambda: desk.io_connected)
    monkeypatch.setattr(run_program_module, "ErrorMessage", desk.error_messages.append)
    monkeypatch.setattr(run_program_module.event_manager, "publish", desk.publish)

    return desk


@pytest.fixture
def runner(qt_application, desk, monkeypatch):
    # The runner takes over the standard output; this hands it back when the test ends.
    monkeypatch.setattr(sys, "stdout", sys.stdout)
    runner = run_program_module.RunProgram()
    monkeypatch.setattr(runner, "execute_script", desk.executed.append)

    return runner


def wait_for_the_program(runner):
    runner.script_thread.join(timeout=5)


def test_run_simulation_without_the_simulation_enabled_says_so(runner, desk, capsys):
    desk.robot_connected = True

    runner.RunScript(True)

    assert desk.error_messages == ["Error: The simulation is not enabled, tick Enable simulation first"]
    assert capsys.readouterr().out == "Error: The simulation is not enabled, tick Enable simulation first\n"
    assert runner.script_thread is None


def test_run_on_the_robot_without_a_connection_says_so(runner, desk):
    desk.simulation_enabled = True

    runner.RunScript(False)

    assert desk.error_messages == ["Error: The robot is not connected"]
    assert runner.script_thread is None


def test_a_second_run_is_refused_while_a_program_runs(runner, desk):
    desk.robot_connected = True
    runner.program_running = True

    runner.RunScript(False)

    assert desk.error_messages == ["Error: Program is already running"]
    assert runner.script_thread is None


def test_run_simulation_executes_the_text_program(runner, desk):
    desk.simulation_enabled = True

    runner.RunScript(True)
    wait_for_the_program(runner)

    assert desk.executed == [TEXT_PROGRAM]
    assert desk.error_messages == []
    assert runner.script_thread.name == "run script"


def test_run_executes_the_program_with_only_the_io_box_connected(runner, desk):
    desk.io_connected = True

    runner.RunScript(False)
    wait_for_the_program(runner)

    assert desk.executed == [TEXT_PROGRAM]


def test_run_executes_the_program_with_only_the_robot_connected(runner, desk):
    desk.robot_connected = True

    runner.RunScript(False)
    wait_for_the_program(runner)

    assert desk.executed == [TEXT_PROGRAM]


def test_a_blockly_program_is_requested_from_the_blockly_editor(runner, desk):
    desk.robot_connected = True
    desk.blockly_program = True

    runner.RunScript(False)

    assert desk.published == ["request_get_program_type", "request_get_blockly_code"]
    assert runner.script_thread is None
