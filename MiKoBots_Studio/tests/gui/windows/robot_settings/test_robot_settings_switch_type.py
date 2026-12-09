import pytest
from PyQt5.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QFrame,
    QLineEdit,
    QTableWidget,
    QVBoxLayout,
)

from backend.robot_management.robot_settings.switch_polarity import (
    NORMALLY_CLOSED,
    NORMALLY_OPEN,
    SWITCH_TYPE_KEY,
)
from gui.windows.robot_settings.robot_settings import RobotSettings
from gui.windows.robot_settings.switch_type_field import read_switch_type

COMMON_SETTINGS_ROWS = 7


@pytest.fixture
def window(qt_application):
    """ The window built field by field: its own constructor raises the whole program. """
    window = RobotSettings.__new__(RobotSettings)
    window.joint_frames = [None]
    window.nr_of_joints = 1
    window.dh_table = QTableWidget(0, 0)
    window.io_fields = []
    window.tool_fields = []
    window.checkbox_enable_io = QCheckBox()
    window.checkbox_enable_tool = QCheckBox()
    window.checkbox_link = QCheckBox()
    window.robot_name = QLineEdit()
    window.combo_box_nr_joints = QComboBox()

    return window


def stepper_joint_frame(window, json_data):
    frame = QFrame()
    frame_layout = QVBoxLayout(frame)
    frame_layout.addWidget(QLineEdit())
    frame_layout.addWidget(QLineEdit())

    common_layout = QFormLayout()
    for _ in range(COMMON_SETTINGS_ROWS):
        common_layout.addRow(QLineEdit(), QLineEdit())

    frame_layout.addLayout(common_layout)

    type_specific_layout = QFormLayout()
    window.addStepperSettings(type_specific_layout, json_data, 0)

    frame.type_specific_layout = type_specific_layout
    frame.combo_box = QComboBox()
    frame.combo_box.addItem("Stepper motor")

    return frame


def test_the_settings_of_a_stepper_joint_show_the_stored_switch_type(window):
    json_data = {SWITCH_TYPE_KEY: [[NORMALLY_CLOSED], ""]}

    frame = stepper_joint_frame(window, json_data)

    assert read_switch_type(frame.type_specific_layout) == NORMALLY_CLOSED


def test_a_joint_of_a_profile_without_the_setting_shows_normally_open(window):
    frame = stepper_joint_frame(window, {})

    assert read_switch_type(frame.type_specific_layout) == NORMALLY_OPEN


def test_the_switch_type_of_every_stepper_joint_is_saved(window):
    json_data = {SWITCH_TYPE_KEY: [[NORMALLY_CLOSED], ""]}
    window.joint_frames = [stepper_joint_frame(window, json_data)]

    saved = window.extractDataToJson()

    assert saved[SWITCH_TYPE_KEY][0] == [NORMALLY_CLOSED]


def test_changing_the_field_changes_what_is_saved(window):
    frame = stepper_joint_frame(window, {SWITCH_TYPE_KEY: [[NORMALLY_CLOSED], ""]})
    window.joint_frames = [frame]

    read_switch_type(frame.type_specific_layout)
    frame.type_specific_layout.itemAt(13).widget().setCurrentIndex(0)

    saved = window.extractDataToJson()

    assert saved[SWITCH_TYPE_KEY][0] == [NORMALLY_OPEN]
