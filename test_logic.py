from load_test import finish_order, run_in_process
from logic import (
    apply_action,
    championship_lane_order,
    decorate,
    empty_state,
    entry_display,
    pack_entries,
    pack_groups,
    allocate_pot,
    pot_sheet,
)


def test_pack_groups():
    assert pack_groups([]) == []
    assert pack_groups(["a", "b"]) == [["a", "b"]]
    assert [len(g) for g in pack_groups(list("abcdefg"))] == [4, 3]
    assert [len(g) for g in pack_groups(list("abcdefghijklm"))] == [5, 4, 4]


def play():
    state = empty_state()
    for name in ["Ana", "Ben", "Cara", "Drew", "Eve", "Finn", "Gus", "Hana"]:
        state = apply_action(state, {"type": "add_racer", "name": name})
    state = apply_action(state, {"type": "start_tournament"})
    view = decorate(state)
    assert view["current_round"]["name"] == "Semifinals"
    assert len(view["current_round"]["heats"]) == 2

    first = view["current_heat"]
    racers = [lane["racer_id"] for lane in first["lanes"] if lane["racer_id"]]
    for place, racer_id in enumerate(racers[:3], start=1):
        state = apply_action(
            state,
            {"type": "set_place", "heat_id": first["id"], "racer_id": racer_id, "place": place},
        )
    state = apply_action(state, {"type": "complete_heat", "heat_id": first["id"]})
    view = decorate(state)
    assert len(view["advancing"]) == 3

    second = view["current_heat"]
    racers = [lane["racer_id"] for lane in second["lanes"] if lane["racer_id"]]
    for place, racer_id in enumerate(racers[:3], start=1):
        state = apply_action(
            state,
            {"type": "set_place", "heat_id": second["id"], "racer_id": racer_id, "place": place},
        )
    state = apply_action(state, {"type": "complete_heat", "heat_id": second["id"]})
    view = decorate(state)
    assert view["can_next_round"]
    assert len(view["advancing"]) == 6

    state = apply_action(state, {"type": "next_round"})
    view = decorate(state)
    assert view["current_round"]["name"] == "Championship"
    assert view["championship"]
    assert len(view["current_round"]["heats"]) == 6
    state = finish_championship(state)
    view = decorate(state)
    assert view["tournament_over"]
    assert [row["place"] for row in view["podium"]] == [1, 2, 3, 4]
    assert [row["payout"] for row in view["podium"]] == [40, 30, 20, 10]
    assert view["cars_entered"] == 8
    assert view["pot"]["pot_text"] == "8"
    assert [share["amount_text"] for share in view["pot"]["shares"]] == ["5", "2", "1", "0"]
    assert [share["winner"] for share in view["pot"]["shares"]] == [row["display_name"] for row in view["podium"]]


def finish_championship(state):
    view = decorate(state)
    for heat in view["current_round"]["heats"]:
        if heat["status"] == "complete":
            continue
        racers = finish_order(state["racers"], heat)
        for place, racer_id in enumerate(racers, start=1):
            state = apply_action(
                state,
                {"type": "set_place", "heat_id": heat["id"], "racer_id": racer_id, "place": place},
            )
        state = apply_action(state, {"type": "complete_heat", "heat_id": heat["id"]})
    return state


def test_multiple_cars():
    state = empty_state()
    state = apply_action(state, {"type": "add_racer", "name": "Sarah"})
    state = apply_action(state, {"type": "add_racer", "name": "Sarah", "car": "Torch"})
    try:
        apply_action(state, {"type": "add_racer", "name": "Sarah", "car": "Torch"})
        raise AssertionError("duplicate car should fail")
    except ValueError:
        pass
    assert [racer["car"] for racer in state["racers"]] == ["Car 1", "Torch"]
    assert entry_display(state, state["racers"][0]) == "Sarah · Car 1"
    assert entry_display(state, state["racers"][1]) == "Sarah · Torch"

    for name in ["Ben", "Cara", "Drew", "Eve", "Finn", "Gus"]:
        state = apply_action(state, {"type": "add_racer", "name": name})
    state = apply_action(state, {"type": "start_tournament"})
    view = decorate(state)
    heats = view["current_round"]["heats"]
    sarah_heats = []
    for heat in heats:
        if any(
            lane["racer_id"] in {state["racers"][0]["id"], state["racers"][1]["id"]}
            for lane in heat["lanes"]
        ):
            sarah_heats.append(heat["id"])
    assert len(set(sarah_heats)) == 2


