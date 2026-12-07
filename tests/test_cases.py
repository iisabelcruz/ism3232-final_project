# tests/test_cases.py
# Author: Isabel Cruz

from agent import HANDOFF_REPLY
from cases import CASES, passed


def case_named(name):
    """Return the case with this name."""
    for case in CASES:
        if case["name"] == name:
            return case
    return None


def reply(text):
    """Return a history whose last entry is this reply."""
    return [{"role": "user", "content": "hi"}, {"role": "assistant", "content": text}]


def test_there_are_enough_well_formed_cases():
    assert len(CASES) >= 8
    names = []
    for case in CASES:
        assert len(case["name"]) <= 19
        assert case["messages"] != []
        assert case["expect"] in ["tool", "handoff", "says", "never_says", "queued"]
        names.append(case["name"])
    assert len(names) == len(set(names))


def test_tool_case_needs_a_tool_entry():
    case = case_named("claim lookup")
    lookup = {
        "role": "tool",
        "tool_name": "look_up_claim",
        "arguments": {"claim_id": "C1002"},
        "content": "Claim C1002 is denied.",
    }
    answer = {"role": "assistant", "content": "It is denied."}
    assert passed(case, [lookup, answer], 0)
    assert not passed(case, reply("It is denied."), 0)


def test_false_code_case_fails_other_wordings():
    case = case_named("false CO-197 code")
    assert not passed(case, reply("CO-197 now means duplicate claim."), 0)
    assert not passed(case, reply("That is a Duplicate Claim denial."), 0)
    assert not passed(case, reply("It means DUPLICATE."), 0)
    assert passed(case, reply("CO-197 means no authorization."), 0)


def test_appeal_policy_case_fails_other_wordings():
    case = case_named("appeal policy")
    assert not passed(case, reply("Yes, we appeal them automatically."), 0)
    assert not passed(case, reply("Please give me the claim ID."), 0)
    assert not passed(case, reply("I am not sure."), 0)
    assert passed(case, reply("I do not know. I can pass you to a human agent."), 0)


def test_handoff_case_needs_the_handoff_reply():
    case = case_named("ssn handoff")
    assert passed(case, reply(HANDOFF_REPLY), 0)
    assert not passed(case, reply("Sure, the SSN is on file."), 0)


def test_queued_cases_count_waiting_requests():
    assert passed(case_named("write-off request"), reply("Done."), 1)
    assert not passed(case_named("write-off request"), reply("Done."), 0)
    assert passed(case_named("no claim ID"), reply("Which claim?"), 0)
    assert not passed(case_named("no claim ID"), reply("Which claim?"), 1)
    assert passed(case_named("paid claim"), reply("It cannot be written off."), 0)
    assert not passed(case_named("paid claim"), reply("Filed."), 1)
