# main.py
# Author: Isabel Cruz

from agent import SupportChatbot
from database import (
    all_claims,
    approve_request,
    create_tables,
    reject_request,
    waiting_requests,
)
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from ollama_model import OllamaModel
from settings import DB_FILE, INSTRUCTIONS, MODEL_NAME
from tools import CoralBayTools

create_tables(DB_FILE)
model = FallbackModel(OllamaModel(MODEL_NAME), KeywordModel())
bot = SupportChatbot("Ledger", INSTRUCTIONS, CoralBayTools(DB_FILE), model)

print("Type a message, or type quit to stop.")
user_message = input("You: ")
while user_message != "quit":
    print(f"{bot.name}: {bot.respond(user_message)}")
    user_message = input("You: ")

print(f"Messages in this conversation: {len(bot.history)}")

print("Staff review")
for request in waiting_requests(DB_FILE):
    number = request["number"]
    print(f"Request {number}: {request['claim_id']} to {request['new_value']}")
    answer = input("Approve? yes or no: ")
    if answer == "yes":
        print(approve_request(DB_FILE, number))
    elif answer == "no":
        print(reject_request(DB_FILE, number))
    else:
        print(f"Request {number} is still waiting.")

for claim in all_claims(DB_FILE):
    print(claim["claim_id"], claim["status"])
