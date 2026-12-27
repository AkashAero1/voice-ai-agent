"""The phone line. This is the only part that would change for real calls (Twilio or Exotel).

listen() returns the key pressed or the words spoken, or None for silence / no answer.
"""


class ScriptedPhone:
    """Plays a customer from a fixed script. Used for the 10 mock visits."""

    def __init__(self, script: list[str | None]):
        self._replies = list(script)

    def speak(self, text: str) -> None:
        pass

    def listen(self) -> str | None:
        return self._replies.pop(0) if self._replies else None


class KeyboardPhone:
    """You play the customer by typing. An empty line means silence."""

    def speak(self, text: str) -> None:
        print(f"\n  Agent: {text}")

    def listen(self) -> str | None:
        return input("  You:   ").strip() or None
