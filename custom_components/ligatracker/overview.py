"""Structured overviews of teams and competitions (data of the cards). No HA imports."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import Any

from .const import COMPETITION_LOGOS, COMPETITIONS
from .model import Match, TableRow, last_match, live_match, next_match, select_matchdays

# Domestic leagues come first ("Liga"), everything else is listed under "other competitions".
LEAGUE_KEYS = ("bl1", "bl2", "bl3")


def _match_dict(match: Match, team_id: int | None) -> dict[str, Any]:
    score = match.final if match.finished else match.live
    result = None
    if team_id is not None and match.finished and match.final is not None:
        own, opp = match.score_for(team_id, match.final) or (0, 0)
        result = "win" if own > opp else "loss" if own < opp else "draw"
    return {
        "home": match.team1.name,
        "home_short": match.team1.short,
        "home_logo": match.team1.icon,
        "away": match.team2.name,
        "away_short": match.team2.short,
        "away_logo": match.team2.icon,
        "score": list(score) if score is not None else None,
        "kickoff": match.kickoff.isoformat(),
        "matchday": match.group,
        "venue": match.location,
        "team_is_home": match.is_home(team_id) if team_id is not None else None,
        "result": result,
        "finished": match.finished,
    }


def _table_dict(rows: list[TableRow], team_id: int) -> dict[str, Any] | None:
    row = next((r for r in rows if r.team_id == team_id), None)
    if row is None:
        return None
    return {
        "position": row.position,
        "points": row.points,
        "played": row.played,
        "goal_difference": row.goal_difference,
    }


def build_overview(
    team_id: int,
    team_name: str,
    team_logo: str | None,
    matches_by_comp: dict[str, list[Match]],
    tables: dict[str, list[TableRow]],
    now: datetime,
) -> dict[str, Any]:
    """Competitions the team plays in, leagues first, each with table/last/next/live."""
    competitions: list[dict[str, Any]] = []
    for key, comp in COMPETITIONS.items():
        mine = sorted((m for m in matches_by_comp.get(key, []) if m.involves(team_id)), key=lambda m: m.kickoff)
        if not mine:
            continue
        last, nxt, live = last_match(mine), next_match(mine, now), live_match(mine, now)
        competitions.append(
            {
                "key": key,
                "name": comp["name"],
                "league": key in LEAGUE_KEYS,
                "table": _table_dict(tables.get(key, []), team_id),
                "last": _match_dict(last, team_id) if last else None,
                "next": _match_dict(nxt, team_id) if nxt else None,
                "live": _match_dict(live, team_id) if live else None,
            }
        )
    competitions.sort(key=lambda c: not c["league"])  # stable: leagues first
    return {
        "team": {"id": team_id, "name": team_name, "logo": team_logo},
        "competitions": competitions,
    }


def build_league_overview(key: str, matches: list[Match], now: datetime) -> dict[str, Any]:
    """Last and next matchday of a competition (data of the league card)."""
    last, nxt = select_matchdays(matches, now)

    def day(ms: list[Match] | None) -> dict[str, Any] | None:
        if not ms:
            return None
        return {
            "name": ms[0].group,
            "order": ms[0].group_order,
            "matches": [{**_match_dict(m, None), "live": m.is_live(now)} for m in ms],
        }

    return {
        "competition": {
            "key": key,
            "name": COMPETITIONS[key]["name"],
            "logo": COMPETITION_LOGOS.get(key),
        },
        "last": day(last),
        "next": day(nxt),
    }


def _counted(match: Match, now: datetime) -> tuple[int, int] | None:
    """Score of a match as it enters the table: final result or running score."""
    if match.finished:
        return match.final
    return match.live if match.is_live(now) else None


def _add_result(row: TableRow, own: int, opp: int) -> TableRow:
    return replace(
        row,
        points=row.points + (3 if own > opp else 1 if own == opp else 0),
        played=row.played + 1,
        won=row.won + (own > opp),
        draw=row.draw + (own == opp),
        lost=row.lost + (own < opp),
        goals_for=row.goals_for + own,
        goals_against=row.goals_against + opp,
        goal_difference=row.goal_difference + own - opp,
    )


def live_table(rows: list[TableRow], matches: list[Match], now: datetime) -> list[TableRow]:
    """Add the results the official table does not contain yet and re-rank.

    A team that has played fewer games in the table than it has results (finished or
    running) gets its latest ones added. Starting from the official table keeps point
    deductions, and results already included by OpenLigaDB are not counted twice.
    """
    out: list[TableRow] = []
    changed = False
    for row in rows:
        results = sorted(
            (m for m in matches if m.involves(row.team_id) and _counted(m, now) is not None),
            key=lambda m: m.kickoff,
        )
        missing = len(results) - row.played
        if missing > 0:
            changed = True
            for m in results[-missing:]:
                row = _add_result(row, *m.score_for(row.team_id, _counted(m, now)))
        out.append(row)
    if not changed:
        return out
    out.sort(key=lambda r: (-r.points, -r.goal_difference, -r.goals_for, r.position))
    return [replace(r, position=pos) for pos, r in enumerate(out, start=1)]


def _league_phase_table(rows: list[TableRow], matches: list[Match], now: datetime) -> list[TableRow]:
    """Live table of a European league phase, without the knockout games.

    OpenLigaDB counts knockout results into its table, so teams with more games there
    than in the league phase are recalculated from the league phase matches.
    """
    phase = [m for m in matches if "spieltag" in m.group.lower() or m.group == "Ligaphase"]
    knockout = [m for m in matches if m not in phase and _counted(m, now) is not None]
    if not phase:
        return rows
    if knockout:
        rows = [
            TableRow(r.team_id, r.name, r.position, 0, 0, 0, 0, 0, 0, 0, 0)
            if r.played > sum(m.involves(r.team_id) and _counted(m, now) is not None for m in phase)
            else r
            for r in rows
        ]
    return live_table(rows, phase, now)


def build_table(
    key: str,
    rows: list[TableRow],
    matches: list[Match],
    tracked: set[int],
    now: datetime,
) -> dict[str, Any]:
    """Full table of a competition (data of the table card)."""
    teams = {t.id: t for m in matches for t in (m.team1, m.team2) if t.icon}
    teams.update(
        {t.id: t for m in matches for t in (m.team1, m.team2) if (t.icon or "").startswith("https://")}
    )
    running = [m for m in matches if m.is_live(now)]
    if key in LEAGUE_KEYS:
        rows = live_table(rows, matches, now)
    else:
        rows = _league_phase_table(rows, matches, now)

    def row_dict(row: TableRow) -> dict[str, Any]:
        team = teams.get(row.team_id)
        match = next((m for m in running if m.involves(row.team_id)), None)
        score = match.score_for(row.team_id, match.live) if match else None
        return {
            "position": row.position,
            "name": row.name,
            "short": team.short if team else row.name,
            "logo": team.icon if team else None,
            "played": row.played,
            "won": row.won,
            "draw": row.draw,
            "lost": row.lost,
            "goals_for": row.goals_for,
            "goals_against": row.goals_against,
            "goal_difference": row.goal_difference,
            "points": row.points,
            "tracked": row.team_id in tracked,
            "live": match is not None,
            "live_score": list(score) if score else None,
        }

    return {
        "competition": {
            "key": key,
            "name": COMPETITIONS[key]["name"],
            "logo": COMPETITION_LOGOS.get(key),
        },
        "live": bool(running),
        "table": [row_dict(r) for r in rows],
    }