def _heat_for(heats, entry_id):
    for heat in heats:
        if any(lane["racer_id"] == entry_id for lane in heat["lanes"]):
            return heat["id"]
    return None


def test_avoid_repeat_same_driver_heats():
    state = empty_state()
    state = apply_action(state, {"type": "add_racer", "name": "Sarah", "car": "One"})
    state = apply_action(state, {"type": "add_racer", "name": "Sarah", "car": "Two"})
    sarah = [racer["id"] for racer in state["racers"] if racer["name"] == "Sarah"]
    for name in ["Ben", "Cara", "Drew", "Eve", "Finn", "Gus", "Ivy", "Jon", "Kim", "Leo"]:
        state = apply_action(state, {"type": "add_racer", "name": name})

    first = pack_entries(state, [racer["id"] for racer in state["racers"]])
    assert sum(1 for group in first if set(sarah) <= set(group)) == 0

    # Pretend those two Sarah cars already shared a heat, then pack the next round.
    state["rounds"] = [
        {
            "id": "past",
            "number": 1,
            "name": "Round 1",
            "heats": [
                {
                    "id": "past-heat",
                    "number": 1,
                    "status": "complete",
                    "lanes": [
                        {"lane": 1, "racer_id": sarah[0], "place": 1},
                        {"lane": 2, "racer_id": sarah[1], "place": 2},
                    ],
                }
            ],
        }
    ]
    remaining = sarah + [racer["id"] for racer in state["racers"] if racer["name"] != "Sarah"][:8]
    second = pack_entries(state, remaining)
    assert sum(1 for group in second if set(sarah) <= set(group)) == 0


def test_championship_rotation():
    cars = ["a", "b", "c", "d", "e", "f"]
    seen = {car: set() for car in cars}
    for shift in range(6):
        row = championship_lane_order(cars, shift)
        assert len(row) == 6
        for lane, car in enumerate(row, start=1):
            seen[car].add(lane)
    for car in cars:
        assert seen[car] == {1, 2, 3, 4, 5, 6}


def test_championship_scoring():
    state = empty_state()
    for name in ["Ana", "Ben"]:
        state = apply_action(state, {"type": "add_racer", "name": name})
    state = apply_action(state, {"type": "start_tournament"})
    view = decorate(state)
    assert view["championship"]
    assert len(view["current_round"]["heats"]) == 6
    ana, ben = state["racers"][0]["id"], state["racers"][1]["id"]
    for heat in view["current_round"]["heats"]:
        state = apply_action(state, {"type": "set_place", "heat_id": heat["id"], "racer_id": ana, "place": 1})
        state = apply_action(state, {"type": "set_place", "heat_id": heat["id"], "racer_id": ben, "place": 2})
        state = apply_action(state, {"type": "complete_heat", "heat_id": heat["id"]})
    view = decorate(state)
    assert view["tournament_over"]
    assert view["podium"][0]["name"] == "Ana"
    assert view["podium"][0]["total"] == 6
    assert view["podium"][1]["name"] == "Ben"
    assert view["podium"][1]["total"] == 12
    assert view["podium"][0]["payout"] == 40
    assert view["podium"][1]["payout"] == 30
    assert view["overlay_mode"] == "podium"
    assert view["podium_reveal"] == 0
    assert view["podium_next"]["name"] == "Ben"
    assert not view["standings"][0]["revealed"]
    state = apply_action(state, {"type": "reveal_podium", "step": "next"})
    view = decorate(state)
    assert view["podium_reveal"] == 1
    assert view["podium_latest"]["name"] == "Ben"
    assert view["podium_next"]["name"] == "Ana"
    state = apply_action(state, {"type": "reveal_podium", "step": "next"})
    view = decorate(state)
    assert view["podium_latest"]["name"] == "Ana"
    assert view["podium_next"] is None
    state = apply_action(state, {"type": "reveal_podium", "step": "reset"})
    assert decorate(state)["podium_reveal"] == 0
    state = apply_action(state, {"type": "set_overlay", "mode": "race"})
    assert decorate(state)["overlay_mode"] == "race"
    state = apply_action(state, {"type": "set_overlay", "mode": "podium"})
    assert decorate(state)["overlay_mode"] == "podium"


