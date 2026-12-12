"""Heat packing and tournament rules: top 3 from each heat move on."""

from __future__ import annotations

import math
import re
import secrets
from datetime import datetime
from typing import Any

GENERIC_CAR = re.compile(r"^car\s+\d+$", re.I)

LANES = 6
ADVANCE_PER_HEAT = 3
ENTRY_FEE = 1
PAYOUTS = {1: 40, 2: 30, 3: 20, 4: 10}

LANE_COLORS = [
    {"lane": 1, "name": "Blue", "hex": "#4C9AFF"},
    {"lane": 2, "name": "Red", "hex": "#FF5A5A"},
    {"lane": 3, "name": "Yellow", "hex": "#F5C518"},
    {"lane": 4, "name": "Green", "hex": "#3DDC97"},
    {"lane": 5, "name": "Orange", "hex": "#FF8A3D"},
    {"lane": 6, "name": "Purple", "hex": "#C084FC"},
]


def new_id() -> str:
    return secrets.token_hex(4)


def empty_state() -> dict[str, Any]:
    return {
        "racers": [],
        "rounds": [],
        "current_round_id": None,
        "current_heat_id": None,
        "log": [],
        "overlay_mode": "race",
        "podium_reveal": 0,
    }


def clean(value: str) -> str:
    return " ".join(str(value or "").split())


def find_entry(state: dict[str, Any], entry_id: str | None) -> dict[str, Any] | None:
    if not entry_id:
        return None
    return next((r for r in state["racers"] if r["id"] == entry_id), None)


def driver_key(entry: dict[str, Any]) -> str:
    return entry["name"].casefold()


def pack_groups(racer_ids: list[str]) -> list[list[str]]:
    n = len(racer_ids)
    if n == 0:
        return []
    if n <= LANES:
        return [list(racer_ids)]
    heat_count = math.ceil(n / LANES)
    base, extra = divmod(n, heat_count)
    groups: list[list[str]] = []
    index = 0
    for heat in range(heat_count):
        take = base + (1 if heat < extra else 0)
        groups.append(racer_ids[index : index + take])
        index += take
    return groups


def heat_entry_ids(heat: dict[str, Any]) -> list[str]:
    return [lane["racer_id"] for lane in heat["lanes"] if lane["racer_id"]]


def pairwise_meet_counts(state: dict[str, Any]) -> dict[frozenset[str], int]:
    counts: dict[frozenset[str], int] = {}
    for rnd in state["rounds"]:
        for heat in rnd["heats"]:
            ids = heat_entry_ids(heat)
            for index, left in enumerate(ids):
                for right in ids[index + 1 :]:
                    pair = frozenset((left, right))
                    counts[pair] = counts.get(pair, 0) + 1
    return counts


def fleet_meet_total(fleet: list[dict[str, Any]], meets: dict[frozenset[str], int]) -> int:
    total = 0
    for index, left in enumerate(fleet):
        for right in fleet[index + 1 :]:
            total += meets.get(frozenset((left["id"], right["id"])), 0)
    return total


def pack_entries(state: dict[str, Any], racer_ids: list[str]) -> list[list[str]]:
    n = len(racer_ids)
    if n == 0:
        return []
    if n <= LANES:
        return [list(racer_ids)]

    heat_count = math.ceil(n / LANES)
    base, extra = divmod(n, heat_count)
    capacities = [base + (1 if i < extra else 0) for i in range(heat_count)]
    groups: list[list[str]] = [[] for _ in range(heat_count)]
    meets = pairwise_meet_counts(state)
    rounds_done = len(state["rounds"])

    fleets: dict[str, list[dict[str, Any]]] = {}
    for entry_id in racer_ids:
        entry = find_entry(state, entry_id)
        if not entry:
            continue
        fleets.setdefault(driver_key(entry), []).append(entry)

    def same_driver_ids(group: list[str], key: str) -> list[str]:
        siblings: list[str] = []
        for other_id in group:
            other = find_entry(state, other_id)
            if other and driver_key(other) == key:
                siblings.append(other_id)
        return siblings

    ordered_fleets = sorted(
        fleets.values(),
        key=lambda fleet: (-len(fleet), -fleet_meet_total(fleet, meets)),
    )
    for fleet in ordered_fleets:
        key = driver_key(fleet[0])
        start = (rounds_done + sum(ord(char) for char in key)) % heat_count
        cars = sorted(
            fleet,
            key=lambda entry: -sum(
                meets.get(frozenset((entry["id"], other["id"])), 0)
                for other in fleet
                if other["id"] != entry["id"]
            ),
        )
        for entry in cars:
            open_heats = [i for i, group in enumerate(groups) if len(group) < capacities[i]]

            def score(index: int) -> tuple[int, int, int, int]:
                siblings = same_driver_ids(groups[index], key)
                rematches = sum(meets.get(frozenset((entry["id"], sibling)), 0) for sibling in siblings)
                rotate = (index - start) % heat_count
                return (len(siblings), rematches, len(groups[index]), rotate)

            groups[min(open_heats, key=score)].append(entry["id"])
    return groups


