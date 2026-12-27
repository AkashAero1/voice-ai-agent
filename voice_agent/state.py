"""The state that all three agents share during one call."""

import operator
from typing import Annotated, Literal, TypedDict


class CallState(TypedDict, total=False):
    mode: Literal["call", "fill_waiting_list"]
    visit: dict                                    # the visit row from PostgreSQL
    transcript: Annotated[list[dict], operator.add]  # each node adds its turns to the end

    # written by the calling agent
    attempts: int
    menu_choice: Literal["confirm", "cancel", "reschedule", "speech", "wrong_key", "no_answer", "blocked"]

    # written by the detail agent
    details: dict | None                           # VisitDetails as a dict
    asked: Annotated[list[str], operator.add]      # questions already asked, so none is asked twice
    faq: Annotated[list[dict], operator.add]       # RAG questions and answers
    llm_error: str | None

    # written by the decision agent and the handoff
    decision: dict
    human_case: dict | None
    fills: list[dict]                              # waiting list bookings
