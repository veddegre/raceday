#!/usr/bin/env python3
"""Run a department-sized tournament through Race Day.

In-process (does not touch a live event):

    python3 load_test.py
    python3 load_test.py --cars 120 --per-driver 3

Against a running server (wipes operator state — use only on a test box):

    python3 load_test.py --http https://rd.vdrs.fyi --reset
    python3 load_test.py --http https://rd.vdrs.fyi --reset --password SECRET

OBS-style overlay pollers run in the background during the HTTP run.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import threading
import time
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

from logic import (
    LANES,
    apply_action,
    championship_lane_order,
    decorate,
    empty_state,
    places_needed,
)

ROOT = Path(__file__).resolve().parent


def roster(cars: int, per_driver: int) -> list[tuple[str, str]]:
    if cars < 2:
        raise ValueError("Need at least two cars")
    if per_driver < 1:
        raise ValueError("--per-driver must be at least 1")
    entries: list[tuple[str, str]] = []
    driver = 1
    while len(entries) < cars:
        take = min(per_driver, cars - len(entries))
        name = f"Driver {driver:02d}"
        for n in range(1, take + 1):
            entries.append((name, f"Car {n}"))
        driver += 1
    return entries


def finish_order(entries: list[dict], heat: dict) -> list[str]:
    # Rank the car, not the lane. Championship rotates every car through every
    # lane; scoring 1st–6th by lane number makes every total 21 and forces a tie-break.
    rank = {entry["id"]: index for index, entry in enumerate(entries)}
    racers = [lane["racer_id"] for lane in heat["lanes"] if lane["racer_id"]]
    return sorted(racers, key=lambda racer_id: rank.get(racer_id, 10**9))


def fill_heat(state: dict, heat: dict) -> dict:
    racers = finish_order(state["racers"], heat)
    needed = places_needed(state, heat)
    for place, racer_id in enumerate(racers[:needed], start=1):
        state = apply_action(
            state,
            {"type": "set_place", "heat_id": heat["id"], "racer_id": racer_id, "place": place},
        )
    return apply_action(state, {"type": "complete_heat", "heat_id": heat["id"]})


def play_tournament(state: dict, entries: list[tuple[str, str]]) -> dict:
    for name, car in entries:
        state = apply_action(state, {"type": "add_racer", "name": name, "car": car})
    state = apply_action(state, {"type": "start_tournament"})
    while True:
        view = decorate(state)
        heat = view.get("current_heat")
        if heat and heat.get("status") != "complete":
            state = fill_heat(state, heat)
            continue
        if view.get("can_next_round"):
            state = apply_action(state, {"type": "next_round"})
            continue
        break
    view = decorate(state)
    while view.get("can_reveal_next"):
        state = apply_action(state, {"type": "reveal_podium", "step": "next"})
        view = decorate(state)
    return state


def check_finished(state: dict, cars: int) -> list[str]:
    view = decorate(state)
    errors: list[str] = []
    if view["cars_entered"] != cars:
        errors.append(f"expected {cars} cars, got {view['cars_entered']}")
    if not view["tournament_over"]:
        errors.append("tournament did not finish")
    if view.get("overlay_mode") != "podium":
        errors.append("overlay did not switch to podium")
    champ = next((rnd for rnd in state["rounds"] if rnd.get("kind") == "championship"), None)
    if champ and any(heat.get("kind") == "tiebreak" for heat in champ["heats"]):
        errors.append("load test scored by lane; championship should not need a tie-break")
    scheduled = [heat for heat in (champ["heats"] if champ else []) if heat.get("kind") != "tiebreak"]
    if not champ or len(scheduled) != 6:
        errors.append("championship is not six races")
    else:
        field = [lane["racer_id"] for lane in champ["heats"][0]["lanes"] if lane["racer_id"]]
        if len(field) == LANES:
            for racer_id in field:
                lanes = {
                    lane["lane"]
                    for heat in scheduled
                    for lane in heat["lanes"]
                    if lane["racer_id"] == racer_id
                }
                if lanes != {1, 2, 3, 4, 5, 6}:
                    errors.append(f"car {racer_id} missed lanes { {1, 2, 3, 4, 5, 6} - lanes }")
        order = championship_lane_order(field, 0)
        if [lane["racer_id"] for lane in champ["heats"][0]["lanes"]] != order:
            errors.append("championship race 1 lane order is wrong")
    podium = view.get("podium") or []
    if [row.get("payout") for row in podium] != [40, 30, 20, 10]:
        errors.append(f"payouts { [row.get('payout') for row in podium] }")
    totals = [row.get("total") for row in view.get("standings") or [] if row.get("races")]
    if totals and len(set(totals)) != len(totals):
        errors.append(f"championship totals tied {totals}")
    if len(totals) == LANES and totals != [6, 12, 18, 24, 30, 36]:
        errors.append(f"championship totals {totals}")
    if view.get("podium_next") is not None:
        errors.append("podium reveal did not finish")
    log_rows = [row for row in state.get("log") or [] if row.get("kind") == "result" and not row.get("voided")]
    if not log_rows:
        errors.append("placement log is empty")
    return errors


def run_in_process(cars: int, per_driver: int) -> dict:
    entries = roster(cars, per_driver)
    started = time.perf_counter()
    state = play_tournament(empty_state(), entries)
    elapsed = time.perf_counter() - started
    errors = check_finished(state, cars)
    view = decorate(state)
    return {
        "ok": not errors,
        "mode": "in-process",
        "cars": cars,
        "drivers": len({name for name, _ in entries}),
        "rounds": [rnd["name"] for rnd in state["rounds"]],
        "heats": sum(len(rnd["heats"]) for rnd in state["rounds"]),
        "seconds": round(elapsed, 3),
        "champion": (view.get("podium") or [{}])[0].get("display_name"),
        "errors": errors,
    }


class Client:
    def __init__(self, base: str, password: str):
        self.base = base.rstrip("/")
        self.password = password
        self.jar = CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.lock = threading.Lock()
        self.samples: list[tuple[str, float, int]] = []
        self.failures: list[str] = []

    def request(self, method: str, path: str, payload: dict | None = None, label: str = "") -> tuple[int, bytes]:
        data = None
        headers = {"Accept": "*/*"}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        started = time.perf_counter()
        try:
            with self.opener.open(req, timeout=20) as res:
                body = res.read()
                code = res.status
        except urllib.error.HTTPError as exc:
            body = exc.read()
            code = exc.code
        elapsed = time.perf_counter() - started
        name = label or f"{method} {path}"
        with self.lock:
            self.samples.append((name, elapsed, code))
            if code >= 400:
                self.failures.append(f"{name} -> {code}")
        return code, body

    def json(self, method: str, path: str, payload: dict | None = None) -> dict:
        code, body = self.request(method, path, payload)
        data = json.loads(body.decode("utf-8") or "{}")
        if code >= 400:
            raise RuntimeError(data.get("error") or f"{method} {path} failed ({code})")
        return data

    def login(self) -> None:
        self.json("POST", "/api/login", {"password": self.password})

    def act(self, action: dict) -> dict:
        return self.json("POST", "/api/action", action)


def overlay_poller(client: Client, stop: threading.Event, paths: list[str]) -> None:
    while not stop.is_set():
        for path in paths:
            client.request("GET", path)
            if stop.is_set():
                return
        stop.wait(0.2)


def fill_heat_http(client: Client, view: dict) -> dict:
    heat = view["current_heat"]
    racers = finish_order(view.get("racers") or [], heat)
    needed = len(view.get("place_choices") or racers)
    for place, racer_id in enumerate(racers[:needed], start=1):
        view = client.act(
            {"type": "set_place", "heat_id": heat["id"], "racer_id": racer_id, "place": place}
        )
    return client.act({"type": "complete_heat", "heat_id": heat["id"]})


def run_http(base: str, password: str, cars: int, per_driver: int, pollers: int) -> dict:
    client = Client(base, password)
    pages = [
        "/",
        "/score",
        "/preview",
        "/overlay/lanes",
        "/overlay/bug",
        "/overlay/podium",
        "/overlay-lanes.css",
        "/overlay-lanes.js",
        "/overlay-podium.css",
        "/log",
        "/favicon.svg",
        "/api/state",
        "/api/session",
    ]
    for path in pages:
        code, _ = client.request("GET", path)
        if code != 200:
            raise RuntimeError(f"{path} returned {code}")

    client.login()
    session = client.json("GET", "/api/session")
    if not session.get("ok"):
        raise RuntimeError("login did not stick")

    client.act({"type": "reset"})
    entries = roster(cars, per_driver)
    for name, car in entries:
        client.act({"type": "add_racer", "name": name, "car": car})
    view = client.act({"type": "start_tournament"})

    stop = threading.Event()
    poll_paths = ["/api/state", "/overlay/lanes", "/overlay/podium", "/log"]
    threads = [
        threading.Thread(target=overlay_poller, args=(client, stop, poll_paths), daemon=True)
        for _ in range(pollers)
    ]
    for thread in threads:
        thread.start()

    try:
        while True:
            heat = view.get("current_heat")
            if heat and heat.get("status") != "complete":
                view = fill_heat_http(client, view)
                continue
            if view.get("can_next_round"):
                view = client.act({"type": "next_round"})
                continue
            break
        while view.get("can_reveal_next"):
            view = client.act({"type": "reveal_podium", "step": "next"})
        time.sleep(0.6)
    finally:
        stop.set()
        for thread in threads:
            thread.join(timeout=2)

    errors = []
    if view.get("cars_entered") != cars:
        errors.append(f"expected {cars} cars, got {view.get('cars_entered')}")
    if not view.get("tournament_over"):
        errors.append("tournament did not finish")
    if view.get("overlay_mode") != "podium":
        errors.append("overlay did not switch to podium")
    if [row.get("payout") for row in view.get("podium") or []] != [40, 30, 20, 10]:
        errors.append("payouts are wrong")
    champ_heats = []
    for rnd in view.get("rounds") or []:
        if rnd.get("kind") == "championship" or rnd.get("name") == "Championship":
            champ_heats = rnd.get("heats") or []
    if any(heat.get("kind") == "tiebreak" for heat in champ_heats):
        errors.append("load test scored by lane; championship should not need a tie-break")
    totals = [row.get("total") for row in view.get("standings") or [] if row.get("races")]
    if totals and len(set(totals)) != len(totals):
        errors.append(f"championship totals tied {totals}")
    lanes = view.get("current_heat", {}).get("lanes") or []
    if lanes and {lane["lane"] for lane in lanes} != {1, 2, 3, 4, 5, 6}:
        errors.append("lanes overlay is missing a lane")
    errors.extend(client.failures)

    latencies = [sample[1] * 1000 for sample in client.samples]
    by_ok = sum(1 for sample in client.samples if sample[2] < 400)
    return {
        "ok": not errors,
        "mode": "http",
        "url": base,
        "cars": cars,
        "drivers": len({name for name, _ in entries}),
        "rounds": [rnd.get("name") for rnd in view.get("rounds") or []],
        "requests": len(client.samples),
        "ok_requests": by_ok,
        "pollers": pollers,
        "p50_ms": round(statistics.median(latencies), 1) if latencies else 0,
        "p95_ms": round(sorted(latencies)[max(0, int(len(latencies) * 0.95) - 1)], 1) if latencies else 0,
        "max_ms": round(max(latencies), 1) if latencies else 0,
        "champion": (view.get("podium") or [{}])[0].get("display_name"),
        "errors": errors[:20],
    }


def read_password(explicit: str | None) -> str:
    if explicit:
        return explicit
    env = os.environ.get("RACEDAY_PASSWORD")
    if env:
        return env
    path = ROOT / "operator.password"
    if path.is_file():
        saved = path.read_text(encoding="utf-8").strip()
        if saved:
            return saved
    raise SystemExit("Pass --password, set RACEDAY_PASSWORD, or keep operator.password next to the script.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Load a full Race Day tournament")
    parser.add_argument("--cars", type=int, default=96, help="cars to enter (default 96)")
    parser.add_argument("--per-driver", type=int, default=3, help="cars per person")
    parser.add_argument("--http", metavar="URL", help="hit a running server instead of logic only")
    parser.add_argument("--password", help="operator password for --http")
    parser.add_argument("--reset", action="store_true", help="required with --http; wipes live state")
    parser.add_argument("--pollers", type=int, default=6, help="OBS-style overlay pollers for --http")
    args = parser.parse_args()

    if args.http:
        if not args.reset:
            raise SystemExit("Refusing to hit a live server without --reset (that wipes current race state).")
        result = run_http(args.http, read_password(args.password), args.cars, args.per_driver, args.pollers)
    else:
        result = run_in_process(args.cars, args.per_driver)

    print(json.dumps(result, indent=2))
    if not result["ok"]:
        print("FAILED", file=sys.stderr)
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
