"""Prints calls to the screen, checks the test cases, and saves everything in results/."""

import json
from datetime import datetime
from pathlib import Path

from voice_agent import config, mongo_db, postgres_db

RESULTS = config.ROOT / "results"


def check(visit: dict, state: dict) -> dict:
    """Compare the decision with the expected one from seed_data.py."""
    decision = state["decision"]
    passed = all(decision[key] == value for key, value in visit["expected"].items())
    return {"name": visit["test_case"] or f"Normal call: {visit['name']}", "is_test_case": bool(visit["test_case"]),
            "customer": visit["name"], "passed": passed, "expected": visit["expected"], "decision": decision,
            "transcript": state["transcript"], "details": state.get("details"), "faq": state.get("faq", []),
            "human_case": state.get("human_case"), "llm_error": state.get("llm_error")}


def print_call(r: dict) -> None:
    print(f"\n=== {r['name']} ({r['customer']}) ===")
    for turn in r["transcript"]:
        print(f"  {turn['speaker']:>8}: {turn['text']}")
    print_decision(r)
    print(f"  {'PASS' if r['passed'] else 'FAIL, expected ' + str(r['expected'])}")


def print_decision(r: dict) -> None:
    d = r["decision"]
    if r.get("llm_error"):
        print(f"  LLM error: {r['llm_error'][:160]}")
    print(f"  Decision: {d['action']} | human: {d['priority'] or 'no'} | {d['reason']}")


def print_fills(fills: list[dict]) -> None:
    print("\n=== Waiting list ===")
    for f in fills:
        print(f"  {f['customer']} gets {f['technician']} {f['slot']}: {f['reason']}")
    for w in postgres_db.still_waiting():
        print(f"  {w['customer']} still waits: no free technician at {', '.join(w['available_slots'])}.")


def print_overview() -> None:
    print("\n=== Tomorrow's schedule by technician (PostgreSQL) ===")
    print(_schedule_text())
    print("\n=== Cases sent to a human (MongoDB) ===")
    for case in mongo_db.cases_sent_to_human():
        print(f"  [{case['human_case']['priority']}] {case['customer']}: {case['reason']}")


def _schedule_text() -> str:
    lines = [f"{'technician':<11}{'slot':<7}{'customer':<17}{'appliance':<17}{'status':<11}landmark"]
    for r in postgres_db.schedule_by_technician():
        lines.append(f"{r['technician']:<11}{r['slot']:<7}{r['customer']:<17}{r['appliance']:<17}"
                     f"{r['status']:<11}{r['landmark'] or '-'}")
    return "\n".join(lines)


def save(results: list[dict], fills: list[dict]) -> None:
    RESULTS.mkdir(exist_ok=True)
    model = config.LLM_MODEL if config.LLM_MODE == "gemini" else "offline keyword rules (no LLM)"
    tests = [r for r in results if r["is_test_case"]]
    out = ["# Results of the 8 test cases", "",
           f"Written by `python main.py run` on {datetime.now():%d %b %Y, %H:%M}. Language model: {model}.", "",
           "| Test case | Decision | Sent to human | Reason | Check |", "|---|---|---|---|---|"]
    for r in tests:
        d = r["decision"]
        out.append(f"| {r['name']} | {d['action']} | {d['priority'] or 'no'} | {d['reason']} | "
                   f"{'pass' if r['passed'] else 'FAIL'} |")
    out += ["", "Actions: `confirm` = keep the slot, `move` = new slot, `free_slot` = release the slot, "
                "`hold` = keep the slot but do not send the technician until a human has checked.", ""]
    for r in results:
        out += [f"## {r['name']}", ""]
        out += [f"- **{t['speaker']}:** {t['text']}" for t in r["transcript"]]
        for title, value in (("Extracted JSON", r["details"]), ("FAQ search", r["faq"]), ("Human case", r["human_case"])):
            if value:
                out += ["", f"{title}:", "```json", json.dumps(value, ensure_ascii=False, indent=2), "```"]
        out += ["", f"**Decision:** {r['decision']['action']}. {r['decision']['reason']}", ""]
    out += ["## Free slots given to the waiting list", ""]
    out += [f"- {f['customer']}: {f['technician']}, {f['slot']}. {f['reason']}" for f in fills]
    out += [f"- {w['customer']}: still waiting, no free technician at {', '.join(w['available_slots'])}."
            for w in postgres_db.still_waiting()]
    out += ["", "## Final schedule by technician", "", "```", _schedule_text(), "```", ""]
    _write(RESULTS / "test_case_results.md", "\n".join(out))

    # One saved document from each MongoDB collection, for the README and the demo
    samples = {name: mongo_db.db[name].find_one({"visit_id": 7}) for name in
               ("transcripts", "extractions", "decision_logs")}
    _write(RESULTS / "mongo_sample_documents.json", json.dumps(samples, ensure_ascii=False, indent=2, default=str))
    _write(RESULTS / "cases_sent_to_human.json",
           json.dumps(mongo_db.cases_sent_to_human(), ensure_ascii=False, indent=2))


def _write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")
