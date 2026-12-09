SWITCH_TYPE_KEY = "Set_switch_type"

NORMALLY_OPEN = "0"
NORMALLY_CLOSED = "1"

SWITCH_TYPE_LABELS = ["Normally open (NO)", "Normally closed (NC)"]

VALUE_BY_INDEX = {0: NORMALLY_OPEN, 1: NORMALLY_CLOSED}
INDEX_BY_VALUE = {NORMALLY_OPEN: 0, NORMALLY_CLOSED: 1}


def default_switch_types(number_of_joints):
    """ Normally open is how the firmware behaved before the setting existed. """
    return [[NORMALLY_OPEN] * number_of_joints, ""]


def fill_switch_types(robot_settings, number_of_joints):
    """ A profile saved before this setting existed carries no switch type. """
    if SWITCH_TYPE_KEY in robot_settings:
        return robot_settings

    return {SWITCH_TYPE_KEY: default_switch_types(number_of_joints), **robot_settings}


def switch_type_index(value):
    """ Which entry of the settings window combo box a stored value selects. """
    return INDEX_BY_VALUE.get(value, INDEX_BY_VALUE[NORMALLY_OPEN])


def switch_type_value(index):
    """ The value stored for the entry the person picked. """
    return VALUE_BY_INDEX.get(index, NORMALLY_OPEN)
