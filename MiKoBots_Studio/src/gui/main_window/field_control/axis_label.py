import math

UNKNOWN_POSITION = "?"


def whole_position(position):
    """ The board answers NaN for an axis it cannot calculate yet, and NaN has no whole number. """
    if not math.isfinite(position):
        return UNKNOWN_POSITION

    return str(round(position))


def axis_label(name, position, unit):
    """ The text beside the jog buttons of one axis. """
    return f"{name}: {whole_position(position)} {unit}"
