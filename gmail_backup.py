import os.path
import base64
from email.mime.text import MIMEText
import re
import html
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify"
]


class GmailConnector:
    def __init__(self):
        self.service = self.authenticate()

    def authenticate(self):
        """Authenticate with Gmail API."""

        creds = None

        if os.path.exists("token.json"):
            creds = Credentials.from_authorized_user_file(
                "token.json",
                SCOPES
            )

        if not creds or not creds.valid:

            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())

            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    "credentials.json",
                    SCOPES
                )

                creds = flow.run_local_server(port=0)

            with open("token.json", "w") as token:
                token.write(creds.to_json())

        return build("gmail", "v1", credentials=creds)

    # ---------------------------------------------------------
    # List Recent Emails
    # ---------------------------------------------------------

    def list_recent_emails(self, limit: int = 10):

        api_result = self.service.users().messages().list(
            userId="me",
            maxResults=limit
        ).execute()

        messages = api_result.get("messages", [])

        if not messages:
            return []

        emails = []

        for message in messages:

            msg = self.service.users().messages().get(
                userId="me",
                id=message["id"],
                format="metadata",
                metadataHeaders=["Subject", "From", "Date"]
            ).execute()

            headers = msg["payload"]["headers"]

            subject = ""
            sender = ""
            date = ""

            for header in headers:

                if header["name"] == "Subject":
                    subject = header["value"]

                elif header["name"] == "From":
                    sender = header["value"]

                elif header["name"] == "Date":
                    date = header["value"]

            emails.append({
                "id": message["id"],
                "from": sender,
                "subject": subject,
                "date": date
            })

        return emails

    # ---------------------------------------------------------
    # Search Emails
    # ---------------------------------------------------------

    def search_emails(self, query: str, limit: int = 10):

        api_result = self.service.users().messages().list(
            userId="me",
            q=query,
            maxResults=limit
        ).execute()

        messages = api_result.get("messages", [])

        if not messages:
            return []

        results = []

        for message in messages:

            msg = self.service.users().messages().get(
                userId="me",
                id=message["id"],
                format="metadata",
                metadataHeaders=["Subject", "From", "Date"]
            ).execute()

            headers = msg["payload"]["headers"]

            subject = ""
            sender = ""
            date = ""

            for header in headers:

                if header["name"] == "Subject":
                    subject = header["value"]

                elif header["name"] == "From":
                    sender = header["value"]

                elif header["name"] == "Date":
                    date = header["value"]

            results.append({
                "id": message["id"],
                "from": sender,
                "subject": subject,
                "date": date
            })

        return results

    # ---------------------------------------------------------
    # Read Email
    # ---------------------------------------------------------

    def read_email(self, message_id: str):

        message = self.service.users().messages().get(
            userId="me",
            id=message_id,
            format="full"
        ).execute()

        headers = message["payload"]["headers"]

        subject = ""
        sender = ""
        date = ""

        for header in headers:

            if header["name"] == "Subject":
                subject = header["value"]

            elif header["name"] == "From":
                sender = header["value"]

            elif header["name"] == "Date":
                date = header["value"]

        def extract_body(payload):

            if "parts" in payload:

                for part in payload["parts"]:

                    if part["mimeType"] == "text/plain":

                        data = part["body"].get("data")

                        if data:
                            return base64.urlsafe_b64decode(
                                data
                            ).decode("utf-8")

                    result = extract_body(part)

                    if result:
                        return result

            else:

                data = payload["body"].get("data")

                if data:
                    return base64.urlsafe_b64decode(
                        data
                    ).decode("utf-8")

            return ""

        body = extract_body(message["payload"])

        return {
            "id": message_id,
            "from": sender,
            "subject": subject,
            "date": date,
            "body": body
        }

    # ---------------------------------------------------------
    # Send Email
    # ---------------------------------------------------------

    def send_email(self, to: str, subject: str, body: str):

        message = MIMEText(body)

        message["to"] = to
        message["subject"] = subject

        raw_message = base64.urlsafe_b64encode(
            message.as_bytes()
        ).decode()

        sent_message = self.service.users().messages().send(
            userId="me",
            body={
                "raw": raw_message
            }
        ).execute()

        return {
            "status": "success",
            "message_id": sent_message["id"],
            "to": to,
            "subject": subject
        }
        
    def delete_email(self, message_id: str):

        self.service.users().messages().delete(
            userId="me",
            id=message_id
        ).execute()
    
        return {
            "status": "success",
            "message": "Email deleted",
            "message_id": message_id
        }
    
    def mark_as_read(self, message_id: str):

        self.service.users().messages().modify(
            userId="me",
            id=message_id,
            body={
                "removeLabelIds": ["UNREAD"]
            }
        ).execute()
    
        return {
            "status": "success",
            "message": "Marked as read"
        }
    
    def mark_as_unread(self, message_id: str):

        self.service.users().messages().modify(
            userId="me",
            id=message_id,
            body={
                "addLabelIds": ["UNREAD"]
            }
        ).execute()
    
        return {
            "status": "success",
            "message": "Marked as unread"
        }
    def reply_email(self, message_id: str, body: str):
        """
        Reply to an existing email while preserving the thread.
        Uses Reply-To if available; otherwise falls back to From.
        """
    
        # Get original email metadata
        original = self.service.users().messages().get(
            userId="me",
            id=message_id,
            format="metadata",
            metadataHeaders=[
                "From",
                "Reply-To",
                "Subject",
                "Message-ID"
            ]
        ).execute()
    
        headers = original["payload"]["headers"]
    
        sender = ""
        reply_to = ""
        subject = ""
        message_header_id = ""
    
        for header in headers:
    
            if header["name"] == "From":
                sender = header["value"]
    
            elif header["name"] == "Reply-To":
                reply_to = header["value"]
    
            elif header["name"] == "Subject":
                subject = header["value"]
    
            elif header["name"] == "Message-ID":
                message_header_id = header["value"]
    
        # Use Reply-To if available
        recipient = reply_to if reply_to else sender
    
        # Prevent duplicate Re:
        if not subject.lower().startswith("re:"):
            subject = "Re: " + subject
    
        # Create reply
        reply = MIMEText(body)
    
        reply["To"] = recipient
        reply["Subject"] = subject
        reply["In-Reply-To"] = message_header_id
        reply["References"] = message_header_id
    
        raw = base64.urlsafe_b64encode(
            reply.as_bytes()
        ).decode()
    
        sent = self.service.users().messages().send(
            userId="me",
            body={
                "raw": raw,
                "threadId": original["threadId"]
            }
        ).execute()
    
        return {
            "status": "success",
            "message_id": sent["id"],
            "thread_id": original["threadId"],
            "recipient": recipient,
            "subject": subject
        }
        
    def permanently_delete_email(self, message_id: str):
        """
        Permanently delete an email.
        Use only for messages already in Trash.
        """
    
        self.service.users().messages().delete(
            userId="me",
            id=message_id
        ).execute()
    
        return {
            "status": "success",
            "message": "Email permanently deleted",
            "message_id": message_id
        }
        
        


# ============================================================
# Testing
# ============================================================

if __name__ == "__main__":

    gmail = GmailConnector()

    # -----------------------------
    # List Recent Emails
    # -----------------------------
    # emails = gmail.list_recent_emails()
    # print(emails)

    # -----------------------------
    # Search Emails
    # -----------------------------
    # emails = gmail.search_emails("Anthropic")
    # print(emails)

    # -----------------------------
    # Read Email
    # -----------------------------
    # email = gmail.read_email("YOUR_MESSAGE_ID")
    # print(email)

    # -----------------------------
    # Send Email
    # -----------------------------
    response = gmail.send_email(
        to="naan31494@gmail.com",
        subject="Testing My Gmail Connector",
        body="""
Hello!

This email was sent using my own Gmail Connector built with Python.

Regards,
Jai
"""
    )

    print(response)