"""Whole calls through the graph, with real databases and offline language rules."""

import pytest

from voice_agent import llm, mongo_db, postgres_db, seed_data


@pytest.mark.parametrize("visit", seed_data.VISITS, ids=lambda v: v["test_case"] or v["name"])
def test_mock_visits(day, visit):
    decision = day(visit["id"], *visit["script"])["decision"]
    for key, value in visit["expected"].items():
        assert decision[key] == value


def test_every_menu_response_is_saved(day):
    day(1, "7", "9")
    day(2, None, None)
    with postgres_db.connect() as conn:
        rows = conn.execute("SELECT visit_id, attempt, result, raw_input FROM call_responses ORDER BY id").fetchall()
    assert [tuple(r.values()) for r in rows] == [
        (1, 1, "wrong_key", "7"), (1, 2, "wrong_key", "9"), (2, 1, "no_answer", None), (2, 2, "no_answer", None)]


def test_two_wrong_keys_go_to_a_human(day):
    decision = day(1, "7", "9")["decision"]
    assert (decision["action"], decision["needs_human"]) == ("hold", True)


def test_vague_time_is_solved_by_the_follow_up_question(day):
    state = day(4, "3", "Come sometime after lunch, maybe", "ok 4 to 6",
                "It is not heating, near Athwa Gate")
    assert state["decision"]["action"] == "move"
    assert postgres_db.get_visit(4)["slot"] == "16-18"


def test_not_home_but_another_time_tomorrow_works(day):
    state = day(3, "1", "Actually, I will not be home", "2 to 4 is fine", "It leaks, near the lake")
    assert state["decision"]["action"] == "move"


def test_do_not_call_blocks_the_next_call(day):
    day(8, "Do not call me again")
    state = day(8, "1")
    assert state["menu_choice"] == "blocked"
    assert state["transcript"][0]["speaker"] == "system"  # nothing was said to the customer


def test_llm_failure_goes_to_a_human(day, monkeypatch):
    def broken(*args):
        raise TimeoutError("model is down")
    monkeypatch.setattr(llm, "extract_details", broken)
    decision = day(1, "1", "The fridge is not cooling")["decision"]
    assert (decision["action"], decision["needs_human"]) == ("hold", True)
    assert postgres_db.get_visit(1)["slot"] == "09-11"


def test_waiting_list_fills_a_cancelled_slot_oldest_first(day):
    day(1, "2")  # frees 09-11
    fills = day.graph.invoke({"mode": "fill_waiting_list"})["fills"]
    assert [f["customer"] for f in fills if f["slot"] == "09-11"] == ["Leela Nair"]


def test_mongo_has_the_human_cases(day):
    day(6, *seed_data.VISITS[5]["script"])
    day(9, *seed_data.VISITS[8]["script"])
    assert [c["customer"] for c in mongo_db.cases_sent_to_human()] == ["Meena Rathod"]
