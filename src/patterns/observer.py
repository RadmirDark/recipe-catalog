"""Observer pattern for decoupled domain-to-UI event notifications."""
from abc import ABC, abstractmethod
from enum import Enum
from typing import Dict, List


class EventType(Enum):
    """Application domain events emitted by services."""

    RECIPES_CHANGED = "recipes_changed"
    COMMENTS_CHANGED = "comments_changed"
    FAVORITES_CHANGED = "favorites_changed"
    USER_CHANGED = "user_changed"
    USERS_MODERATION_CHANGED = "users_moderation_changed"


class IEventObserver(ABC):
    """Subscriber interface notified when domain state changes."""

    @abstractmethod
    def on_event(self, event_type: EventType) -> None:
        """Handle a published application event."""


class EventBus:
    """Publish-subscribe event dispatcher decoupling services from UI."""

    def __init__(self) -> None:
        self._subscribers: Dict[EventType, List[IEventObserver]] = {}

    def subscribe(
        self, event_type: EventType, observer: IEventObserver
    ) -> None:
        """Register an observer for a specific event type."""
        observers = self._subscribers.setdefault(event_type, [])
        if observer not in observers:
            observers.append(observer)

    def unsubscribe(
        self, event_type: EventType, observer: IEventObserver
    ) -> None:
        """Remove an observer from a specific event type."""
        observers = self._subscribers.get(event_type, [])
        if observer in observers:
            observers.remove(observer)

    def notify(self, event_type: EventType) -> None:
        """Notify all observers subscribed to the event type."""
        for observer in list(self._subscribers.get(event_type, [])):
            observer.on_event(event_type)
