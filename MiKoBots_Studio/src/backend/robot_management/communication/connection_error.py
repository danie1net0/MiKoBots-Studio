import errno

import backend.core.variables as var

REASON_KEY_BY_ERROR_NUMBER = {
    errno.EACCES: "message_failed_connection_com_permission",
    errno.ENOENT: "message_failed_connection_com_not_found",
    errno.EBUSY: "message_failed_connection_com_in_use",
}


def connection_failure_message(com_port, error):
    """ Why opening the serial port failed, instead of only saying that it did. """
    reason_key = REASON_KEY_BY_ERROR_NUMBER.get(error.errno)

    if not reason_key:
        return _failure_message(com_port, str(error))

    return _failure_message(com_port, var.LANGUAGE_DATA.get(reason_key))


def no_answer_message(com_port):
    """ The port opened, so the cable and the permissions are fine, but nothing answered. """
    reason = var.LANGUAGE_DATA.get("message_failed_connection_com_no_answer")

    return _failure_message(com_port, reason)


def _failure_message(com_port, reason):
    base_message = var.LANGUAGE_DATA.get("message_failed_connection_com")

    return f"{base_message} ({com_port}): {reason}"
