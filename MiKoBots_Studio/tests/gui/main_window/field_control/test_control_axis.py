import math

import backend.core.variables as var
from gui.main_window.field_control.control_axis import ControlAxis

AXIS_NAMES = ["X", "Y", "Z"]
AXIS_UNITS = ["mm", "mm", "mm"]


def axis_control(monkeypatch):
    monkeypatch.setattr(var, "NUMBER_OF_JOINTS", 3)
    monkeypatch.setattr(var, "NAME_AXIS", AXIS_NAMES)
    monkeypatch.setattr(var, "UNIT_AXIS", AXIS_UNITS)
    monkeypatch.setattr(var, "POS_AXIS", [0, 0, 0])

    control = ControlAxis()
    control.CreateButtonsAxis(3)

    return control


def shown_labels(control):
    return [buttons[1].text() for buttons in control.Buttons]


def test_change_axis_labels_shows_every_axis_position(qt_application, monkeypatch):
    control = axis_control(monkeypatch)

    control.ChangeAxisLabels([161.2, -12.7, 320.0], AXIS_NAMES, AXIS_UNITS)

    assert shown_labels(control) == ["X: 161 mm", "Y: -13 mm", "Z: 320 mm"]


def test_change_axis_labels_survives_a_position_the_board_could_not_calculate(qt_application, monkeypatch):
    control = axis_control(monkeypatch)

    control.ChangeAxisLabels([math.nan, 10.0, math.nan], AXIS_NAMES, AXIS_UNITS)

    assert shown_labels(control) == ["X: ? mm", "Y: 10 mm", "Z: ? mm"]
