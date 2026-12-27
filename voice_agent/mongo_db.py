"""All MongoDB writes: transcripts, extracted JSON and decision logs."""

from datetime import datetime, timezone

from pymongo import MongoClient

from voice_agent.config import MONGO_URL

_client = MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000)
db = _client["voice_agent"]


def reset() -> None:
    for name in ("transcripts", "extractions", "decision_logs"):
        db[name].delete_many({})


def save_call(state: dict) -> None:
    """Save one finished call as up to three documents that share the visit_id."""
    visit = state["visit"]
    base = {"visit_id": visit["id"], "customer": visit["customer"], "saved_at": datetime.now(timezone.utc)}
    db.transcripts.insert_one({**base, "language": visit["language"], "turns": state["transcript"]})
    if state.get("details"):
        db.extractions.insert_one({**base, "details": state["details"]})
    db.decision_logs.insert_one({**base, **state["decision"],
                                 "faq": state.get("faq", []), "human_case": state.get("human_case")})


def save_waiting_list_decisions(fills: list[dict]) -> None:
    if fills:
        now = datetime.now(timezone.utc)
        db.decision_logs.insert_many([{**f, "needs_human": False, "saved_at": now} for f in fills])


def cases_sent_to_human() -> list[dict]:
    """Same query as queries/cases_sent_to_human.js."""
    return list(db.decision_logs.find(
        {"needs_human": True},
        {"_id": 0, "customer": 1, "action": 1, "reason": 1, "human_case.priority": 1},
    ).sort("human_case.priority", -1))
