from backend.robot_management.communication.port_listing import is_identified, ordered_ports


class FakePort:
    def __init__(self, device, hwid):
        self.device = device
        self.hwid = hwid


ROBOT = FakePort("/dev/ttyUSB0", "USB VID:PID=10C4:EA60 SER=0001 LOCATION=1-3")
UNUSED_STUB = FakePort("/dev/ttyS0", "n/a")
ANOTHER_STUB = FakePort("/dev/ttyS1", "n/a")
PORT_WITHOUT_HARDWARE = FakePort("/dev/ttyS2", "")


def test_a_usb_adapter_is_identified():
    assert is_identified(ROBOT) is True


def test_an_unused_kernel_stub_is_not_identified():
    assert is_identified(UNUSED_STUB) is False


def test_a_port_without_hardware_information_is_not_identified():
    assert is_identified(PORT_WITHOUT_HARDWARE) is False


def test_the_robot_comes_before_the_unused_stubs():
    assert ordered_ports([UNUSED_STUB, ANOTHER_STUB, ROBOT]) == [ROBOT, UNUSED_STUB, ANOTHER_STUB]


def test_ports_of_the_same_kind_keep_a_stable_order():
    assert ordered_ports([ANOTHER_STUB, UNUSED_STUB]) == [UNUSED_STUB, ANOTHER_STUB]


def test_no_ports_gives_an_empty_list():
    assert ordered_ports([]) == []


def test_the_original_list_is_left_alone():
    ports = [UNUSED_STUB, ROBOT]

    ordered_ports(ports)

    assert ports == [UNUSED_STUB, ROBOT]
