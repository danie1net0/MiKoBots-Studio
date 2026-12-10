import backend.core.variables as var

GREETING_ROBOT = "ROBOT_CONNECTED"
GREETING_IO = "IO_CONNECTED"

MESSAGE_KEY_BY_GREETING = {
    GREETING_ROBOT: "message_robot_instead_of_io",
    GREETING_IO: "message_io_instead_of_robot",
}


def wrong_device_message(greeting):
    """ What answered is not the board the person asked to connect.

    A greeting names the board that sent it, so the message is the one about having
    found that board in place of the wanted one. Both cases used to report the same
    direction, which told whoever opened a robot connection to an IO box that they
    had found a robot.
    """
    return var.LANGUAGE_DATA.get(MESSAGE_KEY_BY_GREETING[greeting])
