UNKNOWN_HARDWARE = "n/a"


def ordered_ports(ports):
    """ Real devices first: on Linux the kernel offers dozens of unused /dev/ttyS* stubs,
    and the robot would be the last line of the list. """
    return sorted(ports, key=lambda port: (not is_identified(port), port.device))


def is_identified(port):
    """ A port the system knows the hardware of, such as a USB to serial adapter. """
    if not port.hwid:
        return False

    return port.hwid != UNKNOWN_HARDWARE
