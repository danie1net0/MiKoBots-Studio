from backend.robot_management.robot_settings.switch_polarity import (
    NORMALLY_CLOSED,
    NORMALLY_OPEN,
    SWITCH_TYPE_KEY,
    SWITCH_TYPE_LABELS,
    default_switch_types,
    fill_switch_types,
    switch_type_index,
    switch_type_value,
)


def test_default_switch_types_has_one_value_per_joint():
    assert default_switch_types(3) == [[NORMALLY_OPEN, NORMALLY_OPEN, NORMALLY_OPEN], ""]


def test_default_switch_types_of_a_robot_without_joints_is_empty():
    assert default_switch_types(0) == [[], ""]


def test_default_switch_types_keeps_the_behaviour_of_boards_without_the_setting():
    assert default_switch_types(1)[0] == [NORMALLY_OPEN]


def test_fill_switch_types_adds_the_setting_to_a_profile_saved_without_it():
    filled = fill_switch_types({"Set_switch_pin": [["13"], ""]}, 1)

    assert filled[SWITCH_TYPE_KEY] == [[NORMALLY_OPEN], ""]


def test_fill_switch_types_keeps_the_other_settings_of_the_profile():
    filled = fill_switch_types({"Set_switch_pin": [["13"], ""]}, 1)

    assert filled["Set_switch_pin"] == [["13"], ""]


def test_fill_switch_types_leaves_a_profile_that_already_has_the_setting_untouched():
    stored = {SWITCH_TYPE_KEY: [[NORMALLY_CLOSED], ""]}

    assert fill_switch_types(stored, 1) is stored


def test_switch_type_index_selects_the_entry_of_the_stored_value():
    assert switch_type_index(NORMALLY_OPEN) == 0
    assert switch_type_index(NORMALLY_CLOSED) == 1


def test_switch_type_index_of_an_unknown_value_selects_normally_open():
    assert switch_type_index("") == 0
    assert switch_type_index("2") == 0


def test_switch_type_value_stores_the_value_of_the_picked_entry():
    assert switch_type_value(0) == NORMALLY_OPEN
    assert switch_type_value(1) == NORMALLY_CLOSED


def test_switch_type_value_of_an_entry_that_does_not_exist_is_normally_open():
    assert switch_type_value(-1) == NORMALLY_OPEN
    assert switch_type_value(2) == NORMALLY_OPEN


def test_every_switch_type_has_a_label_naming_its_convention():
    assert len(SWITCH_TYPE_LABELS) == 2
    assert "NO" in SWITCH_TYPE_LABELS[0]
    assert "NC" in SWITCH_TYPE_LABELS[1]
