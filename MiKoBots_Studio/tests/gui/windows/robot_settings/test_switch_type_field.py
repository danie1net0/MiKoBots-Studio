import pytest
from PyQt5.QtWidgets import QComboBox, QFormLayout, QLineEdit

from backend.robot_management.robot_settings.switch_polarity import (
    NORMALLY_CLOSED,
    NORMALLY_OPEN,
    SWITCH_TYPE_KEY,
)
from gui.style import style_entry, style_label
from gui.windows.robot_settings.switch_type_field import (
    LABEL_TEXT,
    add_switch_type_field,
    read_switch_type,
    stored_switch_type,
    switch_type_field,
)


@pytest.fixture
def layout(qt_application):
    return QFormLayout()


def test_stored_switch_type_of_a_joint_the_profile_holds():
    json_data = {SWITCH_TYPE_KEY: [[NORMALLY_OPEN, NORMALLY_CLOSED], ""]}

    assert stored_switch_type(json_data, 0) == NORMALLY_OPEN
    assert stored_switch_type(json_data, 1) == NORMALLY_CLOSED


def test_stored_switch_type_of_a_profile_without_the_setting_is_normally_open():
    assert stored_switch_type({}, 0) == NORMALLY_OPEN


def test_stored_switch_type_of_a_joint_beyond_the_stored_values_is_normally_open():
    json_data = {SWITCH_TYPE_KEY: [[NORMALLY_CLOSED], ""]}

    assert stored_switch_type(json_data, 1) == NORMALLY_OPEN


def test_the_field_offers_both_conventions(layout):
    field = add_switch_type_field(layout, NORMALLY_OPEN)

    assert field.count() == 2


def test_the_field_is_added_as_a_named_row(layout):
    add_switch_type_field(layout, NORMALLY_OPEN)

    assert layout.rowCount() == 1
    assert layout.itemAt(0).widget().text() == LABEL_TEXT


def test_the_field_is_styled_like_the_other_settings(layout):
    field = add_switch_type_field(layout, NORMALLY_OPEN)

    assert field.styleSheet() == style_entry


def test_the_label_of_the_field_is_styled_like_the_other_labels(layout):
    add_switch_type_field(layout, NORMALLY_OPEN)

    assert layout.itemAt(0).widget().styleSheet() == style_label


def test_the_field_shows_the_convention_the_profile_stored(layout):
    normally_closed_field = add_switch_type_field(layout, NORMALLY_CLOSED)
    normally_open_field = add_switch_type_field(layout, NORMALLY_OPEN)

    assert normally_closed_field.currentIndex() == 1
    assert normally_open_field.currentIndex() == 0


def test_switch_type_field_finds_the_field_among_the_other_settings(layout):
    layout.addRow(QLineEdit())
    added_field = add_switch_type_field(layout, NORMALLY_OPEN)
    layout.addRow(QLineEdit())

    assert switch_type_field(layout) is added_field


def test_switch_type_field_of_settings_built_without_it_is_missing(layout):
    layout.addRow(QLineEdit())

    assert switch_type_field(layout) is None


def test_read_switch_type_reports_the_convention_shown_in_the_field(layout):
    field = add_switch_type_field(layout, NORMALLY_OPEN)

    field.setCurrentIndex(1)

    assert read_switch_type(layout) == NORMALLY_CLOSED


def test_read_switch_type_reports_what_the_field_was_built_with(layout):
    add_switch_type_field(layout, NORMALLY_CLOSED)

    assert read_switch_type(layout) == NORMALLY_CLOSED


def test_read_switch_type_of_settings_built_without_the_field_is_normally_open(layout):
    layout.addRow(QLineEdit())

    assert read_switch_type(layout) == NORMALLY_OPEN
