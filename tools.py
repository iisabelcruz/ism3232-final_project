# tools.py
# Author: Isabel Cruz

import database

MONTH_NUMBERS = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12"]
WRITE_OFF = "written off"
WRITE_OFF_STATUSES = ("denied", "partial")


class CoralBayTools:
    """The tools the model may ask for. Every request is checked in run first.

    In the checks below, "customer" means whoever types in the chat. At Coral Bay
    that is a finance analyst.
    """

    def __init__(self, db_file):
        """Remember which database the tools read and write."""
        self.db_file = db_file

    def tool_list(self):
        """Return the tools the model may ask for. They are not called here."""
        return [
            self.look_up_claim,
            self.denials_by_payer,
            self.request_write_off,
            self.check_request,
        ]

    def look_up_claim(self, claim_id):
        """Look up one claim: its payer, service line, amounts, status and denial.

        Args:
            claim_id: The claim ID the analyst typed. Never guess one.
        """
        for word in claim_id.upper().split():
            claim = database.find_claim(self.db_file, word.strip("?.!,#"))
            if claim is not None:
                return self.describe(claim)
        return "No claim with that ID was found. Claim IDs look like C1001."

    def denials_by_payer(self, month):
        """Count the denials and denied dollars for each payer in one month.

        Args:
            month: The month as year-month, like 2026-11.
        """
        month = self.find_month(month)
        if month is None:
            return "I need a month written like 2026-11."
        totals = database.denial_totals(self.db_file, month)
        if totals == []:
            return f"No denials were found for {month}."
        parts = []
        for row in totals:
            parts.append(
                f"{row['payer']} {row['denials']} (${row['denied_dollars']:,.2f})"
            )
        return f"Denials in {month}: " + ", ".join(parts) + "."

    def request_write_off(self, claim_id):
        """Ask the revenue cycle manager to write off one claim. The manager must approve it.

        Args:
            claim_id: The claim ID the analyst typed. Never guess one.
        """
        claim_id = claim_id.upper()
        claim = database.find_claim(self.db_file, claim_id)
        if claim is None:
            return "No claim with that ID was found. Claim IDs look like C1001."
        if claim["status"] not in WRITE_OFF_STATUSES:
            return (
                f"Claim {claim_id} is {claim['status']}, so it cannot be written off. "
                "Only denied or partial claims can be."
            )
        waiting = database.find_waiting_request(self.db_file, claim_id)
        if waiting is not None:
            return (
                f"Request {waiting['number']} for claim {claim_id} "
                "is already waiting for the manager."
            )
        number = database.add_change_request(self.db_file, claim_id, WRITE_OFF)
        return (
            f"Request {number} was sent to the manager. "
            "The claim has not been written off yet."
        )

    def check_request(self, number):
        """Check what the manager decided about one write-off request.

        Args:
            number: The request number the analyst typed. Never guess one.
        """
        try:
            request = database.find_request(self.db_file, int(number))
        except ValueError:
            return "Request numbers look like 3."
        except OverflowError:
            return f"There is no request {number}."
        if request is None:
            return f"There is no request {number}."
        claim_id = request["claim_id"]
        if request["status"] == "waiting":
            return f"Request {number} for claim {claim_id} is waiting for the manager."
        return f"Request {number} for claim {claim_id} was {request['status']}."

    def describe(self, claim):
        """Return one claim, and its denial if it has one, as a sentence."""
        text = (
            f"Claim {claim['claim_id']} ({claim['payer']}, {claim['service_line']}) "
            f"is {claim['status']}. Billed ${claim['total_billed']:,.2f}, "
            f"paid ${claim['paid_amount']:,.2f}."
        )
        denial = database.find_denial_for_claim(self.db_file, claim["claim_id"])
        if denial is not None:
            text += (
                f" Denial {denial['reason_code']}: {denial['reason']}, "
                f"${denial['denied_amount']:,.2f} on {denial['denial_date']}."
            )
        return text

    def find_month(self, text):
        """Find a month written like 2026-11 in text. Return it, or None."""
        for word in self.words(str(text)).split():
            year = word[:4]
            dash = word[4:5]
            month = word[5:]
            if (
                len(word) == 7
                and dash == "-"
                and year.isdigit()
                and month in MONTH_NUMBERS
            ):
                return word
        return None

    def run(self, name, arguments, history):
        """Check one tool request. Run the tool only if every check passes."""
        if name == "look_up_claim":
            claim_id = self.clean(arguments, "claim_id")
            if claim_id == "":
                return "The claim ID is missing. Ask the analyst for it."
            if not self.customer_said(history, claim_id):
                return "The analyst has not given that claim ID. Ask them for it."
            return self.look_up_claim(claim_id)
        if name == "denials_by_payer":
            month = self.clean(arguments, "month")
            if month == "":
                return "The month is missing. Ask the analyst which month."
            return self.denials_by_payer(month)
        if name == "request_write_off":
            claim_id = self.clean(arguments, "claim_id")
            if claim_id == "":
                return "The claim ID is missing. Ask the analyst for it."
            if not self.customer_said(history, claim_id):
                return "The analyst has not given that claim ID. Ask them for it."
            return self.request_write_off(claim_id)
        if name == "check_request":
            number = self.clean(arguments, "number")
            if number == "":
                return "The request number is missing. Ask the analyst for it."
            if not self.customer_said(history, number):
                return "The analyst has not given that request number. Ask them for it."
            return self.check_request(number)
        return f"There is no tool named {name}."

    def clean(self, arguments, key):
        """Return one argument as text without extra spaces, or "" if it is missing."""
        return str(arguments.get(key, "")).strip()

    def words(self, text):
        """Return text in lower case as whole words, without ?.!,# around each word."""
        cleaned = []
        for word in text.lower().split():
            cleaned.append(word.strip("?.!,#"))
        return " " + " ".join(cleaned) + " "

    def customer_said(self, history, text):
        """Return True if the customer typed text as whole words."""
        wanted = self.words(text)
        for message in history:
            if message["role"] == "user" and wanted in self.words(message["content"]):
                return True
        return False
