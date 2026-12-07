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


def test_status_report_counts_claims(tmp_path):
    db_file = make_db(tmp_path)
    assert database.status_report(db_file) == [
        {"status": "denied", "claims": 4, "billed": 22600.00},
        {"status": "paid", "claims": 3, "billed": 6600.00},
        {"status": "partial", "claims": 1, "billed": 9400.00},
        {"status": "submitted", "claims": 1, "billed": 2100.00},
    ]


def test_set_paid_amount_changes_the_chosen_claim(tmp_path):
    db_file = make_db(tmp_path)
    reply = database.set_paid_amount(db_file, "C1008", 500.00)
    assert reply == "Claim C1008 now shows 500.00 paid."
    assert database.find_claim(db_file, "C1008")["paid_amount"] == 500.00


def test_set_paid_amount_leaves_other_claims_alone(tmp_path):
    db_file = make_db(tmp_path)
    database.set_paid_amount(db_file, "C1008", 500.00)
    assert database.find_claim(db_file, "C1001")["paid_amount"] == 3360.00
    assert database.find_claim(db_file, "C1002")["paid_amount"] == 0.00


def test_set_paid_amount_refuses_impossible_amounts(tmp_path):
    db_file = make_db(tmp_path)
    too_high = database.set_paid_amount(db_file, "C1008", 5000.00)
    assert too_high == "The paid amount must be between 0 and 2,100.00."
    assert database.set_paid_amount(db_file, "C1008", -5.00) == too_high
    assert database.find_claim(db_file, "C1008")["paid_amount"] == 0.00
    assert (
        database.set_paid_amount(db_file, "C9999", 1.00) == "There is no claim C9999."
    )


def test_claim_ids_lists_every_claim(tmp_path):
    db_file = make_db(tmp_path)
    ids = database.claim_ids(db_file)
    assert len(ids) == 9
    assert ids[0] == "C1001"
    assert ids[-1] == "C1009"


def test_reset_database_restores_the_sample_data(tmp_path):
    db_file = make_db(tmp_path)
    database.add_change_request(db_file, "C1002", "written off")
    database.approve_request(db_file, 1)
    database.reset_database(db_file)
    assert database.find_claim(db_file, "C1002")["status"] == "denied"
    assert count(db_file, "claims") == 9
    assert count(db_file, "denials") == 5
    assert count(db_file, "change_requests") == 0
