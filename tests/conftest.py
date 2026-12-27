"""Tests use the offline rules, so they need the two databases but no API key."""

import os

os.environ["LLM_MODE"] = "offline"
os.environ["LANGSMITH_TRACING"] = "false"

import pytest

from voice_agent import mongo_db, postgres_db
from voice_agent.graph import build_graph
from voice_agent.phone import ScriptedPhone


@pytest.fixture
def day():
    """A fresh mock day, and a function that runs one scripted call on it."""
    postgres_db.reset_and_seed()
    mongo_db.reset()
    graph = build_graph()

    def call(visit_id, *script):
        return graph.invoke({"mode": "call", "visit": postgres_db.get_visit(visit_id)},
                            {"configurable": {"phone": ScriptedPhone(list(script))}})
    call.graph = graph
    return call
