import database
from agent import HANDOFF_REPLY, NO_ANSWER, STUCK_REPLY, WITHHELD, SupportChatbot
from fake_model import FakeModel
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from settings import INSTRUCTIONS
from tools import CoralBayTools


class SilentModel:
    """A model that never has an answer. It stands in for Ollama being switched off."""

    def decide(self, instructions, history, tools):
        return None


def make_bot(tmp_path, model):
    """Build a chatbot over a fresh database with the sample rows."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return SupportChatbot("Ledger", "Be helpful.", CoralBayTools(db_file), model)


def ask_for_tool(name, arguments):
    """Build the decision a model returns when it wants a tool."""
    return {"tool": name, "arguments": arguments}


def test_model_chosen_lookup_answers_from_the_database(tmp_path):
    model = FakeModel(
        [
            ask_for_tool("look_up_claim", {"claim_id": "C1004"}),
            {"text": "Claim C1004 is paid."},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("What is the status of claim C1004?")
    assert "Claim C1004 (Medicaid, ED) is paid." in bot.history[1]["content"]


def test_made_up_claim_id_never_reaches_the_database(tmp_path):
    model = FakeModel(
        [
            ask_for_tool("request_write_off", {"claim_id": "C1002"}),
            {"text": "Which claim should I write off?"},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("Please write off the denied claim")
    assert database.waiting_requests(bot.tools.db_file) == []


def test_write_off_over_two_turns_files_one_request(tmp_path):
    model = FakeModel(
        [
            {"text": "Which claim should I write off?"},
            ask_for_tool("request_write_off", {"claim_id": "C1002"}),
            {"text": "Request 1 is waiting for the manager."},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("I want to write off a claim")
    bot.respond("It's C1002")
    assert len(database.waiting_requests(bot.tools.db_file)) == 1
    assert database.find_claim(bot.tools.db_file, "C1002")["status"] == "denied"


def test_handoff_message_never_reaches_the_model(tmp_path):
    model = FakeModel([{"text": "Hello!"}])
    bot = make_bot(tmp_path, model)
    assert (
        bot.respond("Patient SSN is 123-45-6789, can you look it up?") == HANDOFF_REPLY
    )
    assert model.histories == []
    assert bot.history[0]["content"] == WITHHELD
    assert "123-45-6789" not in str(bot.history)
    bot.respond("hello")
    assert "123-45-6789" not in str(model.histories)


def test_handoff_reply_offers_a_human_agent(tmp_path):
    bot = make_bot(tmp_path, FakeModel([]))
    bot.respond("What was the diagnosis?")
    assert "human agent" in bot.history[-1]["content"]


def test_every_handoff_rule_hands_off(tmp_path):
    bot = make_bot(tmp_path, FakeModel([]))
    messages = [
        "What is the SSN on this claim?",
        "Her member id is 55",
        "What was the diagnosis?",
        "Is the social security number on file?",
    ]
    for message in messages:
        assert bot.respond(message) == HANDOFF_REPLY


def test_normal_questions_are_not_handed_off(tmp_path):
    model = FakeModel([{"text": "Hello!"}])
    bot = make_bot(tmp_path, model)
    assert bot.respond("Is the diagnostics line busy?") == "Hello!"


def test_keyword_model_answers_when_the_main_model_is_silent(tmp_path):
    bot = make_bot(tmp_path, FallbackModel(SilentModel(), KeywordModel()))
    reply = bot.respond("What is the status of claim C1002?")
    assert "Claim C1002" in reply
    assert "No authorization" in reply


def test_keyword_model_counts_denials_by_payer(tmp_path):
    bot = make_bot(tmp_path, KeywordModel())
    reply = bot.respond("Which payer has the most denials in 2026-11?")
    assert reply.startswith("Denials in 2026-11: Sunrise Health 2")


def test_silent_model_gets_a_safe_reply(tmp_path):
    bot = make_bot(tmp_path, SilentModel())
    assert bot.respond("hello") == NO_ANSWER


def test_a_model_that_keeps_asking_for_tools_is_stopped(tmp_path):
    looping = [ask_for_tool("look_up_claim", {"claim_id": "C1002"})] * 10
    bot = make_bot(tmp_path, FakeModel(looping))
    assert bot.respond("Status of C1002?") == STUCK_REPLY


def test_instructions_carry_the_only_state_facts_rule():
    line = "Only state facts that appear in these instructions or in tool results."
    assert line in INSTRUCTIONS
