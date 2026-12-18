from dataclasses import dataclass

PROGRAM_RUNNING_KEY = "message_program_running"
SIMULATION_NOT_ENABLED_KEY = "message_simulation_not_enabled"
ROBOT_NOT_CONNECTED_KEY = "message_robot_not_connected"


@dataclass(frozen=True)
class RunRequest:
    """ What is known when the user asks to run the program. """

    for_simulation: bool
    simulation_enabled: bool
    device_connected: bool
    program_running: bool


def refusal_message_key(request):
    """ Why the program cannot start, as a language key, or None when it can. """
    if request.program_running:
        return PROGRAM_RUNNING_KEY

    if request.for_simulation:
        return _simulation_refusal_key(request)

    if not request.device_connected:
        return ROBOT_NOT_CONNECTED_KEY

    return None


def _simulation_refusal_key(request):
    if not request.simulation_enabled:
        return SIMULATION_NOT_ENABLED_KEY

    return None
