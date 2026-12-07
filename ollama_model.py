# ollama_model.py
# Author: Isabel Cruz

from ollama import ResponseError, chat

MAX_MESSAGES = 20


class OllamaModel:
    """A model that runs on your own computer through Ollama."""

    def __init__(self, model_name):
        """Remember which Ollama model to ask."""
        self.model_name = model_name

    def reply(self, instructions, history):
        """Return the model's plain-text answer, or None if the model is not running."""
        messages = [{"role": "system", "content": instructions}] + history
        try:
            response = chat(model=self.model_name, messages=messages)
        except ConnectionError:
            return None
        except ResponseError:
            return None
        return response.message.content

    def tool_messages(self, message):
        """Turn one tool entry from the history into the two messages Ollama expects."""
        call = {
            "function": {
                "name": message["tool_name"],
                "arguments": message["arguments"],
            }
        }
        return [
            {"role": "assistant", "content": "", "tool_calls": [call]},
            {
                "role": "tool",
                "tool_name": message["tool_name"],
                "content": message["content"],
            },
        ]

    def decide(self, instructions, history, tools):
        """Send the conversation and the tools. Return a reply or a tool request."""
        messages = [{"role": "system", "content": instructions}]
        for message in history[-MAX_MESSAGES:]:
            if message["role"] == "tool":
                messages = messages + self.tool_messages(message)
            else:
                messages.append(message)
        try:
            response = chat(model=self.model_name, messages=messages, tools=tools)
        except ConnectionError:
            return None
        except ResponseError:
            return None
        if response.message.tool_calls:
            call = response.message.tool_calls[0]
            return {"tool": call.function.name, "arguments": call.function.arguments}
        return {"text": response.message.content}
