"""The structured JSON that the LLM must return."""

from typing import Literal

from pydantic import BaseModel, Field

Slot = Literal["09-11", "11-13", "14-16", "16-18"]


class VisitDetails(BaseModel):
    """What the customer has said so far in the call."""

    language: Literal["en", "hi", "hinglish"] = Field(
        description="hi = Hindi in Devanagari, hinglish = Hindi in English letters, en = English")
    intent: Literal["keep", "change_time", "another_day", "cancel", "not_home", "do_not_call", "unclear"] = Field(
        description="What the customer wants now. Later words replace earlier words and the key they pressed.")
    problem: str | None = Field(None, description="Appliance problem, in short English. null if not said.")
    landmark: str | None = Field(None, description="Landmark near the home, in English letters. null if not said.")
    preferred_slot: Slot | None = Field(
        None, description="The one slot the customer clearly chose, the latest if they changed their mind. null if not said, vague, or it fits two slots.")
    urgent: bool = Field(description="True for any danger: burning smell, smoke, sparks, electric shock, gas leak, fire.")
    question: str | None = Field(
        None, description="A question the customer asks in their LAST message, translated to English. "
                          "null if there is none.")


class FaqAnswer(BaseModel):
    """An answer that uses only the given FAQ text."""

    found: bool = Field(description="True only if the FAQ text directly answers the question.")
    answer: str = Field(description="One or two short sentences in the asked language. Empty if found is false.")
