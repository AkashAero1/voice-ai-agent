"""Each training example must be valid JSON in the same format the app uses."""

import json

from voice_agent.config import ROOT
from voice_agent.schemas import VisitDetails


def test_ten_samples_match_the_schema():
    lines = (ROOT / "data" / "training_samples.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 10
    for line in lines:
        roles = [m["role"] for m in json.loads(line)["messages"]]
        assert roles == ["system", "user", "assistant"]
        VisitDetails.model_validate_json(json.loads(line)["messages"][2]["content"])
