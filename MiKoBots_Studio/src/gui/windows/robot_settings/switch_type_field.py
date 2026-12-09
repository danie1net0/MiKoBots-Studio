from PyQt5.QtWidgets import QComboBox, QLabel

from gui.style import style_entry, style_label

from backend.robot_management.robot_settings.switch_polarity import (
    NORMALLY_OPEN,
    SWITCH_TYPE_KEY,
    SWITCH_TYPE_LABELS,
    switch_type_index,
    switch_type_value,
)

LABEL_TEXT = "Switch type:"
LABEL_WIDTH = 140
FIELD_WIDTH = 160


def stored_switch_type(json_data, joint_index):
    """ A profile may hold fewer values than the robot has joints. """
    stored_values = json_data.get(SWITCH_TYPE_KEY, [[]])[0]
    value_by_joint = dict(enumerate(stored_values))

    return value_by_joint.get(joint_index, NORMALLY_OPEN)


def add_switch_type_field(layout, stored_value):
    """ How the limit switch is wired: each convention rests at the opposite level. """
    field = QComboBox()
    field.addItems(SWITCH_TYPE_LABELS)
    field.setMaximumWidth(FIELD_WIDTH)
    field.setStyleSheet(style_entry)
    field.setCurrentIndex(switch_type_index(stored_value))

    label = QLabel(LABEL_TEXT)
    label.setFixedWidth(LABEL_WIDTH)
    label.setStyleSheet(style_label)

    layout.addRow(label, field)

    return field


def switch_type_field(layout):
    """ The field is the only combo box among the settings of a stepper joint. """
    for position in range(layout.count()):
        widget = layout.itemAt(position).widget()

        if isinstance(widget, QComboBox):
            return widget

    return None


def read_switch_type(layout):
    """ A joint whose settings were built without the field is read as normally open. """
    field = switch_type_field(layout)

    if field is None:
        return NORMALLY_OPEN

    return switch_type_value(field.currentIndex())
