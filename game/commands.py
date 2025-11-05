"""Command definitions used by the mission systems."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Optional


class CommandType(Enum):
    FOLLOW = auto()
    ATTACK = auto()
    DEFEND = auto()

    def label(self) -> str:  # pragma: no cover - simple helper
        return {
            CommandType.FOLLOW: "따르라",
            CommandType.ATTACK: "공격하라",
            CommandType.DEFEND: "방어하라",
        }[self]


@dataclass
class Command:
    """Represents either an issued or received command."""

    command_type: CommandType
    issuer: str
    target: Optional[str] = None
    location: Optional[str] = None

    def describe(self) -> str:
        base = f"[{self.issuer}] {self.command_type.label()}"
        if self.target:
            base += f" -> {self.target}"
        if self.location:
            base += f" @ {self.location}"
        return base
