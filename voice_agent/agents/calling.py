"""Agent 1, the calling agent: plays the 1/2/3 menu and saves every response."""

from langchain_core.runnables import RunnableConfig

from voice_agent import postgres_db
from voice_agent.config import MAX_MENU_ATTEMPTS
from voice_agent.messages import say
from voice_agent.state import CallState

KEYS = {"1": "confirm", "2": "cancel", "3": "reschedule"}


def calling_agent(state: CallState, config: RunnableConfig) -> dict:
    visit, phone = state["visit"], config["configurable"]["phone"]
    if visit["do_not_call"]:
        return {"menu_choice": "blocked", "transcript": [{"speaker": "system", "text": "(not dialled: do-not-call)"}]}

    attempt = state.get("attempts", 0) + 1
    turns = []
    if state.get("menu_choice") == "wrong_key":
        turns.append(say("wrong_key", visit))
    turns.append(say("menu", visit))
    for turn in turns:
        phone.speak(turn["text"])

    heard = phone.listen()
    choice = classify(heard)
    postgres_db.save_call_response(visit["id"], attempt, choice, heard)

    if heard is None:  # nobody picked up, so nobody heard the menu
        turns = [{"speaker": "system", "text": f"(call {attempt}: no answer)"}]
    else:
        turns.append({"speaker": "customer", "text": heard})
    return {"menu_choice": choice, "attempts": attempt, "transcript": turns}


def classify(heard: str | None) -> str:
    if heard is None:
        return "no_answer"
    if heard in KEYS:
        return KEYS[heard]
    # Some people talk instead of pressing a key. Their words go to the detail agent.
    return "speech" if any(ch.isalpha() for ch in heard) else "wrong_key"


def route_after_calling(state: CallState) -> str:
    choice = state["menu_choice"]
    if choice in ("wrong_key", "no_answer") and state["attempts"] < MAX_MENU_ATTEMPTS:
        return "calling_agent"      # play the menu (or dial) once more
    if choice in ("confirm", "reschedule", "speech"):
        return "detail_agent"
    return "decision_agent"         # cancelled, blocked, or no usable answer
