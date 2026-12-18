import pytest

from backend.run_program.run_refusal import RunRequest, refusal_message_key


def run_request(**overrides):
    fields = {
        "for_simulation": False,
        "simulation_enabled": False,
        "device_connected": True,
        "program_running": False,
    }
    fields.update(overrides)

    return RunRequest(**fields)


def test_a_connected_robot_runs_the_program():
    assert refusal_message_key(run_request()) is None


def test_an_enabled_simulation_runs_without_a_connected_robot():
    request = run_request(for_simulation=True, simulation_enabled=True, device_connected=False)

    assert refusal_message_key(request) is None


def test_a_simulation_that_is_not_enabled_says_so():
    request = run_request(for_simulation=True, simulation_enabled=False)

    assert refusal_message_key(request) == "message_simulation_not_enabled"


def test_a_run_on_the_robot_without_connection_says_so():
    request = run_request(device_connected=False, simulation_enabled=True)

    assert refusal_message_key(request) == "message_robot_not_connected"


@pytest.mark.parametrize("for_simulation", [True, False])
def test_a_running_program_is_reported_before_anything_else(for_simulation):
    request = run_request(for_simulation=for_simulation, device_connected=False, program_running=True)

    assert refusal_message_key(request) == "message_program_running"


def test_a_run_request_cannot_be_changed_after_it_is_made():
    request = run_request()

    with pytest.raises(AttributeError):
        request.program_running = True
