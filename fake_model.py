# fake_model.py
# Author: Isabel Cruz


class FakeModel:
    """A model for tests. It returns the decisions it was given, one at a time."""

    def __init__(self, decisions):
        """Store the decisions to return, in order."""
        self.decisions = decisions
        self.histories = []

    def decide(self, instructions, history, tools):
        """Return the next decision, or None when there are no more."""
        self.histories.append(list(history))
        if len(self.histories) > len(self.decisions):
            return None
        return self.decisions[len(self.histories) - 1]
