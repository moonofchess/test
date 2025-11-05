"""Entity and stat models for the Calm Ssamtastic War prototype."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List


class Rank(Enum):
    """Represents the player's current military rank."""

    SOLDIER = 0
    CENTURION = 1

    def __str__(self) -> str:  # pragma: no cover - trivial
        return {
            Rank.SOLDIER: "병사",
            Rank.CENTURION: "십부장",
        }[self]


@dataclass
class Stats:
    """Simple combat stat container."""

    max_hp: int
    atk: int
    hp: int = field(init=False)

    def __post_init__(self) -> None:
        self.hp = self.max_hp

    def heal_full(self) -> None:
        self.hp = self.max_hp


@dataclass
class Unit:
    """Base class for all combatants."""

    name: str
    stats: Stats

    def is_alive(self) -> bool:
        return self.stats.hp > 0

    def take_damage(self, amount: int) -> None:
        self.stats.hp = max(0, self.stats.hp - amount)


@dataclass
class Player(Unit):
    """Player-controlled unit with progression data."""

    rank: Rank = Rank.SOLDIER
    level: int = 1
    xp: int = 0
    merit: int = 0
    xp_to_next: int = 100

    def gain_xp(self, amount: int) -> List[str]:
        log: List[str] = []
        self.xp += amount
        log.append(f"XP +{amount} (현재 {self.xp}/{self.xp_to_next})")
        while self.xp >= self.xp_to_next:
            self.xp -= self.xp_to_next
            self.level += 1
            self.stats.max_hp += 10
            self.stats.atk += 1
            self.stats.heal_full()
            log.append(
                f"레벨 업! Lv.{self.level} (HP {self.stats.max_hp}, ATK {self.stats.atk})"
            )
        return log

    def gain_merit(self, amount: int) -> List[str]:
        log: List[str] = []
        self.merit += amount
        log.append(f"Merit +{amount} (현재 {self.merit})")
        if self.rank == Rank.SOLDIER and self.merit >= 1000:
            self.rank = Rank.CENTURION
            log.append("승진! 이제 십부장입니다.")
        return log

    def reset_for_mission(self) -> None:
        self.stats.heal_full()


@dataclass
class Ally(Unit):
    """Ally soldier that can receive commands from the player."""

    obeyed_commands: List[str] = field(default_factory=list)

    def obey(self, command: str) -> None:
        self.obeyed_commands.append(command)


@dataclass
class Enemy(Unit):
    """Generic enemy soldier."""

    xp_reward: int


@dataclass
class Boss(Enemy):
    """Boss enemy with higher rewards."""

    merit_reward: int = 250


def create_allies(count: int) -> List[Ally]:
    return [
        Ally(name=f"아군 병사 {i+1}", stats=Stats(max_hp=60, atk=8)) for i in range(count)
    ]


def create_enemy_wave(count: int, *, hp: int = 40, atk: int = 6, xp: int = 60) -> List[Enemy]:
    return [Enemy(name=f"적 병사 {i+1}", stats=Stats(max_hp=hp, atk=atk), xp_reward=xp) for i in range(count)]
