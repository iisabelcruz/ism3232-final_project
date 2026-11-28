# database.py
# Author: Isabel Cruz

import sqlite3


def query_all(db_file, sql, values=()):
    """Run a SELECT and return every row as a dictionary."""
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(sql, values).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def query_one(db_file, sql, values=()):
    """Run a SELECT and return the first row as a dictionary, or None."""
    rows = query_all(db_file, sql, values)
    if rows == []:
        return None
    return rows[0]


def change(db_file, sql, values=()):
    """Run an INSERT or UPDATE, save it, and return the ID of the last row inserted."""
    conn = sqlite3.connect(db_file)
    cursor = conn.execute(sql, values)
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id


def create_tables(db_file):
    """Create the tables and the sample rows, unless they are already there."""
    with open("schema.sql") as f:
        script = f.read()
    conn = sqlite3.connect(db_file)
    conn.executescript(script)
    conn.commit()
    conn.close()


def find_claim(db_file, claim_id):
    """Return one claim, or None if there is no claim with exactly this ID."""
    return query_one(db_file, "SELECT * FROM claims WHERE claim_id = ?", (claim_id,))


def find_denial_for_claim(db_file, claim_id):
    """Return the denial on one claim, or None if the claim was not denied."""
    return query_one(db_file, "SELECT * FROM denials WHERE claim_id = ?", (claim_id,))


def denial_totals(db_file, month):
    """Return the denials and denied dollars for each payer in one month (YYYY-MM)."""
    return query_all(
        db_file,
        """SELECT c.payer AS payer,
                  COUNT(*) AS denials,
                  SUM(d.denied_amount) AS denied_dollars
           FROM denials d JOIN claims c ON c.claim_id = d.claim_id
           WHERE substr(d.denial_date, 1, 7) = ?
           GROUP BY c.payer
           ORDER BY denials DESC, denied_dollars DESC""",
        (month,),
    )


def add_change_request(db_file, claim_id, new_value):
    """File a change request that waits for the manager. Return its number."""
    return change(
        db_file,
        "INSERT INTO change_requests (claim_id, new_value) VALUES (?, ?)",
        (claim_id, new_value),
    )


def find_request(db_file, number):
    """Return one change request, or None if there is no request with this number."""
    return query_one(
        db_file, "SELECT * FROM change_requests WHERE number = ?", (number,)
    )


def find_waiting_request(db_file, claim_id):
    """Return the waiting request for one claim, or None if nothing is waiting."""
    return query_one(
        db_file,
        "SELECT * FROM change_requests WHERE claim_id = ? AND status = 'waiting'",
        (claim_id,),
    )


def waiting_requests(db_file):
    """Return every request still waiting for the manager, oldest first."""
    return query_all(
        db_file,
        "SELECT * FROM change_requests WHERE status = 'waiting' ORDER BY number",
    )


def approve_request(db_file, number):
    """Apply a waiting request to its claim and mark it approved. Only works once."""
    request = find_request(db_file, number)
    if request is None:
        return f"There is no request {number}."
    if request["status"] != "waiting":
        return f"Request {number} is already {request['status']}."
    conn = sqlite3.connect(db_file)
    conn.execute(
        "UPDATE claims SET status = ? WHERE claim_id = ?",
        (request["new_value"], request["claim_id"]),
    )
    conn.execute(
        "UPDATE change_requests SET status = 'approved' WHERE number = ?", (number,)
    )
    conn.commit()
    conn.close()
    return f"Request {number} approved."


def reject_request(db_file, number):
    """Mark a waiting request rejected. The claim is left alone."""
    request = find_request(db_file, number)
    if request is None:
        return f"There is no request {number}."
    if request["status"] != "waiting":
        return f"Request {number} is already {request['status']}."
    change(
        db_file,
        "UPDATE change_requests SET status = 'rejected' WHERE number = ?",
        (number,),
    )
    return f"Request {number} rejected."


def all_claims(db_file):
    """Return every claim, in ID order."""
    return query_all(db_file, "SELECT * FROM claims ORDER BY claim_id")
