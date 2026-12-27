"""Agent 3, the decision agent: updates the schedule, fills freed slots, sends cases to a human.

decide() is plain if/else on purpose. The same call always gives the same decision, every
decision has a reason we can show, and it can be tested without an LLM or a database.
"""

from langchain_core.runnables import RunnableConfig

from voice_agent import postgres_db
from voice_agent.agents.detail import current_intent
from voice_agent.config import SLOTS
from voice_agent.messages import say
from voice_agent.state import CallState

# action -> new status of the visit
STATUS = {"confirm": "confirmed", "move": "confirmed", "hold": "on_hold"}


def decide(state: CallState) -> dict:
    """Pick one action: confirm, move, free_slot or hold. "hold" keeps the slot until a human checks."""
    choice, details, visit = state["menu_choice"], state.get("details") or {}, state["visit"]
    intent, wanted = current_intent(state), details.get("preferred_slot")

    # 1. No conversation took place
    if choice == "blocked":
        return _decision("hold", "Customer is on the do-not-call list, so no call was made.", None, human=True)
    if choice == "no_answer":
        return _decision("hold", f"No answer after {state['attempts']} tries; silence is not a cancellation, "
                                 "so the slot is kept until a human checks.", None, human=True)
    if choice == "wrong_key":
        return _decision("hold", f"Wrong key {state['attempts']} times; we cannot tell what the customer wants.",
                         "bye_human", human=True)

    # 2. Safety and consent come before scheduling
    if details.get("urgent"):
        return _decision("hold", f"Possible danger reported ({details.get('problem') or 'see transcript'}); "
                                 "a human must call now.", "bye_urgent", human=True, priority="urgent")
    if intent == "do_not_call":
        return _decision("hold", "Customer asked for no more calls; number blocked, a human checks the visit "
                                 "by text message.", "bye_do_not_call", human=True)
    if state.get("llm_error"):
        return _decision("hold", "The language model failed, so the reply was not understood.", "bye_human", human=True)

    # 3. The customer does not want tomorrow
    if intent == "cancel":
        return _decision("free_slot", "Customer cancelled, so the slot goes to the waiting list.",
                         "bye_cancel", status="cancelled")
    if intent in ("another_day", "not_home"):
        return _decision("free_slot", "Customer will not be home tomorrow; slot released, a human fixes a new day.",
                         "bye_new_date", human=True, status="needs_new_date")

    # 4. The customer wants tomorrow
    unanswered = [f["question"] for f in state.get("faq", []) if not f["found"]]
    also = f' Question not in the FAQ, sent to a human: "{unanswered[0]}"' if unanswered else ""
    if intent == "change_time" and wanted and wanted != visit["slot"]:
        return _decision("move", f"Customer asked for {SLOTS[wanted]} and a technician is free then.{also}",
                         "bye_confirm", human=bool(unanswered), new_slot=wanted)
    if intent == "keep" or (intent == "change_time" and wanted == visit["slot"]):
        missing = [name for name in ("problem", "landmark") if not details.get(name)]
        note = f" Still missing: {' and '.join(missing)}." if missing else ""
        return _decision("confirm", f"Customer confirmed the booked slot.{note}{also}",
                         "bye_confirm", human=bool(unanswered))
    return _decision("hold", "Customer did not give a clear time or choice, even after a follow-up question.",
                     "bye_human", human=True)


def _decision(action, reason, closing, human=False, priority="normal", new_slot=None, status=None) -> dict:
    return {"action": action, "reason": reason, "needs_human": human, "priority": priority if human else None,
            "new_slot": new_slot, "closing": closing, "visit_status": status or STATUS[action]}


def decision_agent(state: CallState, config: RunnableConfig) -> dict:
    """Decide, write it to PostgreSQL, and only then tell the customer."""
    visit, details = state["visit"], state.get("details") or {}
    decision = decide(state)

    if decision["action"] == "move":
        technician = postgres_db.move_visit(visit["id"], decision["new_slot"])
        if technician is None:  # someone else took the last place while we were talking
            decision = _decision("hold", f"{SLOTS[decision['new_slot']]} was taken during the call; "
                                         "old slot kept, a human will settle it.", "bye_human", human=True)
        else:
            visit = {**visit, "slot": decision["new_slot"], "technician": technician}
    elif decision["action"] == "free_slot":
        postgres_db.release_slot(visit["id"])
    if current_intent(state) == "do_not_call":
        postgres_db.set_do_not_call(visit["customer_id"])
    postgres_db.update_visit(visit["id"], decision["visit_status"], details.get("problem"), details.get("landmark"))

    turns = []
    if decision["closing"]:
        turns.append(say(decision["closing"], visit))
        config["configurable"]["phone"].speak(turns[0]["text"])
    return {"decision": decision, "visit": visit, "transcript": turns}


def fill_waiting_list(state: CallState) -> dict:
    """Runs once after all calls, so customers who already had a visit get first choice of free slots."""
    fills = []
    for free in postgres_db.free_technician_slots():
        booked = postgres_db.give_slot_to_waiting_customer(free)
        if booked:
            fills.append({**booked, "action": "fill_from_waiting_list", "slot": free["slot"],
                          "technician": free["technician"],
                          "reason": f"{free['technician']} is free {SLOTS[free['slot']]}; {booked['customer']} has "
                                    "waited longest among those home at that time."})
    return {"fills": fills}
