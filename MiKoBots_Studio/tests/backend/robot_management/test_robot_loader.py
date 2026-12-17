import importlib
import json

import backend.core.variables as var
from backend.robot_management.robot_settings.profile_defaults import MOTOR_TYPE_KEY, STEPPER_MOTOR
from backend.robot_management.robot_settings.switch_polarity import NORMALLY_OPEN, SWITCH_TYPE_KEY

# The package binds the name robot_loader to an instance, which shadows the module.
robot_loader_module = importlib.import_module("backend.robot_management.robot_loader")


def profile_saved_by_an_older_studio():
    settings = {}
    settings["Set_number_of_joints"] = ["3", ""]
    settings["Set_max_pos"] = [["-170", "170", "-180", "180", "-180", "180"], ""]
    settings["Set_speed"] = [["100", "1000", "100", "1000", "100", "1000"], ""]
    settings["Set_dh_par"] = [[["0", "90", "161", "0"], ["90", "0", "0", "160"], ["-90", "0", "0", "160"]], ""]

    profile = {}
    profile["Name"] = "MiKo mini"
    profile["Settings"] = settings
    profile["3Dfiles"] = []
    profile["Tools"] = []

    return profile


def test_change_robot_completes_a_profile_saved_without_motor_and_switch_types(qt_application, tmp_path, monkeypatch):
    profile_file = tmp_path / "settings.json"
    profile_file.write_text(json.dumps(profile_saved_by_an_older_studio()))

    monkeypatch.setattr(robot_loader_module, "get_file_path", lambda path: str(profile_file))
    monkeypatch.setattr(var, "ROBOT_NAME", "MiKo mini")
    monkeypatch.setattr(var, "ROBOT_SETTINGS", None)

    robot_loader_module.RobotLoader().ChangeRobot()

    assert var.ROBOT_SETTINGS[MOTOR_TYPE_KEY] == [[STEPPER_MOTOR] * 3, ""]
    assert var.ROBOT_SETTINGS[SWITCH_TYPE_KEY] == [[NORMALLY_OPEN] * 3, ""]
    assert var.ROBOT_SETTINGS["Set_speed"] == [["100", "1000", "100", "1000", "100", "1000"], ""]
