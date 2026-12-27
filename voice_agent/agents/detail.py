"""Agent 2, the detail agent: asks for problem, landmark and slot, and turns the reply into JSON.

It asks one open question first, then only asks again for what is missing, vague or not possible.
Each follow-up is asked at most once, so the conversation always ends.
"""

from langchain_core.runnables import RunnableConfig

from voice_agent import llm, postgres_db, rag
from voice_agent.messages import say
from voice_agent.state import CallState

# Safety net: these words mean danger even if the LLM misses it.
DANGER_WORDS = ["burning", "smoke", "spark", "electric shock", "on fire", "gas leak",
                "jalne", "dhua", "current lag", "जलने", "धुआ", "धुआँ", "करंट", "आग लग"]


def detail_agent(state: CallState, config: RunnableConfig) -> dict:
    visit, phone = state["visit"], config["configurable"]["phone"]
    turns, asked = [], []

    # If the customer spoke at the menu, first understand those words before asking anything.
    already_spoke = state["menu_choice"] == "speech" and "details" not in state
    if not already_spoke:
        if state.get("asked") or "details" in state:
            key, extra = next_question(state)
        else:
            key, extra = f"ask_details_{state['menu_choice']}", {}
        asked.append(key)
        turns.append(say(key, visit, **extra))
        phone.speak(turns[0]["text"])
        heard = phone.listen()
        if heard is None:  # silence: keep what we know, without repeating an answered question
            turns.append({"speaker": "system", "text": "(silence)"})
            details = state.get("details")
            return {"transcript": turns, "asked": asked,
                    "details": details and {**details, "question": None}}
        turns.append({"speaker": "customer", "text": heard})

    conversation = state["transcript"] + turns
    try:
        details = llm.extract_details(conversation, visit, state["menu_choice"]).model_dump()
    except Exception as error:  # any LLM failure must end with a human, not a dropped call
        return {"transcript": turns, "asked": asked, "details": None, "llm_error": f"{type(error).__name__}: {error}"}

    customer_words = " ".join(t["text"].lower() for t in conversation if t["speaker"] == "customer")
    details["urgent"] = details["urgent"] or any(word in customer_words for word in DANGER_WORDS)
    return {"transcript": turns, "asked": asked, "details": details}


def answer_question(state: CallState, config: RunnableConfig) -> dict:
    """RAG step: answer from the FAQ, or say we do not know (the decision agent then calls a human)."""
    visit, details = state["visit"], state["details"]
    try:
        result = rag.answer_question(details["question"], visit, details["problem"])
    except Exception as error:
        result = {"question": details["question"], "found": False, "answer": None, "error": str(error)}
    turn = {"speaker": "agent", "text": result["answer"]} if result["found"] else say("faq_unknown", visit)
    config["configurable"]["phone"].speak(turn["text"])
    return {"faq": [result], "transcript": [turn]}


def current_intent(state: CallState) -> str:
    """What the customer wants now: their words if we have them, otherwise the key they pressed."""
    details = state.get("details")
    if not details:
        return {"confirm": "keep", "reschedule": "change_time", "cancel": "cancel"}.get(state["menu_choice"], "unclear")
    if details["intent"] == "keep" and details["preferred_slot"] not in (None, state["visit"]["slot"]):
        return "change_time"
    return details["intent"]


def next_question(state: CallState) -> tuple[str, dict] | None:
    """The follow-up still needed, or None if the decision agent can take over."""
    details = state.get("details") or {}
    intent, wanted = current_intent(state), details.get("preferred_slot")
    free = sorted({f["slot"] for f in postgres_db.free_technician_slots()})
    question = None

    if intent == "not_home":
        question = "ask_other_time", {"free": free}
    elif intent == "unclear":
        question = "ask_repeat", {}
    elif intent == "change_time" and wanted is None:
        question = "offer_slots", {"free": free}
    elif intent == "change_time" and wanted not in free and wanted != state["visit"]["slot"]:
        question = "slot_full", {"wanted": wanted, "free": free}
    elif intent in ("keep", "change_time") and not (details.get("problem") and details.get("landmark")):
        question = "ask_missing", {}

    if question and question[0] in state.get("asked", []):
        return None
    return question


def route_after_detail(state: CallState) -> str:
    details = state.get("details")
    if state.get("llm_error") or (details and details["urgent"]):
        return "decision_agent"     # danger: stop asking questions
    if details and details["question"]:
        return "answer_question"
    return route_after_answer(state)


def route_after_answer(state: CallState) -> str:
    return "detail_agent" if next_question(state) else "decision_agent"
