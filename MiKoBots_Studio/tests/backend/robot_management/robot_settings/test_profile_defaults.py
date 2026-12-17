from backend.robot_management.robot_settings.profile_defaults import (
    MOTOR_TYPE_KEY,
    NUMBER_OF_JOINTS_KEY,
    STEPPER_MOTOR,
    complete_profile,
    default_motor_types,
    fill_motor_types,
)
from backend.robot_management.robot_settings.switch_polarity import (
    NORMALLY_CLOSED,
    NORMALLY_OPEN,
    SWITCH_TYPE_KEY,
)

SERVO_MOTOR = "1"


def test_the_setting_names_are_the_commands_the_firmware_reads():
    assert MOTOR_TYPE_KEY == "Set_motor_type"
    assert NUMBER_OF_JOINTS_KEY == "Set_number_of_joints"


def test_the_stepper_motor_is_the_value_the_firmware_reads_as_stepper():
    assert STEPPER_MOTOR == "0"


def test_default_motor_types_has_one_stepper_per_joint():
    assert default_motor_types(3) == [[STEPPER_MOTOR, STEPPER_MOTOR, STEPPER_MOTOR], ""]


def test_default_motor_types_of_a_robot_without_joints_is_empty():
    assert default_motor_types(0) == [[], ""]


def test_fill_motor_types_adds_the_setting_to_a_profile_saved_without_it():
    filled = fill_motor_types({"Set_motor_pin": [["32", "33"], ""]}, 1)

    assert filled[MOTOR_TYPE_KEY] == [[STEPPER_MOTOR], ""]


def test_fill_motor_types_keeps_the_other_settings_of_the_profile():
    filled = fill_motor_types({"Set_motor_pin": [["32", "33"], ""]}, 1)

    assert filled["Set_motor_pin"] == [["32", "33"], ""]


def test_fill_motor_types_leaves_a_profile_that_already_has_the_setting_untouched():
    stored = {MOTOR_TYPE_KEY: [[SERVO_MOTOR], ""]}

    assert fill_motor_types(stored, 1) is stored


def test_complete_profile_adds_motor_and_switch_types_for_every_joint():
    completed = complete_profile({NUMBER_OF_JOINTS_KEY: ["2", ""]})

    assert completed[MOTOR_TYPE_KEY] == [[STEPPER_MOTOR, STEPPER_MOTOR], ""]
    assert completed[SWITCH_TYPE_KEY] == [[NORMALLY_OPEN, NORMALLY_OPEN], ""]


def test_complete_profile_keeps_the_settings_the_profile_already_has():
    stored = {
        NUMBER_OF_JOINTS_KEY: ["1", ""],
        MOTOR_TYPE_KEY: [[SERVO_MOTOR], ""],
        SWITCH_TYPE_KEY: [[NORMALLY_CLOSED], ""],
    }

    assert complete_profile(stored) == stored
