# agent.py
# Author: Isabel Cruz

# The handoff rule runs in code BEFORE the model. The text of a message that matches
# is never added to the history, so it is never sent to the model, now or on a later
# turn. A placeholder goes in the history instead, so the chat page can show it.
# Why: SSNs, member IDs and diagnoses are identifying or clinical data. Only a
# person with the right access and compliance training should handle them.
HANDOFF_WORDS = ["ssn", "social security", "member id", "diagnosis"]

HANDOFF_REPLY = (
    "I can't handle that here. Please don't type patient details in this chat. "
    "I'm passing this to a human agent on the revenue cycle team."
)
WITHHELD = "[Message withheld. It had patient details.]"
NO_ANSWER = (
    "I can't answer that right now. Please ask a human agent on the revenue cycle team."
)
STUCK_REPLY = "I could not finish that. Please try again, or ask a person."
MAX_STEPS = 5


class SupportChatbot:
    """A chatbot that lets a model look things up and file requests through tools."""

    def __init__(self, name, instructions, tools, model):
        """Store the name, the instructions, the tools and the model. Start a history."""
        self.name = name
        self.instructions = instructions
        self.tools = tools
        self.model = model
        self.history = []

    def needs_handoff(self, message):
        """Return True if the message holds a handoff word."""
        lowered = message.lower()
        for word in HANDOFF_WORDS:
            if word in lowered:
                return True
        return False

    def respond(self, user_message):
        """Return the reply to one message. Handoff messages never reach the model."""
        if self.needs_handoff(user_message):
            self.history.append({"role": "user", "content": WITHHELD})
            return self.say(HANDOFF_REPLY)
        self.history.append({"role": "user", "content": user_message})
        for _ in range(MAX_STEPS):
            decision = self.model.decide(
                self.instructions, self.history, self.tools.tool_list()
            )
            if decision is None:
                return self.say(NO_ANSWER)
            if "tool" in decision:
                name = decision["tool"]
                arguments = decision["arguments"]
                result = self.tools.run(name, arguments, self.history)
                self.history.append(
                    {
                        "role": "tool",
                        "tool_name": name,
                        "arguments": arguments,
                        "content": result,
                    }
                )
            elif "text" in decision:
                return self.say(decision["text"])
            else:
                return self.say(NO_ANSWER)
        return self.say(STUCK_REPLY)

    def say(self, text):
        """Add a reply to the history and return it."""
        self.history.append({"role": "assistant", "content": text})
        return text
