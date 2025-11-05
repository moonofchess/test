"""Mission driver implementing the v0.1 single mission loop."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Sequence

from .commands import Command, CommandType
from .entities import (
    Ally,
    Boss,
    Player,
    Rank,
    Stats,
    create_allies,
    create_enemy_wave,
)


@dataclass
class MissionOutcome:
    """Summarises the result of a mission run."""

    success: bool
    xp_gained: int
    merit_gained: int
    logs: List[str] = field(default_factory=list)


class CenturionAI:
    """Pre-scripted superior officer commanding the player."""

    def __init__(self) -> None:
        self._script: List[Command] = [
            Command(
                CommandType.FOLLOW,
                issuer="십부장",
                location="전진기지",
            ),
            Command(
                CommandType.DEFEND,
                issuer="십부장",
                location="다리 입구",
            ),
            Command(
                CommandType.ATTACK,
                issuer="십부장",
                target="황건적 정예병",
            ),
        ]
        self._index = 0

    def next_command(self) -> Command | None:
        if self._index >= len(self._script):
            return None
        command = self._script[self._index]
        self._index += 1
        return command


class MissionRunner:
    """Coordinates the v0.1 single mission experience."""

    def __init__(self, player: Player, *, auto: bool = True) -> None:
        self.player = player
        self.auto = auto

    def run(self) -> MissionOutcome:
        if self.player.rank == Rank.SOLDIER:
            return self._run_as_soldier()
        return self._run_as_centurion()

    # -- Soldier mission -----------------------------------------------------------------

    def _run_as_soldier(self) -> MissionOutcome:
        self.player.reset_for_mission()
        logs: List[str] = ["=== 병사 미션 시작 ==="]
        ai = CenturionAI()
        xp_gained = 0
        merit_gained = 0

        while command := ai.next_command():
            logs.append(command.describe())
            if command.command_type == CommandType.FOLLOW:
                logs.append("십부장을 따라 이동했습니다.")
                merit, xp = 150, 40
                merit_gained += merit
                xp_gained += xp
                logs.extend(self.player.gain_merit(merit))
                logs.extend(self.player.gain_xp(xp))
            elif command.command_type == CommandType.DEFEND:
                merit, xp = 300, 80
                logs.append("다리 입구를 지키며 적의 공격을 막아냈습니다.")
                merit_gained += merit
                xp_gained += xp
                logs.extend(self.player.gain_merit(merit))
                logs.extend(self.player.gain_xp(xp))
            elif command.command_type == CommandType.ATTACK:
                merit, xp = self._handle_enemy_wave(logs)
                merit_gained += merit
                xp_gained += xp
            if not self.player.is_alive():
                logs.append("부대를 지킬 수 없었습니다. 미션이 위태롭습니다.")
                break

        if self.player.is_alive():
            logs.append("적 총대장이 나타났습니다!")
            boss_outcome = self._fight_boss(logs)
            xp_gained += boss_outcome["xp"]
            merit_gained += boss_outcome["merit"]

        success = self.player.stats.hp > 0
        logs.append("=== 병사 미션 종료 ===")
        return MissionOutcome(success, xp_gained, merit_gained, logs)

    def _handle_enemy_wave(self, logs: List[str]) -> tuple[int, int]:
        enemies = create_enemy_wave(3, hp=50, atk=7, xp=70)
        logs.append("황건적 정예병과 교전합니다.")
        merit_reward = 250
        xp_reward = 0
        for enemy in enemies:
            while enemy.is_alive() and self.player.is_alive():
                enemy.take_damage(self.player.stats.atk)
                logs.append(
                    f"{self.player.name} -> {enemy.name}에게 {self.player.stats.atk} 피해"
                )
                if not enemy.is_alive():
                    logs.append(f"{enemy.name} 격파!")
                    xp_reward += enemy.xp_reward
                    logs.extend(self.player.gain_xp(enemy.xp_reward))
                    break
                self.player.take_damage(enemy.stats.atk)
                logs.append(
                    f"{enemy.name}의 반격! {enemy.stats.atk} 피해 (남은 HP {self.player.stats.hp})"
                )
                if not self.player.is_alive():
                    logs.append("쓰러졌습니다...")
                    return 0, xp_reward
        if self.player.is_alive():
            logs.append("공격 명령을 완수했습니다.")
            logs.extend(self.player.gain_merit(merit_reward))
            return merit_reward, xp_reward
        return 0, xp_reward

    def _fight_boss(self, logs: List[str]) -> dict[str, int]:
        boss = Boss(name="황건적 총대장", stats=Stats(max_hp=180, atk=12), xp_reward=220, merit_reward=300)
        xp = 0
        merit = boss.merit_reward
        while boss.is_alive() and self.player.is_alive():
            boss.take_damage(self.player.stats.atk)
            logs.append(
                f"{self.player.name} -> {boss.name}에게 {self.player.stats.atk} 피해"
            )
            if not boss.is_alive():
                logs.append("총대장 격파! 미션 성공 조건 달성.")
                xp += boss.xp_reward
                logs.extend(self.player.gain_xp(boss.xp_reward))
                logs.extend(self.player.gain_merit(merit))
                break
            self.player.take_damage(boss.stats.atk)
            logs.append(
                f"{boss.name}의 반격! {boss.stats.atk} 피해 (남은 HP {self.player.stats.hp})"
            )
            if not self.player.is_alive():
                logs.append("총대장에게 패배했습니다...")
                merit = 0
                break
        return {"xp": xp, "merit": merit}

    # -- Centurion mission ---------------------------------------------------------------

    def _run_as_centurion(self) -> MissionOutcome:
        self.player.reset_for_mission()
        allies = create_allies(9)
        logs: List[str] = ["=== 십부장 미션 시작 ===", "부하 9명을 배정받았습니다."]
        xp_gained = 0
        merit_gained = 0

        phases: Sequence[tuple[CommandType, str]] = (
            (CommandType.FOLLOW, "마을 외곽"),
            (CommandType.ATTACK, "황건적 돌격대"),
            (CommandType.DEFEND, "다리 입구"),
        )

        for expected_command, focus in phases:
            command = self._request_player_command(expected_command, focus, logs)
            logs.append(command.describe())
            for ally in allies:
                ally.obey(command.command_type.label())
            if command.command_type == CommandType.FOLLOW:
                logs.append("부대가 함께 이동합니다.")
                xp, merit = 60, 200
            elif command.command_type == CommandType.ATTACK:
                xp, merit = self._allied_attack(allies, logs)
            else:  # DEFEND
                xp, merit = self._defend_position(allies, logs)
            xp_gained += xp
            merit_gained += merit
            logs.extend(self.player.gain_xp(xp))
            logs.extend(self.player.gain_merit(merit))
            if not self.player.is_alive():
                logs.append("지휘관이 쓰러졌습니다! 부대가 와해됩니다.")
                break

        if self.player.is_alive():
            logs.append("총대장이 다시 모습을 드러냈습니다!")
            boss_outcome = self._fight_boss_with_allies(allies, logs)
            xp_gained += boss_outcome["xp"]
            merit_gained += boss_outcome["merit"]

        success = self.player.stats.hp > 0
        logs.append("=== 십부장 미션 종료 ===")
        return MissionOutcome(success, xp_gained, merit_gained, logs)

    def _request_player_command(
        self, expected: CommandType, focus: str, logs: List[str]
    ) -> Command:
        if self.auto:
            chosen = expected
        else:
            prompt = (
                "명령을 선택하세요 (1:따르라, 2:공격하라, 3:방어하라) "
                f"- 목표: {focus} > "
            )
            mapping = {"1": CommandType.FOLLOW, "2": CommandType.ATTACK, "3": CommandType.DEFEND}
            while True:
                value = input(prompt).strip()
                if value in mapping:
                    chosen = mapping[value]
                    break
                print("잘못된 입력입니다. 다시 시도하세요.")
        issuer = "플레이어 십부장"
        target = None
        location = None
        if chosen == CommandType.ATTACK:
            target = focus
        elif chosen in {CommandType.FOLLOW, CommandType.DEFEND}:
            location = focus
        if chosen != expected:
            logs.append("※ 예상과 다른 명령입니다. 전투가 어려워집니다.")
        return Command(chosen, issuer=issuer, target=target, location=location)

    def _allied_attack(self, allies: Sequence[Ally], logs: List[str]) -> tuple[int, int]:
        enemies = create_enemy_wave(6, hp=55, atk=9, xp=80)
        logs.append("부하들과 함께 적 돌격대를 공격합니다.")
        xp_reward = 0
        merit_reward = 250
        round_count = 0
        while self.player.is_alive() and any(enemy.is_alive() for enemy in enemies):
            round_count += 1
            logs.append(f"-- 전투 라운드 {round_count} --")
            for ally in allies:
                if not ally.is_alive():
                    continue
                target = next((e for e in enemies if e.is_alive()), None)
                if target is None:
                    break
                target.take_damage(ally.stats.atk)
                logs.append(
                    f"{ally.name} -> {target.name}에게 {ally.stats.atk} 피해 (남은 HP {target.stats.hp})"
                )
                if not target.is_alive():
                    xp_reward += target.xp_reward
                    logs.append(f"{target.name} 격파!")
            if not any(enemy.is_alive() for enemy in enemies):
                break
            for enemy in enemies:
                if not enemy.is_alive():
                    continue
                self.player.take_damage(enemy.stats.atk)
                logs.append(
                    f"{enemy.name}의 공격! {enemy.stats.atk} 피해 (플레이어 HP {self.player.stats.hp})"
                )
                if not self.player.is_alive():
                    logs.append("부대가 지휘관을 잃었습니다!")
                    return xp_reward, 0
        logs.append("돌격대를 격퇴했습니다.")
        return xp_reward, merit_reward

    def _defend_position(self, allies: Sequence[Ally], logs: List[str]) -> tuple[int, int]:
        logs.append("다리 입구 방어 진형을 유지합니다.")
        xp_reward = 90
        merit_reward = 300
        if not self.auto:
            logs.append("수동 플레이에서는 방어 시간을 기다립니다.")
        logs.append("방어 성공! 전공이 누적됩니다.")
        return xp_reward, merit_reward

    def _fight_boss_with_allies(
        self, allies: Sequence[Ally], logs: List[str]
    ) -> dict[str, int]:
        boss = Boss(name="황건적 총대장", stats=Stats(max_hp=240, atk=18), xp_reward=260, merit_reward=350)
        xp = 0
        merit = boss.merit_reward
        round_count = 0
        while boss.is_alive() and self.player.is_alive():
            round_count += 1
            logs.append(f"== 총대장 전투 라운드 {round_count} ==")
            boss.take_damage(self.player.stats.atk)
            logs.append(
                f"플레이어 -> {boss.name}에게 {self.player.stats.atk} 피해 (HP {boss.stats.hp})"
            )
            for ally in allies:
                if not ally.is_alive() or not boss.is_alive():
                    continue
                boss.take_damage(ally.stats.atk)
                logs.append(
                    f"{ally.name} 지원 공격 {ally.stats.atk} 피해 (보스 HP {boss.stats.hp})"
                )
            if not boss.is_alive():
                logs.append("총대장을 쓰러뜨렸습니다! 미션 성공.")
                xp += boss.xp_reward
                logs.extend(self.player.gain_xp(boss.xp_reward))
                logs.extend(self.player.gain_merit(merit))
                break
            self.player.take_damage(boss.stats.atk)
            logs.append(
                f"{boss.name}의 강력한 일격! {boss.stats.atk} 피해 (플레이어 HP {self.player.stats.hp})"
            )
            if not self.player.is_alive():
                logs.append("총대장의 공격으로 쓰러졌습니다...")
                merit = 0
                break
        return {"xp": xp, "merit": merit}


def summarize_outcome(outcome: MissionOutcome) -> str:
    """Builds a concise textual summary suitable for CLI printing."""

    status = "성공" if outcome.success else "실패"
    return (
        f"미션 {status}!\n"
        f"획득 XP: {outcome.xp_gained}\n"
        f"획득 Merit: {outcome.merit_gained}\n"
    )
