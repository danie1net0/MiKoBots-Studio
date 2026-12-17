import math

from gui.main_window.field_control.axis_label import UNKNOWN_POSITION, axis_label, whole_position


def test_the_unknown_position_is_shown_as_a_question_mark():
    assert UNKNOWN_POSITION == "?"


def test_whole_position_rounds_to_the_nearest_whole_number():
    assert whole_position(12.6) == "13"


def test_whole_position_keeps_the_sign_of_a_negative_position():
    assert whole_position(-80.4) == "-80"


def test_whole_position_of_zero_is_zero():
    assert whole_position(0.0) == "0"


def test_whole_position_the_board_could_not_calculate_is_unknown():
    assert whole_position(math.nan) == UNKNOWN_POSITION


def test_whole_position_beyond_any_number_is_unknown():
    assert whole_position(math.inf) == UNKNOWN_POSITION
    assert whole_position(-math.inf) == UNKNOWN_POSITION


def test_axis_label_joins_name_position_and_unit():
    assert axis_label("X", 161.2, "mm") == "X: 161 mm"


def test_axis_label_of_a_position_the_board_could_not_calculate():
    assert axis_label("Z", math.nan, "mm") == "Z: ? mm"
