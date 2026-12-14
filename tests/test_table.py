"""Pure tests for the live table (no Home Assistant fixtures needed)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from custom_components.ligatracker.model import Match, TableRow, Team
from custom_components.ligatracker.overview import build_table, live_table

NOW = datetime(2026, 10, 24, 15, 0, tzinfo=timezone.utc)
_A, _B = Team(1, "Alpha", "A", None), Team(2, "Beta", "B", None)


def _m(mid: int, hours: float, finished: bool, score: tuple[int, int] | None) -> Match:
    return Match(
        id=mid,
        comp_key="bl1",
        comp_name="Bundesliga",
        kickoff=NOW + timedelta(hours=hours),
        group="1. Spieltag",
        group_order=1,
        team1=_A,
        team2=_B,
        finished=finished,
        final=score if finished else None,
        live=None if finished else score,
        location=None,
    )


def _rows() -> list[TableRow]:
    # after one match: Alpha beat Beta 1:0
    return [
        TableRow(1, "Alpha", 1, 3, 1, 1, 0, 0, 1, 0, 1),
        TableRow(2, "Beta", 2, 0, 1, 0, 0, 1, 0, 1, -1),
    ]


def test_running_match_is_added_and_table_reranked() -> None:
    matches = [_m(1, -200, True, (1, 0)), _m(2, -1, False, (0, 3))]
    first, second = live_table(_rows(), matches, NOW)
    assert (first.name, first.position, first.points, first.played) == ("Beta", 1, 3, 2)
    assert (second.name, second.points, second.goal_difference) == ("Alpha", 3, -2)


def test_result_already_in_the_official_table_is_not_counted_twice() -> None:
    assert live_table(_rows(), [_m(1, -1, False, (1, 0))], NOW) == _rows()


def test_build_table_marks_tracked_and_playing_teams() -> None:
    matches = [_m(1, -200, True, (1, 0)), _m(2, -1, False, (0, 0))]
    data = build_table("bl1", _rows(), matches, {2}, NOW)
    assert data["live"] is True
    alpha, beta = data["table"]
    assert alpha["live_score"] == [0, 0] and alpha["points"] == 4 and alpha["tracked"] is False
    assert beta["tracked"] is True and beta["live"] is True


def test_knockout_games_do_not_enter_a_european_table() -> None:
    matches = [_m(1, -200, True, (1, 0)), _m(2, -100, True, (0, 3))]
    data = build_table("ucl", _rows(), matches, set(), NOW)
    assert [r["points"] for r in data["table"]] == [3, 0] and data["live"] is False
