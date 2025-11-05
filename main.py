"""Command line entry point for the Calm Ssamtastic War v0.1 prototype."""

from __future__ import annotations

import argparse
from typing import Iterable

from game import MissionRunner, Player, Rank
from game.entities import Stats
from game.mission import summarize_outcome


def print_hud(player: Player) -> None:
    """Render a lightweight HUD in text form."""

    rank = "십부장" if player.rank == Rank.CENTURION else "병사"
    print(
        f"Rank: {rank} | Level: {player.level} | HP: {player.stats.hp}/{player.stats.max_hp} "
        f"| ATK: {player.stats.atk} | XP: {player.xp}/{player.xp_to_next} | Merit: {player.merit}"
    )


def run_mission(player: Player, *, auto: bool, show_logs: bool) -> None:
    runner = MissionRunner(player, auto=auto)
    outcome = runner.run()
    if show_logs:
        print("\n".join(outcome.logs))
    print(summarize_outcome(outcome))
    print_hud(player)


def main(argv: Iterable[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="침착한 쌈국지 v0.1 단일 미션 데모")
    parser.add_argument("--manual", action="store_true", help="직접 명령을 선택합니다.")
    parser.add_argument(
        "--show-logs", action="store_true", help="미션 진행 로그를 상세히 출력합니다."
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    auto = not args.manual
    player = Player(name="플레이어", stats=Stats(max_hp=130, atk=12))

    print("=== Calm Ssamtastic War v0.1 ===")
    print("첫 번째 미션: 황건적 토벌")
    print_hud(player)
    run_mission(player, auto=auto, show_logs=args.show_logs)

    if player.rank == Rank.CENTURION:
        print("\n십부장으로 진급했습니다! 지휘관으로서 미션에 재도전합니다.")
        run_mission(player, auto=auto, show_logs=args.show_logs)
    else:
        print("\n아직 십부장에 도달하지 못했습니다. 전공을 더 쌓아야 합니다.")


if __name__ == "__main__":  # pragma: no cover - manual execution guard
    main()
