import sys
import types

import pytest

from gui.main_window.field_program.example_program import EXAMPLE_PROGRAM


class RecordingMove:
    """ Stands in for the robot library, with the number of joints of the arm under test. """

    number_of_joints = None
    jogs = None

    def JogJoint(self, position, speed, acceleration):
        RecordingMove.jogs.append((position, speed, acceleration))


@pytest.fixture
def robot_library(monkeypatch):
    library = types.ModuleType("robot_library")
    library.Move = RecordingMove
    monkeypatch.setitem(sys.modules, "robot_library", library)
    monkeypatch.setattr(RecordingMove, "jogs", [])

    return library


def run_example_on_an_arm_with(number_of_joints, monkeypatch):
    monkeypatch.setattr(RecordingMove, "number_of_joints", number_of_joints)
    exec(EXAMPLE_PROGRAM, {})

    return RecordingMove.jogs


def test_the_example_is_the_program_a_new_file_starts_with():
    assert EXAMPLE_PROGRAM == (
        "from robot_library import Move\n"
        "\n"
        "robot = Move()\n"
        "\n"
        "still_joints = [0] * (robot.number_of_joints - 1)\n"
        "\n"
        "robot.JogJoint([10] + still_joints, 50, 50)\n"
        "robot.JogJoint([-10] + still_joints, 50, 50)\n"
    )


def test_the_example_swings_the_first_joint_of_a_three_joint_arm_and_back(robot_library, monkeypatch):
    jogs = run_example_on_an_arm_with(3, monkeypatch)

    assert jogs == [([10, 0, 0], 50, 50), ([-10, 0, 0], 50, 50)]


def test_the_example_fits_a_six_joint_arm(robot_library, monkeypatch):
    jogs = run_example_on_an_arm_with(6, monkeypatch)

    assert jogs == [([10, 0, 0, 0, 0, 0], 50, 50), ([-10, 0, 0, 0, 0, 0], 50, 50)]