def round_name(round_number: int, remaining: int) -> str:
    if remaining <= LANES:
        return "Championship"
    if remaining <= LANES * 2:
        return "Semifinals"
    return f"Round {round_number}"


def is_championship(rnd: dict[str, Any] | None) -> bool:
    return bool(rnd) and rnd.get("kind") == "championship"


def championship_lane_order(racer_ids: list[str], shift: int) -> list[str | None]:
    assignment: list[str | None] = []
    for lane in range(LANES):
        slot = (lane - shift) % LANES
        assignment.append(racer_ids[slot] if slot < len(racer_ids) else None)
    return assignment


def make_heat(number: int, racer_ids: list[str | None], kind: str = "") -> dict[str, Any]:
    padded: list[str | None] = list(racer_ids)
    while len(padded) < LANES:
        padded.append(None)
    lanes = []
    for lane in range(1, LANES + 1):
        lanes.append({"lane": lane, "racer_id": padded[lane - 1], "place": None})
    heat = {
        "id": new_id(),
        "number": number,
        "status": "pending",
        "lanes": lanes,
    }
    if kind:
        heat["kind"] = kind
    return heat


def make_championship_round(round_number: int, racer_ids: list[str]) -> dict[str, Any]:
    heats = [make_heat(shift + 1, championship_lane_order(racer_ids, shift)) for shift in range(LANES)]
    return {
        "id": new_id(),
        "number": round_number,
        "name": "Championship",
        "kind": "championship",
        "heats": heats,
    }


def make_round(state: dict[str, Any], round_number: int, racer_ids: list[str]) -> dict[str, Any]:
    if len(racer_ids) <= LANES:
        return make_championship_round(round_number, racer_ids)
    groups = pack_entries(state, racer_ids)
    heats = [make_heat(i + 1, group) for i, group in enumerate(groups)]
    return {
        "id": new_id(),
        "number": round_number,
        "name": round_name(round_number, len(racer_ids)),
        "kind": "qualifying",
        "heats": heats,
    }


def find_round(state: dict[str, Any], round_id: str | None) -> dict[str, Any] | None:
    if not round_id:
        return None
    return next((r for r in state["rounds"] if r["id"] == round_id), None)


def find_round_for_heat(state: dict[str, Any], heat_id: str | None) -> dict[str, Any] | None:
    if not heat_id:
        return None
    for rnd in state["rounds"]:
        if any(heat["id"] == heat_id for heat in rnd["heats"]):
            return rnd
    return None


def find_heat(state: dict[str, Any], heat_id: str | None) -> dict[str, Any] | None:
    if not heat_id:
        return None
    for rnd in state["rounds"]:
        for heat in rnd["heats"]:
            if heat["id"] == heat_id:
                return heat
    return None


def heat_racers(heat: dict[str, Any]) -> list[dict[str, Any]]:
    return [lane for lane in heat["lanes"] if lane["racer_id"]]


def assigned_places(heat: dict[str, Any]) -> list[dict[str, Any]]:
    return [lane for lane in heat_racers(heat) if lane["place"] is not None]


def places_needed(state: dict[str, Any], heat: dict[str, Any]) -> int:
    count = len(heat_racers(heat))
    if is_championship(find_round_for_heat(state, heat["id"])):
        return count
    return min(ADVANCE_PER_HEAT, count)