def test_replay():
    state = empty_state()
    for name in ["Ana", "Ben"]:
        state = apply_action(state, {"type": "add_racer", "name": name})
    state = apply_action(state, {"type": "start_tournament"})
    view = decorate(state)
    first = view["current_heat"]
    ana, ben = state["racers"][0]["id"], state["racers"][1]["id"]
    state = apply_action(state, {"type": "set_place", "heat_id": first["id"], "racer_id": ana, "place": 1})
    state = apply_action(state, {"type": "set_place", "heat_id": first["id"], "racer_id": ben, "place": 2})
    state = apply_action(state, {"type": "complete_heat", "heat_id": first["id"]})
    view = decorate(state)
    assert view["can_replay_round"]
    state = apply_action(state, {"type": "replay_heat", "heat_id": first["id"]})
    heat = next(h for h in state["rounds"][0]["heats"] if h["id"] == first["id"])
    assert heat["status"] == "live"
    assert all(lane["place"] is None for lane in heat["lanes"])
    state = apply_action(state, {"type": "set_place", "heat_id": first["id"], "racer_id": ana, "place": 1})
    state = apply_action(state, {"type": "replay_round"})
    assert all(lane["place"] is None for heat in state["rounds"][0]["heats"] for lane in heat["lanes"])
    assert state["rounds"][0]["heats"][0]["status"] == "live"


def test_pot_sheet():
    sheet = pot_sheet(25, [{"place": 1, "display_name": "Greg · 5"}], True)
    assert sheet["cars_entered"] == 25
    assert sheet["pot_text"] == "25"
    assert [share["percent"] for share in sheet["shares"]] == [40, 30, 20, 10]
    assert [share["amount_text"] for share in sheet["shares"]] == ["10", "8", "5", "2"]
    assert sheet["shares"][0]["winner"] == "Greg · 5"
    assert sheet["shares"][1]["winner"] == ""
    open_sheet = pot_sheet(25, [{"place": 1, "display_name": "Greg · 5"}], False)
    assert open_sheet["shares"][0]["winner"] == ""
    for cars in range(0, 121):
        dollars = allocate_pot(cars)
        assert sum(dollars) == cars
        assert all(amount >= 0 for amount in dollars)
        for higher, lower in zip(dollars, dollars[1:]):
            if lower:
                assert higher > lower
    assert allocate_pot(8) == [5, 2, 1, 0]
    assert allocate_pot(7) == [4, 2, 1, 0]
    assert allocate_pot(9) == [4, 3, 2, 0]


def test_placement_log():
    state = empty_state()
    for name in ["Ana", "Ben"]:
        state = apply_action(state, {"type": "add_racer", "name": name})
    state = apply_action(state, {"type": "start_tournament"})
    heat = decorate(state)["current_heat"]
    ana, ben = state["racers"][0]["id"], state["racers"][1]["id"]
    state = apply_action(state, {"type": "set_place", "heat_id": heat["id"], "racer_id": ana, "place": 1})
    state = apply_action(state, {"type": "set_place", "heat_id": heat["id"], "racer_id": ben, "place": 2})
    state = apply_action(state, {"type": "complete_heat", "heat_id": heat["id"]})
    results = [row for row in state["log"] if row["kind"] == "result"]
    assert {row["name"] for row in results} == {"Ana", "Ben"}
    assert {row["place"] for row in results} == {1, 2}
    state = apply_action(state, {"type": "replay_heat", "heat_id": heat["id"]})
    assert all(row["voided"] for row in state["log"] if row["kind"] == "result")
    state = apply_action(state, {"type": "set_place", "heat_id": heat["id"], "racer_id": ana, "place": 2})
    state = apply_action(state, {"type": "set_place", "heat_id": heat["id"], "racer_id": ben, "place": 1})
    state = apply_action(state, {"type": "complete_heat", "heat_id": heat["id"]})
    official = [row for row in state["log"] if row["kind"] == "result" and not row["voided"]]
    assert len(official) == 2
    assert next(row["place"] for row in official if row["name"] == "Ana") == 2


