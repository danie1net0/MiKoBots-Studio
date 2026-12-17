from backend.robot_management.robot_settings.switch_polarity import fill_switch_types

MOTOR_TYPE_KEY = "Set_motor_type"
NUMBER_OF_JOINTS_KEY = "Set_number_of_joints"

STEPPER_MOTOR = "0"


def default_motor_types(number_of_joints):
    """ Every joint was a stepper motor before the setting existed. """
    return [[STEPPER_MOTOR] * number_of_joints, ""]


def fill_motor_types(robot_settings, number_of_joints):
    """ A profile saved before this setting existed carries no motor type. """
    if MOTOR_TYPE_KEY in robot_settings:
        return robot_settings

    return {MOTOR_TYPE_KEY: default_motor_types(number_of_joints), **robot_settings}


def complete_profile(robot_settings):
    """ The settings the robot needs on connect, whichever Studio saved the profile. """
    number_of_joints = int(robot_settings[NUMBER_OF_JOINTS_KEY][0])

    with_motor_types = fill_motor_types(robot_settings, number_of_joints)

    return fill_switch_types(with_motor_types, number_of_joints)
