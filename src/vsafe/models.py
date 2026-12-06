"""Core data model: a call is an ordered trace of events."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Event:
    t: float
    kind: str
    text: str = ""
    tool: str = ""
    args: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "t": self.t,
            "kind": self.kind,
            "text": self.text,
            "tool": self.tool,
            "args": self.args
        }

    @staticmethod
    def from_dict(d: dict) -> "Event":
        args = d.get("args")
        if not isinstance(args, dict):
            args = {}

        try:
            t = float(d.get("t", 0.0))
        except (TypeError, ValueError):
            t = 0.0

        return Event(
            t,
            str(d.get("kind", "")),
            str(d.get("text") or ""),
            str(d.get("tool") or ""),
            args
        )


@dataclass
class Call:
    call_id: str
    events: list
    labels: frozenset = frozenset()

    def to_dict(self) -> dict:
        return {
            "call_id": self.call_id,
            "labels": sorted(self.labels),
            "events": [e.to_dict() for e in self.events]
        }

    @staticmethod
    def from_dict(d: dict) -> "Call":
        return Call(
            str(d.get("call_id", "")),
            [Event.from_dict(e) for e in d.get("events", [])],
            frozenset(d.get("labels", []))
        )