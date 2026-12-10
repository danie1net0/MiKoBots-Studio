import importlib
import json

import pytest

from backend.core.event_manager import event_manager
from backend.robot_management.robot_settings.robot_settings import RobotSettings
from backend.robot_management.robot_settings.switch_polarity import (
    NORMALLY_CLOSED,
    NORMALLY_OPEN,
    SWITCH_TYPE_KEY,
)

NUMBER_OF_JOINTS = 3

# The package binds the name robot_settings to an instance, which shadows the module.
robot_settings_module = importlib.import_module("backend.robot_management.robot_settings.robot_settings")


def stored_settings(switch_types=None):
    settings = {}
    settings["Set_number_of_joints"] = [str(NUMBER_OF_JOINTS), ""]
    settings["Set_extra_joint"] = [0, ""]
    settings["Set_dh_par"] = [[["0"] * 4] * NUMBER_OF_JOINTS, ""]
    settings["Set_switch_pin"] = [["13", "12", "14"], ""]

    if switch_types:
        settings[SWITCH_TYPE_KEY] = switch_types

    return settings


def open_profile(tmp_path, monkeypatch, settings):
    profile = {}
    profile["Name"] = "robot 0"
    profile["Settings"] = settings
    profile["3Dfiles"] = []
    profile["Tools"] = []

    profile_file = tmp_path / "settings.json"
    profile_file.write_text(json.dumps(profile))

    monkeypatch.setattr(robot_settings_module, "get_file_path", lambda path: str(profile_file))

    manager = RobotSettings()
    manager.robots = [["robot 0"]]
    manager.selected_robot = 0

    return manager.GetRobotSettings()[0]


def test_profile_saved_without_the_switch_type_opens_as_normally_open(tmp_path, monkeypatch):
    opened = open_profile(tmp_path, monkeypatch, stored_settings())

    assert opened[SWITCH_TYPE_KEY] == [[NORMALLY_OPEN] * NUMBER_OF_JOINTS, ""]


def test_profile_that_stores_the_switch_type_keeps_it(tmp_path, monkeypatch):
    stored = [[NORMALLY_CLOSED, NORMALLY_CLOSED, NORMALLY_OPEN], ""]

    opened = open_profile(tmp_path, monkeypatch, stored_settings(stored))

    assert opened[SWITCH_TYPE_KEY] == stored


def test_opening_a_profile_keeps_the_switch_pins(tmp_path, monkeypatch):
    opened = open_profile(tmp_path, monkeypatch, stored_settings())

    assert opened["Set_switch_pin"] == [["13", "12", "14"], ""]


def test_a_new_robot_is_born_with_the_switch_type_of_every_joint(tmp_path, monkeypatch):
    monkeypatch.setattr(
        robot_settings_module,
        "get_file_path",
        lambda path: str(tmp_path / path.lstrip("/")),
    )
    monkeypatch.setattr(event_manager, "publish", lambda *arguments: None)

    manager = RobotSettings()
    manager.selected_robot = 0

    manager.CreateNewRobot()

    assert manager.robots[0][1][SWITCH_TYPE_KEY] == [[NORMALLY_OPEN] * 6, ""]


def test_the_switch_type_of_a_new_robot_is_saved_in_its_profile(tmp_path, monkeypatch):
    monkeypatch.setattr(
        robot_settings_module,
        "get_file_path",
        lambda path: str(tmp_path / path.lstrip("/")),
    )
    monkeypatch.setattr(event_manager, "publish", lambda *arguments: None)

    manager = RobotSettings()
    manager.selected_robot = 0

    manager.CreateNewRobot()

    saved = json.loads((tmp_path / "Robot_library/robot 0/settings.json").read_text())

    assert saved["Settings"][SWITCH_TYPE_KEY] == [[NORMALLY_OPEN] * 6, ""]
