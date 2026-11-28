# ism3232-final_project
the two .read runs

SQLite version 3.43.2 2023-10-10 13:08:14
Enter ".help" for usage hints.
sqlite> .read schema.sql
sqlite> .tables
change_requests  claims           denials        
sqlite> SELECT COUNT(*) FROM claims;
9
sqlite> .read schema.sql
sqlite> SELECT COUNT(*) FROM denials;
5
sqlite> .read schema.sql
sqlite> SELECT COUNT(*) FROM change_requests;
0
sqlite> .quit
(.venv) isabelcruz@Isabels-MacBook-Pro-8 module07_final_project % sqlite3 coralbayhospital.db
SQLite version 3.43.2 2023-10-10 13:08:14
Enter ".help" for usage hints.
sqlite> .read schema.sql
sqlite> .tables
change_requests  claims           denials        
sqlite> SELECT COUNT(*) FROM change_requests;
0
sqlite> SELECT COUNT(*) FROM claims;
9
sqlite> SELECT COUNT(*) FROM denials;
5
sqlite> .read schema.sql
sqlite> 

# Coral Bay Hospital Revenue Cycle Desk

A staff chat for finance analysts. Coral Bay is a fictional hospital, inspired by a large Miami hospital like Baptist Miami Hospital. All data is synthetic. It is not affiliated with Baptist.

## Run it
```
python3 main.py        # chat, then the manager's staff review
pytest -q              # tests need no Ollama
```
Ollama is asked first. If it is off, the keyword model answers lookups.

## Handoff rule (runs in code before the model)
Words: `ssn`, `social security`, `member id`, `diagnosis`.
Why a person must handle these: identifying and clinical data must never reach the model, and only a person with proper access and compliance training should handle it. A message that matches is not added to the history, so the model never sees it, even on later turns.

## Data it never stores
Patient names, Social Security numbers, member IDs and diagnoses. Claim IDs are random synthetic IDs.

## Safety checks in tools.py
- Lookups only read. Every ID is checked with `?` placeholders, so SQL text is just text.
- A tool only runs on a claim ID or request number that the analyst typed in the chat.
- The write-off tool only files a request. The manager approves it in the staff review, and approving is what changes the claim.