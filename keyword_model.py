# keyword_model.py
# Author: Isabel Cruz


class KeywordModel:
    """A stand-in model that decides with keyword rules. It needs no AI."""

    def decide(self, instructions, history, tools):
        """Return a reply or a tool request, based on the last message."""
        last = history[-1]
        if last["role"] == "tool":
            return {"text": last["content"]}
        text = last["content"].lower()
        if "claim" in text:
            return {"tool": "look_up_claim", "arguments": {"claim_id": last["content"]}}
        if "denial" in text or "denied" in text or "payer" in text:
            return {"tool": "denials_by_payer", "arguments": {"month": last["content"]}}
        if "hello" in text:
            return {"text": "Hello! How can I help you today?"}
        return {
            "text": "I'm not sure how to help with that. "
            "I can look up a claim or count denials by payer."
        }
