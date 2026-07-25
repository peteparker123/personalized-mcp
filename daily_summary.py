"""
Daily Email Summary Agent
=========================
Runs at a scheduled time (e.g. 6 PM daily via Windows Task Scheduler).

What it does:
1. Fetches all emails received today.
2. Sends them to Gemini AI for analysis and summarization.
3. Emails the summary back to you.

Setup:
- Set your Gemini API key as an environment variable:
    set GEMINI_API_KEY=your_api_key_here
  Or create a .env file in this directory with:
    GEMINI_API_KEY=your_api_key_here

- Schedule this script with Windows Task Scheduler to run daily.
"""

import os
import sys
import time
from datetime import datetime
from pathlib import Path

# Ensure the script's directory is in the path so we can import gmail_connector
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

# Redirect all print outputs to a log file so we can see what happens in the background
log_path = SCRIPT_DIR / "daily_summary.log"
sys.stdout = open(log_path, "a", encoding="utf-8")
sys.stderr = sys.stdout

from gmail_connector import GmailConnector
from google import genai


# =============================================================
# Configuration — Update these values
# =============================================================

YOUR_EMAIL = "jaiakash2393@gmail.com"
GEMINI_MODEL = "gemini-3.5-flash"
FALLBACK_MODEL = "gemini-2.5-flash"
MAX_RETRIES = 3
RETRY_DELAY = 10  # seconds between retries

# =============================================================
# Load API Key
# =============================================================

def load_api_key():
    """Load Gemini API key from environment variable or .env file."""

    api_key = os.environ.get("GEMINI_API_KEY")

    if api_key:
        return api_key

    # Try loading from a .env file in the script directory
    env_file = SCRIPT_DIR / ".env"

    if env_file.exists():
        with open(env_file, "r") as f:
            for line in f:
                line = line.strip()
                if line.startswith("GEMINI_API_KEY="):
                    return line.split("=", 1)[1].strip()

    print("ERROR: GEMINI_API_KEY not found.")
    print("Set it as an environment variable or add it to a .env file.")
    sys.exit(1)


# =============================================================
# Fetch Today's Emails
# =============================================================

def fetch_todays_emails(gmail):
    """Fetch all emails received today."""

    emails = gmail.search_emails("newer_than:1d", limit=50)

    if not emails:
        return []

    detailed_emails = []

    for email_meta in emails:
        try:
            full_email = gmail.read_email(email_meta["id"])
            detailed_emails.append({
                "from": full_email.get("from", "Unknown"),
                "subject": full_email.get("subject", "(No Subject)"),
                "date": full_email.get("date", ""),
                "body": full_email.get("body", "")[:1000]  # Limit body to 1000 chars
            })
        except Exception as e:
            print(f"  Warning: Could not read email {email_meta['id']}: {e}")

    return detailed_emails


# =============================================================
# Summarize with Gemini
# =============================================================

def summarize_with_gemini(emails, api_key):
    """Send today's emails to Gemini for analysis and summary."""

    if not emails:
        return "No emails received today. Your inbox was quiet!"

    # Build the email digest for the prompt
    email_digest = ""

    for i, email in enumerate(emails, 1):
        email_digest += f"\n--- Email {i} ---\n"
        email_digest += f"From: {email['from']}\n"
        email_digest += f"Subject: {email['subject']}\n"
        email_digest += f"Date: {email['date']}\n"
        email_digest += f"Body Preview: {email['body']}\n"

    # Create Gemini client
    client = genai.Client(api_key=api_key)

    system_prompt = """You are a personal email assistant. Only summarize emails about: Important Meetings, AI News, New Innovations, and Business News.
Ignore and omit all other emails (promotions, ads, social updates, or irrelevant clutter). Format as clean plain text with bullet points."""

    user_input = f"Here are my emails from today ({datetime.now().strftime('%B %d, %Y')}):\n{email_digest}"

    # Try the primary model with retries, then fall back
    models_to_try = [GEMINI_MODEL] * MAX_RETRIES + [FALLBACK_MODEL]

    for attempt, model in enumerate(models_to_try, 1):
        try:
            print(f"       Attempt {attempt}: Using {model}...")

            interaction = client.interactions.create(
                model=model,
                system_instruction=system_prompt,
                input=user_input,
                generation_config={
                    "temperature": 0.7
                }
            )

            return interaction.output_text

        except Exception as e:
            print(f"       Attempt {attempt} failed: {e}")

            if attempt < len(models_to_try):
                print(f"       Retrying in {RETRY_DELAY} seconds...")
                time.sleep(RETRY_DELAY)
            else:
                print("       All attempts failed.")
                return (
                    f"Could not generate AI summary (all {len(models_to_try)} attempts failed).\n\n"
                    f"Here is a basic list of your {len(emails)} emails from today:\n\n"
                    + "\n".join(
                        f"- {e['subject']} (from {e['from']})"
                        for e in emails
                    )
                )


# =============================================================
# Main
# =============================================================

def main():
    print(f"=== Daily Email Summary Agent ===")
    print(f"Running at: {datetime.now().strftime('%Y-%m-%d %I:%M %p')}")
    print()

    # 1. Load API key
    api_key = load_api_key()
    print("[1/4] API key loaded.")

    # 2. Connect to Gmail
    gmail = GmailConnector()
    print("[2/4] Connected to Gmail.")

    # 3. Fetch today's emails
    print("[3/4] Fetching today's emails...")
    emails = fetch_todays_emails(gmail)
    print(f"       Found {len(emails)} email(s) from today.")

    # 4. Summarize with Gemini
    print("[4/4] Analyzing with Gemini AI...")
    summary = summarize_with_gemini(emails, api_key)
    print("       Summary generated.")
    print()

    # 5. Send summary email to yourself
    today = datetime.now().strftime("%B %d, %Y")

    result = gmail.send_email(
        to=YOUR_EMAIL,
        subject=f"Your Daily Email Summary - {today}",
        body=summary
    )

    print(f"Summary sent to {YOUR_EMAIL}!")
    print(f"Message ID: {result['message_id']}")
    print()
    print("--- Summary Preview ---")
    print(summary[:500])
    print("...")


if __name__ == "__main__":
    main()
