"""Command line for the voice agent simulation.

  python main.py run              all 10 mock visits (8 test cases + 2 normal calls), then the waiting list
  python main.py call 7           you play customer 7 by typing (resets the mock data first)
  python main.py demo-failure     one call with a broken LLM, to show the failure path and a failed trace
  python main.py show             tomorrow's schedule and the cases sent to a human
"""

import argparse
import sys

from langchain_core.tracers.langchain import wait_for_all_tracers

from voice_agent import config, mongo_db, postgres_db, report, seed_data
from voice_agent.graph import build_graph
from voice_agent.phone import KeyboardPhone, ScriptedPhone


def run_call(graph, visit_id: int, phone, name: str, tags: list[str]) -> dict:
    return graph.invoke(
        {"mode": "call", "visit": postgres_db.get_visit(visit_id)},
        # run_name and tags make each call easy to find in LangSmith
        {"configurable": {"phone": phone}, "run_name": name, "tags": tags, "recursion_limit": 30})


def run_day(graph) -> bool:
    results = []
    for visit in seed_data.VISITS:
        name = visit["test_case"] or f"Normal call: {visit['name']}"
        state = run_call(graph, visit["id"], ScriptedPhone(visit["script"]), name, ["mock-day"])
        result = report.check(visit, state)
        results.append(result)
        report.print_call(result)
    fills = graph.invoke({"mode": "fill_waiting_list"}, {"run_name": "Fill free slots from the waiting list"})["fills"]
    report.print_fills(fills)
    report.print_overview()
    report.save(results, fills)
    return all(r["passed"] for r in results)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["run", "call", "demo-failure", "show"])
    parser.add_argument("visit_id", nargs="?", type=int, default=7, help="visit number for 'call' (1 to 10)")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)  # Hindi on Windows, and live output

    if args.command == "show":
        report.print_overview()
        return
    if config.LLM_MODE == "gemini" and not config.GOOGLE_API_KEY:
        sys.exit("GOOGLE_API_KEY is empty in .env. Add it, or set LLM_MODE=offline to try the keyword rules.")

    graph = build_graph()
    postgres_db.reset_and_seed()
    mongo_db.reset()
    ok = True
    if args.command == "run":
        ok = run_day(graph)
    elif args.command == "call":
        state = run_call(graph, args.visit_id, KeyboardPhone(), f"Typed call, visit {args.visit_id}", ["typed"])
        report.print_decision(state)
    elif args.command == "demo-failure":
        config.LLM_MODE, config.LLM_MODEL, config.LLM_FALLBACK_MODEL = "gemini", "gemini-model-that-does-not-exist", ""
        # Same customer as test case 1, but now the right result is "keep the slot and call a human"
        visit = {**seed_data.VISITS[0], "test_case": "Failure demo", "expected": {"action": "hold", "needs_human": True}}
        state = run_call(graph, 1, ScriptedPhone(visit["script"]), "Failure demo: LLM is down", ["failure-demo"])
        report.print_call(report.check(visit, state))
    wait_for_all_tracers()  # send the last LangSmith traces before the program ends
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
