""" Carries the events raised outside the interface thread over to it. """

import traceback

from PyQt5.QtCore import QObject, pyqtSignal

from backend.core.event_manager import event_manager


class InterfaceEvents(QObject):
    """ Publishes an event on the thread that runs the interface, whoever posts it.

    A Qt widget may only be touched from that thread, and the listeners of these events
    are widgets. A thread that reads the robot posts here instead of publishing: Qt then
    queues the event and the interface thread publishes it. Posted from the interface
    thread itself, the event is published on the spot.
    """

    posted = pyqtSignal(str, object)

    def __init__(self):
        super().__init__()

        self.posted.connect(self.publish)

    def post(self, event_type, *arguments):
        self.posted.emit(event_type, arguments)

    def publish(self, event_type, arguments):
        # Qt aborts the whole application when an exception leaves a slot, so a listener
        # that fails is reported here and the Studio keeps running.
        try:
            event_manager.publish(event_type, *arguments)
        except Exception:
            traceback.print_exc()


interface_events = InterfaceEvents()
