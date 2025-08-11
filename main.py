import os
import re
import google.generativeai as genai

# --- Load Gemini API Key from .env ---
from dotenv import load_dotenv
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# --- Context ---
context = {
    "session_id": "001",
    "account_number": None,
    "account_masked": None,
    "balance": 1000,
    "verified": False,
    "history": [],
    "last_agent": None
}

# --- Guardrails ---
def is_valid_account_number(acc):
    return bool(re.fullmatch(r"\d{10}", acc))

def is_valid_amount(amount):
    try:
        amt = float(amount)
        return amt > 0
    except ValueError:
        return False

def mask_account_number(acc):
    return "****" + acc[-4:] if acc else "****"

# --- Agents ---
def auth_agent(user_input):
    if not is_valid_account_number(user_input):
        return "Invalid account number. Please enter a 10-digit number.", "AuthAgent"
    context["account_number"] = user_input
    context["account_masked"] = mask_account_number(user_input)
    context["verified"] = True
    context["history"].append("verified")
    return f"Account verified: {context['account_masked']}. What do you want to do? (withdraw/deposit/balance)", "TransactionAgent"

def transaction_agent(user_input):
    parts = user_input.strip().split()
    if not parts:
        return "Please enter a command (withdraw/deposit/balance).", "TransactionAgent"

    cmd = parts[0].lower()
    if cmd == "withdraw":
        if len(parts) < 2 or not is_valid_amount(parts[1]):
            return "Enter a valid amount to withdraw.", "TransactionAgent"
        amt = float(parts[1])
        if amt > context["balance"]:
            return "Insufficient funds.", "TransactionAgent"
        context["balance"] -= amt
        context["history"].append(f"withdraw:{amt}")
        return f"Withdrawn {amt}. New balance: {context['balance']}", "TransactionAgent"

    elif cmd == "deposit":
        if len(parts) < 2 or not is_valid_amount(parts[1]):
            return "Enter a valid amount to deposit.", "TransactionAgent"
        amt = float(parts[1])
        context["balance"] += amt
        context["history"].append(f"deposit:{amt}")
        return f"Deposit successful. New balance: {context['balance']}", "TransactionAgent"

    elif cmd == "balance":
        return f"Your balance is {context['balance']}", "TransactionAgent"

    else:
        return "Command not recognized. Transferring to support...", "SupportAgent"

def support_agent(user_input):
    if "human" in user_input.lower():
        return "Connecting to human support... Please wait.", "SupportAgent"
    elif "back" in user_input.lower():
        return "Returning to transaction agent.", "TransactionAgent"
    else:
        return "Support here: type 'human' to escalate, or 'back' to return.", "SupportAgent"

# --- Agent mapping ---
agents = {
    "AuthAgent": auth_agent,
    "TransactionAgent": transaction_agent,
    "SupportAgent": support_agent
}

# --- Gemini helper ---
def ask_gemini(prompt):
    model = genai.GenerativeModel("gemini-2.0-flash")
    response = model.generate_content(prompt)
    return response.text.strip()

# --- Main loop ---
def main():
    print("Welcome to Bank Agent System!")
    print("Please enter your 10-digit account number:")

    current_agent = "AuthAgent"

    while True:
        user_input = input("> ").strip()
        if user_input.lower() == "exit":
            print("Goodbye!")
            break

        # Process via our local agent logic
        reply, next_agent = agents[current_agent](user_input)

        # Optional: Enhance agent reply using Gemini for natural tone
        gemini_reply = ask_gemini(f"Rewrite this bank agent reply in a friendly tone: {reply}")
        print(gemini_reply)

        current_agent = next_agent
        context["last_agent"] = current_agent

if __name__ == "__main__":
    main()
