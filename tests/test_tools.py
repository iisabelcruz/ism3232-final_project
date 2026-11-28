import database
from tools import CoralBayTools


def make_tools(tmp_path):
    """Build tools over a fresh database with the sample rows."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return CoralBayTools(db_file)


def customer(text):
    """Build a history that holds one customer message."""
    return [{"role": "user", "content": text}]


def test_look_up_claim_finds_the_id_inside_a_sentence(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.look_up_claim("What is the status of claim c1002?")
    assert "Claim C1002" in reply
    assert "is denied" in reply


def test_look_up_claim_includes_the_denial_reason(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.look_up_claim("C1002")
    assert "CO-197" in reply
    assert "No authorization" in reply


def test_unknown_claim_is_not_found(tmp_path):
    tools = make_tools(tmp_path)
    assert "No claim with that ID" in tools.look_up_claim("C9999")


def test_denials_by_payer_reads_the_month_from_a_sentence(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.denials_by_payer("Which payer had the most denials in 2026-11?")
    assert reply.startswith("Denials in 2026-11: Sunrise Health 2 ($12,500.00)")
    assert reply.index("Sunrise Health") < reply.index("Medicaid")


def test_denials_by_payer_accepts_a_year_and_month(tmp_path):
    tools = make_tools(tmp_path)
    assert "Sunrise Health 1 ($6,800.00)" in tools.denials_by_payer("2026-10")


def test_denials_by_payer_needs_a_real_month(tmp_path):
    tools = make_tools(tmp_path)
    assert "I need a month" in tools.denials_by_payer("recently")
    assert "I need a month" in tools.denials_by_payer("2026-13")
    assert "I need a month" in tools.denials_by_payer("November 2026")
    assert "No denials were found" in tools.denials_by_payer("2025-01")


def test_write_off_request_waits_and_changes_nothing(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run(
        "request_write_off", {"claim_id": "C1002"}, customer("Write off C1002")
    )
    assert "Request 1 was sent to the manager" in reply
    assert len(database.waiting_requests(tools.db_file)) == 1
    assert database.find_claim(tools.db_file, "C1002")["status"] == "denied"


def test_made_up_claim_id_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run(
        "look_up_claim", {"claim_id": "C1003"}, customer("Status of C1002?")
    )
    assert "has not given that claim ID" in reply


def test_write_off_with_an_id_the_analyst_never_typed_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("Please write off the denied claim")
    reply = tools.run("request_write_off", {"claim_id": "C1002"}, history)
    assert "has not given that claim ID" in reply
    assert database.waiting_requests(tools.db_file) == []


def test_missing_value_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run("request_write_off", {}, customer("write off a claim"))
    assert "claim ID is missing" in reply
    assert "month is missing" in tools.run("denials_by_payer", {}, customer("denials"))


def test_unknown_tool_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run("delete_everything", {}, customer("delete everything"))
    assert reply == "There is no tool named delete_everything."


def test_paid_claim_cannot_be_written_off(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run(
        "request_write_off", {"claim_id": "C1001"}, customer("Write off C1001")
    )
    assert "cannot be written off" in reply
    assert database.waiting_requests(tools.db_file) == []


def test_second_request_for_the_same_claim_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("Write off C1002")
    tools.run("request_write_off", {"claim_id": "C1002"}, history)
    reply = tools.run("request_write_off", {"claim_id": "C1002"}, history)
    assert "already waiting" in reply
    assert len(database.waiting_requests(tools.db_file)) == 1


def test_check_request_reports_each_state(tmp_path):
    tools = make_tools(tmp_path)
    tools.run("request_write_off", {"claim_id": "C1002"}, customer("Write off C1002"))
    asked = customer("What happened to request 1?")
    assert "is waiting for the manager" in tools.run(
        "check_request", {"number": "1"}, asked
    )
    database.approve_request(tools.db_file, 1)
    assert "was approved" in tools.run("check_request", {"number": "1"}, asked)
    assert "Request numbers look like 3" in tools.check_request("abc")
    assert "There is no request 99" in tools.check_request("99")


def test_check_request_needs_a_number_the_analyst_typed(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run("check_request", {"number": "1"}, customer("What happened?"))
    assert "has not given that request number" in reply


def test_tool_list_has_four_tools_with_documented_arguments(tmp_path):
    tools = make_tools(tmp_path)
    names = [tool.__name__ for tool in tools.tool_list()]
    assert names == [
        "look_up_claim",
        "denials_by_payer",
        "request_write_off",
        "check_request",
    ]
    for tool in tools.tool_list():
        assert "Args:" in tool.__doc__