def ready_to_lock(state: dict[str, Any], heat: dict[str, Any]) -> bool:
    return len(assigned_places(heat)) >= places_needed(state, heat)


def max_place(state: dict[str, Any], heat: dict[str, Any]) -> int:
    return places_needed(state, heat)


def advancing_from_heat(heat: dict[str, Any]) -> list[str]:
    placed = assigned_places(heat)
    placed.sort(key=lambda lane: lane["place"])
    return [lane["racer_id"] for lane in placed[:ADVANCE_PER_HEAT]]


def advancing_from_round(rnd: dict[str, Any]) -> list[str]:
    if is_championship(rnd):
        return []
    moved: list[str] = []
    for heat in rnd["heats"]:
        if heat["status"] == "complete":
            moved.extend(advancing_from_heat(heat))
    return moved


def championship_field(rnd: dict[str, Any]) -> list[str]:
    seen: list[str] = []
    for heat in rnd["heats"]:
        for racer_id in heat_entry_ids(heat):
            if racer_id not in seen:
                seen.append(racer_id)
    return seen


def championship_standings(state: dict[str, Any], rnd: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not is_championship(rnd):
        return []
    totals: dict[str, list[int]] = {racer_id: [] for racer_id in championship_field(rnd)}
    tiebreaks: dict[str, list[int]] = {racer_id: [] for racer_id in championship_field(rnd)}
    for heat in rnd["heats"]:
        bucket = tiebreaks if heat.get("kind") == "tiebreak" else totals
        for lane in assigned_places(heat):
            bucket.setdefault(lane["racer_id"], []).append(int(lane["place"]))
    rows = []
    for racer_id, places in totals.items():
        tb = tiebreaks.get(racer_id) or []
        firsts = places.count(1)
        seconds = places.count(2)
        thirds = places.count(3)
        rows.append({
            **entry_view(state, racer_id),
            "places": places,
            "tiebreak_places": tb,
            "races": len(places),
            "total": sum(places),
            "firsts": firsts,
            "seconds": seconds,
            "thirds": thirds,
        })
    rows.sort(key=lambda row: (
        row["total"] if row["races"] else 10**9,
        tuple(row["tiebreak_places"]),
        row["display_name"].casefold(),
    ))
    dollars = allocate_pot(len(state["racers"]))
    index = 0
    while index < len(rows):
        end = index + 1
        while end < len(rows) and standing_tie_key(rows[end]) == standing_tie_key(rows[index]):
            end += 1
        place = index + 1
        size = end - index
        pool = sum(dollars[slot - 1] for slot in range(place, place + size) if 1 <= slot <= 4)
        each = pool // size if size else 0
        for row in rows[index:end]:
            row["place"] = place
            row["tied"] = size > 1
            row["payout"] = PAYOUTS.get(place) if size == 1 else None
            row["payout_amount"] = each
        index = end
    return rows


def standing_tie_key(row: dict[str, Any]) -> tuple:
    return (row["total"], tuple(row.get("tiebreak_places") or ()))


def standings_have_ties(standings: list[dict[str, Any]]) -> bool:
    seen: dict[tuple, int] = {}
    for row in standings:
        if not row.get("races"):
            continue
        key = standing_tie_key(row)
        seen[key] = seen.get(key, 0) + 1
    return any(count > 1 for count in seen.values())


def tied_runoff_groups(standings: list[dict[str, Any]]) -> list[list[str]]:
    groups: list[list[str]] = []
    raced = [row for row in standings if row.get("races")]
    index = 0
    while index < len(raced):
        key = standing_tie_key(raced[index])
        end = index + 1
        while end < len(raced) and standing_tie_key(raced[end]) == key:
            end += 1
        if end - index > 1:
            groups.append([row["id"] for row in raced[index:end]])
        index = end
    groups.reverse()
    return groups


def queue_championship_tiebreaks(state: dict[str, Any], rnd: dict[str, Any]) -> bool:
    groups = tied_runoff_groups(championship_standings(state, rnd))
    if not groups:
        return False
    for group in groups:
        rnd["heats"].append(make_heat(len(rnd["heats"]) + 1, group, kind="tiebreak"))
    return True


def championship_heats_done(rnd: dict[str, Any] | None) -> bool:
    return bool(rnd and is_championship(rnd) and rnd["heats"] and all(heat["status"] == "complete" for heat in rnd["heats"]))


def championship_resolved(state: dict[str, Any], rnd: dict[str, Any] | None) -> bool:
    return championship_heats_done(rnd) and not standings_have_ties(championship_standings(state, rnd))


def reveal_groups(standings: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    places = []
    for row in standings:
        place = int(row.get("place") or 0)
        if place and place not in places:
            places.append(place)
    places.sort(reverse=True)
    return [[row for row in standings if row.get("place") == place] for place in places]


def reveal_cue(group: list[dict[str, Any]] | None) -> dict[str, Any] | None:
    if not group:
        return None
    names = [row.get("display_name") or row.get("name") or "" for row in group]
    first = group[0]
    return {
        "place": first.get("place"),
        "tied": len(group) > 1,
        "display_name": ", ".join(names),
        "name": first.get("name"),
        "car": "" if len(group) > 1 else first.get("car") or "",
        "ids": [row["id"] for row in group],
        "group_size": len(group),
    }


def clamped_reveal(state: dict[str, Any], standings: list[dict[str, Any]]) -> int:
    total = len(reveal_groups(standings))
    try:
        count = int(state.get("podium_reveal") or 0)
    except (TypeError, ValueError):
        count = 0
    return max(0, min(count, total))


def apply_reveal(state: dict[str, Any], standings: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any] | None, dict[str, Any] | None]:
    groups = reveal_groups(standings)
    count = clamped_reveal(state, standings)
    shown = {row["id"] for group in groups[:count] for row in group}
    fresh_ids = {row["id"] for row in groups[count - 1]} if count else set()
    for row in standings:
        row["revealed"] = row["id"] in shown
        row["fresh"] = row["id"] in fresh_ids
    latest = reveal_cue(groups[count - 1] if count else None)
    nxt = reveal_cue(groups[count] if count < len(groups) else None)
    return standings, latest, nxt


def next_car_label(state: dict[str, Any], name: str) -> str:
    count = sum(1 for racer in state["racers"] if racer["name"].casefold() == name.casefold())
    return f"Car {count + 1}"


def entry_display(state: dict[str, Any], racer: dict[str, Any]) -> str:
    siblings = [row for row in state["racers"] if row["name"].casefold() == racer["name"].casefold()]
    car = racer.get("car") or ""
    if len(siblings) == 1 and (not car or GENERIC_CAR.match(car)):
        return racer["name"]
    return f"{racer['name']} · {car}" if car else racer["name"]


def entry_view(state: dict[str, Any], racer_id: str | None) -> dict[str, Any]:
    racer = find_entry(state, racer_id)
    if not racer:
        return {"id": racer_id, "name": "", "car": "", "display_name": ""}
    return {
        "id": racer["id"],
        "name": racer["name"],
        "car": racer.get("car") or "",
        "display_name": entry_display(state, racer),
    }


def next_pending_heat(rnd: dict[str, Any]) -> dict[str, Any] | None:
    return next((h for h in rnd["heats"] if h["status"] != "complete"), None)


def ensure_log(state: dict[str, Any]) -> list[dict[str, Any]]:
    log = state.setdefault("log", [])
    return log


def lane_meta(lane_number: int) -> dict[str, Any]:
    return next((color for color in LANE_COLORS if color["lane"] == lane_number), {"name": f"Lane {lane_number}", "hex": "#888"})


def append_heat_log(state: dict[str, Any], heat: dict[str, Any], rnd: dict[str, Any]) -> None:
    now = datetime.now().isoformat(timespec="seconds")
    log = ensure_log(state)
    for lane in heat["lanes"]:
        if not lane["racer_id"] or lane["place"] is None:
            continue
        view = entry_view(state, lane["racer_id"])
        color = lane_meta(lane["lane"])
        log.append({
            "id": new_id(),
            "at": now,
            "kind": "result",
            "voided": False,
            "round_id": rnd["id"],
            "round_name": rnd["name"],
            "heat_id": heat["id"],
            "heat_number": heat["number"],
            "championship": is_championship(rnd),
            "racer_id": lane["racer_id"],
            "name": view["name"],
            "car": view["car"],
            "display_name": view["display_name"],
            "lane": lane["lane"],
            "lane_name": color["name"],
            "lane_hex": color["hex"],
            "place": lane["place"],
        })


def void_log(state: dict[str, Any], *, heat_id: str | None = None, round_id: str | None = None, kind: str) -> None:
    now = datetime.now().isoformat(timespec="seconds")
    log = ensure_log(state)
    for entry in log:
        if entry.get("kind") != "result" or entry.get("voided"):
            continue
        if heat_id and entry.get("heat_id") == heat_id:
            entry["voided"] = True
        elif round_id and entry.get("round_id") == round_id:
            entry["voided"] = True
    log.append({
        "id": new_id(),
        "at": now,
        "kind": kind,
        "voided": False,
        "heat_id": heat_id,
        "round_id": round_id,
    })


def car_histories(state: dict[str, Any]) -> list[dict[str, Any]]:
    histories: dict[str, dict[str, Any]] = {}
    for entry in ensure_log(state):
        if entry.get("kind") != "result":
            continue
        racer_id = entry["racer_id"]
        bucket = histories.setdefault(
            racer_id,
            {**entry_view(state, racer_id), "results": []},
        )
        bucket["results"].append(entry)
    rows = []
    for bucket in histories.values():
        official = [row for row in bucket["results"] if not row.get("voided")]
        rows.append({
            **bucket,
            "starts": len(official),
            "best": min((row["place"] for row in official), default=None),
        })
    rows.sort(key=lambda row: row["display_name"].casefold())
    return rows


def money(cents: int) -> str:
    return str(int(round(cents / 100)))


def round_half_up(value: float) -> int:
    return int(value + 0.5)


def allocate_pot(car_count: int) -> list[int]:
    pot = max(0, int(car_count)) * ENTRY_FEE
    places = sorted(PAYOUTS)
    dollars = [round_half_up(pot * PAYOUTS[place] / 100) for place in places]
    while sum(dollars) > pot:
        for index in range(len(dollars) - 1, -1, -1):
            if dollars[index] > 0:
                dollars[index] -= 1
                break
        else:
            break
    changed = True
    while changed:
        changed = False
        for index in range(len(dollars) - 1, 0, -1):
            if dollars[index] >= dollars[index - 1] and dollars[index] > 0:
                dollars[index] -= 1
                changed = True
    while sum(dollars) < pot:
        dollars[0] += 1
    return dollars


def pot_sheet(car_count: int, standings: list[dict[str, Any]], finished: bool) -> dict[str, Any]:
    cars = max(0, int(car_count))
    pot_cents = cars * ENTRY_FEE * 100
    places = sorted(PAYOUTS)
    dollars = allocate_pot(cars)
    shares = []
    for place, amount in zip(places, dollars):
        percent = PAYOUTS[place]
        cents = amount * 100
        winner = ""
        if finished:
            holders = [item for item in standings if item.get("place") == place]
            names = [item.get("display_name") or "" for item in holders if item.get("display_name")]
            if len(names) > 1:
                winner = "Tie · " + " · ".join(names)
            elif names:
                winner = names[0]
        shares.append({
            "place": place,
            "percent": percent,
            "cents": cents,
            "amount": amount,
            "amount_text": str(amount),
            "winner": winner,
        })
    return {
        "cars_entered": cars,
        "entry_fee": ENTRY_FEE,
        "entry_fee_text": str(ENTRY_FEE),
        "pot_cents": pot_cents,
        "pot": cars * ENTRY_FEE,
        "pot_text": str(cars * ENTRY_FEE),
        "shares": shares,
    }


def decorate(state: dict[str, Any]) -> dict[str, Any]:
    current_round = find_round(state, state["current_round_id"])
    current_heat = find_heat(state, state["current_heat_id"])
    advancing_ids = advancing_from_round(current_round) if current_round else []
    last_round = state["rounds"][-1] if state["rounds"] else None
    champ_round = current_round if is_championship(current_round) else (
        last_round if is_championship(last_round) else None
    )
    standings = championship_standings(state, champ_round)
    tournament_over = championship_resolved(state, champ_round)
    standings, latest_reveal, next_reveal = apply_reveal(state, standings)

    return {
        **state,
        "lane_colors": LANE_COLORS,
        "current_round": current_round,
        "current_heat": current_heat,
        "racers": [entry_view(state, racer["id"]) for racer in state["racers"]],
        "advancing": [entry_view(state, rid) for rid in advancing_ids],
        "championship": is_championship(current_round) or tournament_over,
        "standings": standings,
        "place_choices": list(range(1, max_place(state, current_heat) + 1)) if current_heat else [1, 2, 3],
        "can_start": len(state["racers"]) >= 2 and not state["rounds"],
        "can_complete_heat": bool(
            current_heat
            and current_heat["status"] != "complete"
            and ready_to_lock(state, current_heat)
        ),
        "can_next_round": bool(
            current_round
            and not is_championship(current_round)
            and all(h["status"] == "complete" for h in current_round["heats"])
            and not tournament_over
            and len(advancing_ids) >= 2
        ),
        "can_replay_heat": bool(current_heat and heat_has_results(current_heat)),
        "can_replay_round": bool(current_round and any(heat_has_results(heat) for heat in current_round["heats"])),
        "payouts": PAYOUTS,
        "cars_entered": len(state["racers"]),
        "pot": pot_sheet(len(state["racers"]), standings, tournament_over),
        "tournament_over": tournament_over,
        "overlay_mode": state.get("overlay_mode") or "race",
        "can_show_podium": tournament_over,
        "podium_reveal": clamped_reveal(state, standings),
        "podium_latest": latest_reveal,
        "podium_next": next_reveal,
        "can_reveal_next": bool(tournament_over and next_reveal),
        "can_reveal_back": bool(tournament_over and clamped_reveal(state, standings) > 0),
        "podium": [row for row in standings if (row.get("place") or 99) <= 4] if tournament_over else [],
        "log": list(ensure_log(state)),
        "recent_log": [entry for entry in reversed(ensure_log(state)) if entry.get("kind") == "result" and not entry.get("voided")][:12],
        "car_histories": car_histories(state),
    }


def apply_action(state: dict[str, Any], action: dict[str, Any]) -> dict[str, Any]:
    kind = action.get("type")
    if kind == "add_racer":
        return add_racer(state, action.get("name", ""), action.get("car", ""))
    if kind == "remove_racer":
        return remove_racer(state, action.get("id", ""))
    if kind == "start_tournament":
        return start_tournament(state)
    if kind == "set_heat":
        return set_heat(state, action.get("id", ""))
    if kind == "set_place":
        return set_place(state, action.get("heat_id", ""), action.get("racer_id", ""), action.get("place"))
    if kind == "complete_heat":
        return complete_heat(state, action.get("heat_id", ""))
    if kind == "next_round":
        return next_round(state)
    if kind == "replay_heat":
        return replay_heat(state, action.get("heat_id", ""))
    if kind == "replay_round":
        return replay_round(state, action.get("round_id", ""))
    if kind == "set_overlay":
        return set_overlay(state, action.get("mode", "race"))
    if kind == "reveal_podium":
        return reveal_podium(state, action.get("step", "next"))
    if kind == "reset":
        return empty_state()
    raise ValueError(f"Unknown action: {kind}")


def add_racer(state: dict[str, Any], name: str, car: str = "") -> dict[str, Any]:
    name = clean(name)
    car = clean(car)
    if not name:
        raise ValueError("Name is required")
    if state["rounds"]:
        raise ValueError("Roster is locked after heats start. Reset to change names.")
    if not car:
        car = next_car_label(state, name)
    if any(
        racer["name"].casefold() == name.casefold() and racer.get("car", "").casefold() == car.casefold()
        for racer in state["racers"]
    ):
        raise ValueError("That person already entered that car")
    state["racers"].append({"id": new_id(), "name": name, "car": car})
    return state


def remove_racer(state: dict[str, Any], racer_id: str) -> dict[str, Any]:
    if state["rounds"]:
        raise ValueError("Roster is locked after heats start. Reset to change names.")
    state["racers"] = [r for r in state["racers"] if r["id"] != racer_id]
    return state


def start_tournament(state: dict[str, Any]) -> dict[str, Any]:
    if state["rounds"]:
        raise ValueError("Tournament already started")
    ids = [r["id"] for r in state["racers"]]
    if len(ids) < 2:
        raise ValueError("Need at least two racers")
    rnd = make_round(state, 1, ids)
    rnd["heats"][0]["status"] = "live"
    state["rounds"] = [rnd]
    state["current_round_id"] = rnd["id"]
    state["current_heat_id"] = rnd["heats"][0]["id"]
    return state


def set_heat(state: dict[str, Any], heat_id: str) -> dict[str, Any]:
    heat = find_heat(state, heat_id)
    if not heat:
        raise ValueError("Heat not found")
    for rnd in state["rounds"]:
        if any(h["id"] == heat_id for h in rnd["heats"]):
            state["current_round_id"] = rnd["id"]
            break
    if heat["status"] == "pending":
        current = find_heat(state, state["current_heat_id"])
        if current and current["status"] == "live" and current["id"] != heat_id:
            current["status"] = "pending"
        heat["status"] = "live"
    state["current_heat_id"] = heat_id
    return state


def set_place(state: dict[str, Any], heat_id: str, racer_id: str, place: Any) -> dict[str, Any]:
    heat = find_heat(state, heat_id)
    if not heat:
        raise ValueError("Heat not found")
    if heat["status"] == "complete":
        raise ValueError("Heat is already locked")
    if place is not None:
        place = int(place)
        allowed = max_place(state, heat)
        if place < 1 or place > allowed:
            raise ValueError(f"Place must be between 1 and {allowed}")
    target = next((lane for lane in heat["lanes"] if lane["racer_id"] == racer_id), None)
    if not target:
        raise ValueError("Racer is not in this heat")
    if place is None:
        target["place"] = None
        return state
    for lane in heat["lanes"]:
        if lane["racer_id"] == racer_id:
            lane["place"] = place
        elif lane["place"] == place:
            lane["place"] = None
    if heat["status"] == "pending":
        heat["status"] = "live"
        state["current_heat_id"] = heat["id"]
    return state


def heat_has_results(heat: dict[str, Any]) -> bool:
    return heat["status"] == "complete" or any(lane["place"] is not None for lane in heat["lanes"])


def clear_heat_results(heat: dict[str, Any]) -> None:
    heat["status"] = "live"
    for lane in heat["lanes"]:
        lane["place"] = None


def replay_heat(state: dict[str, Any], heat_id: str) -> dict[str, Any]:
    heat = find_heat(state, heat_id)
    rnd = find_round_for_heat(state, heat_id)
    if not heat or not rnd:
        raise ValueError("Heat not found")
    if rnd["id"] != state["rounds"][-1]["id"]:
        raise ValueError("Only a heat in the current round can be replayed")
    if not heat_has_results(heat):
        raise ValueError("This heat has nothing to replay")
    for other in rnd["heats"]:
        if other["id"] != heat_id and other["status"] == "live":
            other["status"] = "pending"
    void_log(state, heat_id=heat_id, kind="replay_heat")
    clear_heat_results(heat)
    if is_championship(rnd) and heat.get("kind") != "tiebreak":
        rnd["heats"] = [row for row in rnd["heats"] if row.get("kind") != "tiebreak"]
    state["current_round_id"] = rnd["id"]
    state["current_heat_id"] = heat_id
    state["overlay_mode"] = "race"
    state["podium_reveal"] = 0
    return state


def replay_round(state: dict[str, Any], round_id: str = "") -> dict[str, Any]:
    rnd = find_round(state, round_id) if round_id else find_round(state, state["current_round_id"])
    if not rnd:
        raise ValueError("No current round")
    if rnd["id"] != state["rounds"][-1]["id"]:
        raise ValueError("Only the current round can be replayed")
    if not any(heat_has_results(heat) for heat in rnd["heats"]):
        raise ValueError("This round has nothing to replay")
    void_log(state, round_id=rnd["id"], kind="replay_round")
    rnd["heats"] = [heat for heat in rnd["heats"] if heat.get("kind") != "tiebreak"]
    for heat in rnd["heats"]:
        for lane in heat["lanes"]:
            lane["place"] = None
        heat["status"] = "pending"
    rnd["heats"][0]["status"] = "live"
    state["current_round_id"] = rnd["id"]
    state["current_heat_id"] = rnd["heats"][0]["id"]
    state["overlay_mode"] = "race"
    state["podium_reveal"] = 0
    return state


def set_overlay(state: dict[str, Any], mode: str) -> dict[str, Any]:
    if mode not in ("race", "podium"):
        raise ValueError("Overlay must be race or podium")
    last = state["rounds"][-1] if state["rounds"] else None
    finished = championship_resolved(state, last)
    if mode == "podium" and not finished:
        raise ValueError("Full-screen podium is available after the championship")
    state["overlay_mode"] = mode
    if mode == "podium" and not state.get("podium_reveal"):
        state["podium_reveal"] = 0
    return state


def champ_round_if_finished(state: dict[str, Any]) -> dict[str, Any]:
    last = state["rounds"][-1] if state["rounds"] else None
    if not is_championship(last) or not last:
        raise ValueError("Podium reveal is available after the championship")
    if not championship_resolved(state, last):
        raise ValueError("Finish every championship race, including tie-breaks, before the reveal")
    return last


def reveal_podium(state: dict[str, Any], step: str) -> dict[str, Any]:
    rnd = champ_round_if_finished(state)
    standings = championship_standings(state, rnd)
    total = len(reveal_groups(standings))
    current = clamped_reveal(state, standings)
    if step == "next":
        if current >= total:
            raise ValueError("Everyone is already on the podium")
        state["podium_reveal"] = current + 1
    elif step == "back":
        state["podium_reveal"] = max(0, current - 1)
    elif step == "all":
        state["podium_reveal"] = total
    elif step == "reset":
        state["podium_reveal"] = 0
    else:
        raise ValueError("Reveal step must be next, back, all, or reset")
    state["overlay_mode"] = "podium"
    return state


def complete_heat(state: dict[str, Any], heat_id: str) -> dict[str, Any]:
    heat = find_heat(state, heat_id)
    if not heat:
        raise ValueError("Heat not found")
    needed = places_needed(state, heat)
    if not ready_to_lock(state, heat):
        if is_championship(find_round_for_heat(state, heat_id)):
            raise ValueError(f"Rank all {needed} cars before locking this race")
        raise ValueError(f"Pick the top {needed} before locking this heat")
    heat["status"] = "complete"
    rnd = find_round_for_heat(state, heat_id) or find_round(state, state["current_round_id"])
    if rnd:
        append_heat_log(state, heat, rnd)
    rnd = find_round(state, state["current_round_id"])
    nxt = next_pending_heat(rnd) if rnd else None
    if nxt:
        nxt["status"] = "live"
        state["current_heat_id"] = nxt["id"]
    elif is_championship(rnd) and all(heat["status"] == "complete" for heat in rnd["heats"]):
        if queue_championship_tiebreaks(state, rnd):
            follow = next_pending_heat(rnd)
            if follow:
                follow["status"] = "live"
                state["current_heat_id"] = follow["id"]
            state["overlay_mode"] = "race"
        else:
            state["overlay_mode"] = "podium"
            state["podium_reveal"] = 0
    return state


def next_round(state: dict[str, Any]) -> dict[str, Any]:
    current = find_round(state, state["current_round_id"])
    if not current:
        raise ValueError("No current round")
    if not all(h["status"] == "complete" for h in current["heats"]):
        raise ValueError("Finish every heat in this round first")
    moved = advancing_from_round(current)
    if len(moved) < 2:
        raise ValueError("Not enough cars moving on")
    if is_championship(current):
        raise ValueError("Championship is the last round")
    nxt = make_round(state, current["number"] + 1, moved)
    nxt["heats"][0]["status"] = "live"
    state["rounds"].append(nxt)
    state["current_round_id"] = nxt["id"]
    state["current_heat_id"] = nxt["heats"][0]["id"]
    return state
