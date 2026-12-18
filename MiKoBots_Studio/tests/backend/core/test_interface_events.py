import threading

import pytest

from backend.core.event_manager import event_manager
from backend.core.interface_events import InterfaceEvents

EVENT = "request_probe_of_interface_events"


@pytest.fixture
def interface_events(qt_application):
    """ A bridge that lives on this thread, which stands in for the interface thread. """
    return InterfaceEvents()


@pytest.fixture
def published(monkeypatch):
    """ Every publication of the probe event: the thread it ran on and its arguments. """
    publications = []

    def listener(*arguments):
        publications.append((threading.get_ident(), arguments))

    monkeypatch.setitem(event_manager.subscribers, EVENT, [listener])

    return publications


def test_an_event_posted_on_the_interface_thread_is_published_on_the_spot(interface_events, published):
    interface_events.post(EVENT, 7, "seven")

    assert published == [(threading.get_ident(), (7, "seven"))]


def test_an_event_posted_without_arguments_is_published_without_them(interface_events, published):
    interface_events.post(EVENT)

    assert published == [(threading.get_ident(), ())]


def test_an_event_posted_from_another_thread_waits_for_the_interface_thread(
    qt_application, interface_events, published
):
    reader = threading.Thread(target=interface_events.post, args=(EVENT, 7, "seven"))

    reader.start()
    reader.join()

    assert published == []

    qt_application.processEvents()

    assert published == [(threading.get_ident(), (7, "seven"))]


def test_a_listener_that_fails_is_reported_and_the_next_event_still_arrives(interface_events, monkeypatch, capsys):
    heard = []

    def listener(value):
        if value == "broken":
            raise ValueError("the label could not show it")

        heard.append(value)

    monkeypatch.setitem(event_manager.subscribers, EVENT, [listener])

    interface_events.post(EVENT, "broken")
    interface_events.post(EVENT, "fine")

    assert heard == ["fine"]
    assert "ValueError: the label could not show it" in capsys.readouterr().err
