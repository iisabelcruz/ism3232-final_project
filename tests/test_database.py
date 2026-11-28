import database


def make_db(tmp_path):
    """Create a fresh database with the sample rows, in a folder only this test uses."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return db_file


def count(db_file, table):
    """Return how many rows a table holds."""
    return len(database.query_all(db_file, f"SELECT * FROM {table}"))


def test_create_tables_twice_adds_no_duplicate_rows(tmp_path):
    db_file = make_db(tmp_path)
    database.create_tables(db_file)
    assert count(db_file, "claims") == 9
    assert count(db_file, "denials") == 5
    assert count(db_file, "change_requests") == 0


def test_find_claim_returns_a_dictionary(tmp_path):
    db_file = make_db(tmp_path)
    claim = database.find_claim(db_file, "C1002")
    assert claim["payer"] == "Sunrise Health"
    assert claim["status"] == "denied"
    assert claim["total_billed"] == 6800.00


def test_find_claim_needs_the_exact_id(tmp_path):
    db_file = make_db(tmp_path)
    assert database.find_claim(db_file, "C100") is None
    assert database.find_claim(db_file, "C10022") is None
    assert database.find_claim(db_file, "c1002") is None


def test_sql_in_a_claim_id_is_just_text(tmp_path):
    db_file = make_db(tmp_path)
    assert database.find_claim(db_file, "C1002' OR '1'='1") is None
    assert database.find_claim(db_file, "C1002; DROP TABLE claims") is None
    assert count(db_file, "claims") == 9


def test_find_denial_for_claim(tmp_path):
    db_file = make_db(tmp_path)
    denial = database.find_denial_for_claim(db_file, "C1002")
    assert denial["reason_code"] == "CO-197"
    assert database.find_denial_for_claim(db_file, "C1001") is None


def test_denial_totals_group_by_payer_for_one_month(tmp_path):
    db_file = make_db(tmp_path)
    november = database.denial_totals(db_file, "2026-11")
    assert [row["payer"] for row in november] == [
        "Sunrise Health",
        "Medicaid",
        "BlueShield Sample",
    ]
    assert november[0]["denials"] == 2
    assert november[0]["denied_dollars"] == 12500.00
    assert len(database.denial_totals(db_file, "2026-10")) == 1
    assert database.denial_totals(db_file, "2025-01") == []


def test_change_requests_get_numbers_and_wait(tmp_path):
    db_file = make_db(tmp_path)
    assert database.add_change_request(db_file, "C1002", "written off") == 1
    assert database.add_change_request(db_file, "C1003", "written off") == 2
    assert database.find_request(db_file, 1)["status"] == "waiting"
    assert len(database.waiting_requests(db_file)) == 2
    assert database.find_claim(db_file, "C1002")["status"] == "denied"


def test_approve_writes_off_the_claim_once(tmp_path):
    db_file = make_db(tmp_path)
    database.add_change_request(db_file, "C1002", "written off")
    assert database.approve_request(db_file, 1) == "Request 1 approved."
    assert database.find_claim(db_file, "C1002")["status"] == "written off"
    assert database.approve_request(db_file, 1) == "Request 1 is already approved."
    assert database.waiting_requests(db_file) == []


def test_reject_changes_nothing_and_cannot_be_approved_later(tmp_path):
    db_file = make_db(tmp_path)
    database.add_change_request(db_file, "C1002", "written off")
    assert database.reject_request(db_file, 1) == "Request 1 rejected."
    assert database.find_claim(db_file, "C1002")["status"] == "denied"
    assert database.approve_request(db_file, 1) == "Request 1 is already rejected."
    assert database.find_claim(db_file, "C1002")["status"] == "denied"


def test_unknown_request_number(tmp_path):
    db_file = make_db(tmp_path)
    assert database.find_request(db_file, 99) is None
    assert database.approve_request(db_file, 99) == "There is no request 99."
    assert database.reject_request(db_file, 99) == "There is no request 99."
