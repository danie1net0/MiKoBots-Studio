"""The firmware moves by whole steps, so it has to know where they left the joint.

The header is compiled here against a board that only counts steps.
"""

import subprocess
from pathlib import Path

import pytest

FIRMWARE_FOLDER = Path("MiKoBots firmware") / "ESP32_robot_controller"
BOARD = Path(__file__).with_name("motor_move_board.cpp")
STEPS_PER_DEGREE = 71.6667
NEVER_STOP = -1
LONGEST_WAIT_IN_SECONDS = 10


def firmware():
    """ The folder of the firmware, looked for upwards: mutmut runs a copy of the tests. """
    folders = [parent / FIRMWARE_FOLDER for parent in Path(__file__).resolve().parents]

    return next(folder for folder in folders if folder.is_dir())


@pytest.fixture(scope="module")
def board(tmp_path_factory):
    program = tmp_path_factory.mktemp("firmware") / "motor_move_board"
    subprocess.run(
        ["g++", "-w", "-I", str(firmware()), "-o", str(program), str(BOARD)],
        check=True,
    )

    return program


def moves(board, targets, loops_before_stop=NEVER_STOP):
    """ Where the board says the joint is after each target, and the steps it really took. """
    arguments = [str(board), str(STEPS_PER_DEGREE), str(loops_before_stop)]
    printed = subprocess.run(
        arguments + [str(target) for target in targets],
        capture_output=True,
        text=True,
        check=True,
        timeout=LONGEST_WAIT_IN_SECONDS,
    ).stdout

    reports = []

    for line in printed.splitlines():
        end, start, steps = line.split()
        reports.append((float(end), float(start), int(steps)))

    return reports


def assert_board_knows_where_the_joint_is(reports):
    for end, start, steps in reports:
        assert end == pytest.approx(steps / STEPS_PER_DEGREE, abs=1e-4)
        assert start == pytest.approx(end, abs=1e-4)


def test_short_moves_do_not_lose_the_fraction_of_a_step(board):
    targets = [index * 0.52 for index in range(1, 101)]
    reports = moves(board, targets)

    assert_board_knows_where_the_joint_is(reports)
    assert reports[-1][2] == round(52 * STEPS_PER_DEGREE)


def test_going_and_coming_back_ends_where_it_started(board):
    reports = moves(board, [10, 0, -10, 0])

    assert [steps for _, _, steps in reports] == [717, 0, -717, 0]
    assert_board_knows_where_the_joint_is(reports)


def test_takes_the_nearest_step(board):
    assert [steps for _, _, steps in moves(board, [0.025])] == [2]
    assert [steps for _, _, steps in moves(board, [-0.025])] == [-2]


def test_a_single_step_is_a_move_too(board):
    reports = moves(board, [0.01, -0.01])

    assert [steps for _, _, steps in reports] == [1, -1]
    assert_board_knows_where_the_joint_is(reports)


def test_a_move_shorter_than_half_a_step_leaves_the_joint_where_it_was(board):
    assert moves(board, [0.005]) == [(0.0, 0.0, 0)]


def test_a_stopped_move_ends_where_the_steps_ended(board):
    reports = moves(board, [10], loops_before_stop=100)

    # the loop under way finishes before the stop is seen
    assert reports[0][2] == 101
    assert_board_knows_where_the_joint_is(reports)