def test_tied_championship():
    state = empty_state()
    for name in ["Ana", "Ben", "Cara", "Drew", "Eve", "Finn"]:
        state = apply_action(state, {"type": "add_racer", "name": name})
    state = apply_action(state, {"type": "start_tournament"})
    view = decorate(state)
    scheduled = list(view["current_round"]["heats"])
    for heat in scheduled:
        for lane in heat["lanes"]:
            if lane["racer_id"]:
                state = apply_action(
                    state,
                    {
                        "type": "set_place",
                        "heat_id": heat["id"],
                        "racer_id": lane["racer_id"],
                        "place": lane["lane"],
                    },
                )
        state = apply_action(state, {"type": "complete_heat", "heat_id": heat["id"]})
    view = decorate(state)
    assert not view["tournament_over"]
    assert view["overlay_mode"] == "race"
    extra = view["current_heat"]
    assert extra["kind"] == "tiebreak"
    assert extra["number"] == 7
    assert {row["total"] for row in view["standings"]} == {21}
    for lane in extra["lanes"]:
        if lane["racer_id"]:
            state = apply_action(
                state,
                {
                    "type": "set_place",
                    "heat_id": extra["id"],
                    "racer_id": lane["racer_id"],
                    "place": lane["lane"],
                },
            )
    state = apply_action(state, {"type": "complete_heat", "heat_id": extra["id"]})
    view = decorate(state)
    assert view["tournament_over"]
    assert {row["total"] for row in view["standings"]} == {21}
    assert [row["place"] for row in view["standings"]] == [1, 2, 3, 4, 5, 6]
    assert not any(row["tied"] for row in view["standings"])
    assert [row["place"] for row in view["podium"]] == [1, 2, 3, 4]


def test_tiebreak_keeps_championship_total():
    state = empty_state()
    for name in ["Ana", "Ben"]:
        state = apply_action(state, {"type": "add_racer", "name": name})
    state = apply_action(state, {"type": "start_tournament"})
    ana, ben = state["racers"][0]["id"], state["racers"][1]["id"]
    view = decorate(state)
    for index, heat in enumerate(list(view["current_round"]["heats"])):
        first, second = (ana, ben) if index % 2 == 0 else (ben, ana)
        state = apply_action(state, {"type": "set_place", "heat_id": heat["id"], "racer_id": first, "place": 1})
        state = apply_action(state, {"type": "set_place", "heat_id": heat["id"], "racer_id": second, "place": 2})
        state = apply_action(state, {"type": "complete_heat", "heat_id": heat["id"]})
    view = decorate(state)
    assert not view["tournament_over"]
    assert {row["total"] for row in view["standings"]} == {9}
    extra = view["current_heat"]
    assert extra["kind"] == "tiebreak"
    state = apply_action(state, {"type": "set_place", "heat_id": extra["id"], "racer_id": ana, "place": 1})
    state = apply_action(state, {"type": "set_place", "heat_id": extra["id"], "racer_id": ben, "place": 2})
    state = apply_action(state, {"type": "complete_heat", "heat_id": extra["id"]})
    view = decorate(state)
    assert view["tournament_over"]
    assert view["podium"][0]["name"] == "Ana"
    assert view["podium"][0]["total"] == 9
    assert view["podium"][1]["name"] == "Ben"
    assert view["podium"][1]["total"] == 9
    assert view["podium"][0]["payout"] == 40


def test_department_field():
    result = run_in_process(24, 3)
    assert result["ok"], result["errors"]
    assert result["cars"] == 24
    assert "Championship" in result["rounds"]


if __name__ == "__main__":
    test_pack_groups()
    play()
    test_multiple_cars()
    test_avoid_repeat_same_driver_heats()
    test_championship_rotation()
    test_championship_scoring()
    test_replay()
    test_pot_sheet()
    test_placement_log()
    test_tied_championship()
    test_tiebreak_keeps_championship_total()
    test_department_field()
    print("ok")
