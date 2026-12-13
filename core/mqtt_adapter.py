"""Dependency-free MQTT-style in-process pub/sub adapter."""

from __future__ import annotations

from collections import defaultdict
from threading import RLock

from core.protocol_adapter import ProtocolAdapter


class LocalMqttBroker:
    def __init__(self) -> None:
        self._lock = RLock()
        self._topics: dict[str, object] = {}
        self._subscribers: dict[str, list] = defaultdict(list)

    def publish(self, topic: str, value: object) -> None:
        with self._lock:
            self._topics[topic] = value
            subscribers = tuple(self._subscribers.get(topic, []))
        for callback in subscribers:
            callback(topic, value)

    def subscribe(self, topic: str, callback) -> callable:
        with self._lock:
            self._subscribers[topic].append(callback)

        def unsubscribe() -> None:
            with self._lock:
                if callback in self._subscribers[topic]:
                    self._subscribers[topic].remove(callback)

        return unsubscribe

    def read(self, topic: str):
        with self._lock:
            return self._topics.get(topic)


class MqttAdapter(ProtocolAdapter):
    def __init__(self, connection, broker: LocalMqttBroker) -> None:
        super().__init__(connection)
        self.broker = broker
        self.connected = False
        self.subscriptions: list = []

    def connect(self) -> bool:
        self.connected = True
        return True

    def disconnect(self) -> None:
        for unsubscribe in self.subscriptions:
            unsubscribe()
        self.subscriptions.clear()
        self.connected = False

    def subscribe(self, topic: str, callback) -> None:
        if not self.connected:
            raise ConnectionError("MQTT adapter is disconnected")
        self.subscriptions.append(self.broker.subscribe(topic, callback))

    def read(self, address: str):
        if not self.connected:
            raise ConnectionError("MQTT adapter is disconnected")
        return self.broker.read(address)

    def write(self, address: str, value: object) -> bool:
        if not self.connected:
            raise ConnectionError("MQTT adapter is disconnected")
        self.broker.publish(address, value)
        return True
