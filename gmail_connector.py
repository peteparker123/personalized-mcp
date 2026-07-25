import os
import base64
import tempfile
import re
import html
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from pathlib import Path

SCOPES = [
    "https://mail.google.com/",
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/contacts",
    "https://www.googleapis.com/auth/contacts.other.readonly"
]


class GmailConnector:
    def __init__(self):
        self.service = self.authenticate()

    def authenticate(self):
        """Authenticate with Gmail API."""
    
        creds = None
    
        BASE_DIR = Path(__file__).resolve().parent
        TOKEN_FILE = BASE_DIR / "token.json"
        CREDENTIALS_FILE = BASE_DIR / "credentials.json"
    
        if TOKEN_FILE.exists():
            creds = Credentials.from_authorized_user_file(
                str(TOKEN_FILE),
                SCOPES
            )
           
    
        if not creds or not creds.valid:
    
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
    
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(CREDENTIALS_FILE),
                    SCOPES
                )
    
                creds = flow.run_local_server(port=0)
                
    
            with open(TOKEN_FILE, "w") as token:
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

    def read_email(self, message_id: str, include_metadata: bool = False):
        """
        Read an email.
    
        Parameters
        ----------
        message_id : str
            Gmail message ID.
    
        include_metadata : bool, optional
            If True, also returns metadata like:
            - to
            - cc
            - bcc (if available)
            - reply_to
            - thread_id
            - label_ids
            - snippet
            - attachments
    
        Default is False.
        """
    
        message = self.service.users().messages().get(
            userId="me",
            id=message_id,
            format="full"
        ).execute()
    
        headers = message["payload"]["headers"]
    
        subject = ""
        sender = ""
        receiver = ""
        cc = ""
        bcc = ""
        reply_to = ""
        date = ""
    
        for header in headers:
    
            name = header["name"].lower()
            value = header["value"]
    
            if name == "subject":
                subject = value
    
            elif name == "from":
                sender = value
    
            elif name == "to":
                receiver = value
    
            elif name == "cc":
                cc = value
    
            elif name == "bcc":
                bcc = value
    
            elif name == "reply-to":
                reply_to = value
    
            elif name == "date":
                date = value
    
        plain_text = ""
        html_body = ""
    
        def decode_data(data):
    
            if not data:
                return ""
    
            padding = 4 - (len(data) % 4)
    
            if padding != 4:
                data += "=" * padding
    
            return base64.urlsafe_b64decode(data).decode(
                "utf-8",
                errors="ignore"
            )
    
        attachments = []
    
        def extract_parts(payload):
            nonlocal plain_text, html_body
    
            mime = payload.get("mimeType", "")
    
            if mime == "text/plain":
    
                data = payload.get("body", {}).get("data")
    
                if data:
                    plain_text = decode_data(data)
    
            elif mime == "text/html":
    
                data = payload.get("body", {}).get("data")
    
                if data:
                    html_body = decode_data(data)
    
            filename = payload.get("filename")
    
            attachment_id = payload.get("body", {}).get("attachmentId")
    
            if filename and attachment_id:
                attachments.append({
                    "filename": filename,
                    "attachment_id": attachment_id,
                    "mime_type": mime,
                    "size": payload.get("body", {}).get("size", 0)
                })
    
            for part in payload.get("parts", []):
                extract_parts(part)
    
        extract_parts(message["payload"])
    
        if not plain_text and html_body:
    
            readable = re.sub(
                r"(?i)<(br|/p|/div|/li)>",
                "\n",
                html_body
            )
    
            readable = re.sub(r"<[^>]+>", "", readable)
    
            readable = html.unescape(readable)
    
            readable = re.sub(r"\n\s*\n+", "\n\n", readable)
    
            plain_text = readable.strip()
    
        response = {
            "id": message_id,
            "from": sender,
            "subject": subject,
            "date": date,
            "body": plain_text,
            "html": html_body
        }
    
        if include_metadata:
    
            response.update({
                "to": receiver,
                "cc": cc,
                "bcc": bcc,
                "reply_to": reply_to,
                "thread_id": message.get("threadId"),
                "label_ids": message.get("labelIds", []),
                "snippet": message.get("snippet", ""),
                "attachments": attachments
            })
    
        return response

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
        """
        Move an email to Gmail Trash.
        """

        self.service.users().messages().trash(
            userId="me",
            id=message_id
        ).execute()
    
        return {
            "status": "success",
            "message": "Email moved to Trash",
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
        
    def create_draft(self, to: str, subject: str, body: str):

        message = MIMEText(body)
    
        message["to"] = to
        message["subject"] = subject
    
        raw = base64.urlsafe_b64encode(
            message.as_bytes()
        ).decode()
    
        draft = self.service.users().drafts().create(
            userId="me",
            body={
                "message": {
                    "raw": raw
                }
            }
        ).execute()
    
        return {
            "status": "success",
            "draft_id": draft["id"]
        }
        
    def list_drafts(self, limit: int = 10):
        """
        List Gmail drafts.
        """
    
        response = self.service.users().drafts().list(
            userId="me",
            maxResults=limit
        ).execute()
    
        drafts = response.get("drafts", [])
    
        if not drafts:
            return []
    
        results = []
    
        for draft in drafts:
    
            draft_data = self.service.users().drafts().get(
                userId="me",
                id=draft["id"]
            ).execute()
    
            message = draft_data["message"]
    
            headers = message["payload"]["headers"]
    
            subject = ""
            receiver = ""
    
            for header in headers:
    
                if header["name"] == "Subject":
                    subject = header["value"]
    
                elif header["name"] == "To":
                    receiver = header["value"]
    
            results.append({
                "draft_id": draft["id"],
                "message_id": message["id"],
                "to": receiver,
                "subject": subject
            })
    
        return results
    
    def delete_draft(self, draft_id: str):
        """
        Delete a Gmail draft.
        """
    
        self.service.users().drafts().delete(
            userId="me",
            id=draft_id
        ).execute()
    
        return {
            "status": "success",
            "message": "Draft deleted successfully",
            "draft_id": draft_id
        }
        
    def permanently_delete_email(self, message_id: str):
        """
        Permanently delete an email.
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
        
    def list_trash_emails(self, max_results: int = 10):
        """
        List emails that are currently in the Trash.
        """
    
        results = self.service.users().messages().list(
            userId="me",
            labelIds=["TRASH"],
            maxResults=max_results
        ).execute()
    
        messages = results.get("messages", [])
    
        emails = []
    
        for msg in messages:
            message = self.service.users().messages().get(
                userId="me",
                id=msg["id"],
                format="metadata",
                metadataHeaders=["From", "Subject", "Date"]
            ).execute()
    
            headers = message["payload"]["headers"]
    
            email = {
                "id": message["id"],
                "from": "",
                "subject": "",
                "date": ""
            }
    
            for header in headers:
                if header["name"] == "From":
                    email["from"] = header["value"]
                elif header["name"] == "Subject":
                    email["subject"] = header["value"]
                elif header["name"] == "Date":
                    email["date"] = header["value"]
    
            emails.append(email)
    
        return emails

    # ---------------------------------------------------------
    # List Attachments
    # ---------------------------------------------------------

    def list_attachments(self, message_id: str):
        """
        List all attachments for a given email.

        Returns a list of dicts with:
        - filename
        - attachment_id
        - mime_type
        - size (bytes)
        """

        message = self.service.users().messages().get(
            userId="me",
            id=message_id,
            format="full"
        ).execute()

        attachments = []

        def extract_attachments(payload):

            filename = payload.get("filename")
            attachment_id = payload.get("body", {}).get("attachmentId")

            if filename and attachment_id:
                attachments.append({
                    "filename": filename,
                    "attachment_id": attachment_id,
                    "mime_type": payload.get("mimeType", ""),
                    "size": payload.get("body", {}).get("size", 0)
                })

            for part in payload.get("parts", []):
                extract_attachments(part)

        extract_attachments(message["payload"])

        return attachments

    # ---------------------------------------------------------
    # Download Attachment
    # ---------------------------------------------------------

    def download_attachment(
        self,
        message_id: str,
        attachment_id: str,
        filename: str,
        download_dir: str = ""
    ):
        """
        Download a single attachment and save it to disk.

        Parameters
        ----------
        message_id : str
            Gmail message ID.
        attachment_id : str
            Attachment ID (from list_attachments).
        filename : str
            Name to save the file as.
        download_dir : str, optional
            Directory to save to.
            Defaults to ~/Downloads/gmail_attachments.
        """

        if not download_dir:
            download_dir = str(
                Path.home() / "Downloads" / "gmail_attachments"
            )

        os.makedirs(download_dir, exist_ok=True)

        attachment = self.service.users().messages().attachments().get(
            userId="me",
            messageId=message_id,
            id=attachment_id
        ).execute()

        file_data = base64.urlsafe_b64decode(
            attachment["data"]
        )

        file_path = os.path.join(download_dir, filename)

        # Avoid overwriting — append (1), (2), etc.
        base_name, ext = os.path.splitext(filename)
        counter = 1

        while os.path.exists(file_path):
            file_path = os.path.join(
                download_dir,
                f"{base_name} ({counter}){ext}"
            )
            counter += 1

        with open(file_path, "wb") as f:
            f.write(file_data)

        return {
            "status": "success",
            "filename": os.path.basename(file_path),
            "path": file_path,
            "size_bytes": len(file_data)
        }

    # ---------------------------------------------------------
    # Download All Attachments
    # ---------------------------------------------------------

    def download_all_attachments(
        self,
        message_id: str,
        download_dir: str = ""
    ):
        """
        Download all attachments from an email.

        Parameters
        ----------
        message_id : str
            Gmail message ID.
        download_dir : str, optional
            Directory to save to.
            Defaults to ~/Downloads/gmail_attachments.
        """

        attachments = self.list_attachments(message_id)

        if not attachments:
            return {
                "status": "success",
                "message": "No attachments found in this email",
                "downloaded": []
            }

        downloaded = []

        for att in attachments:

            result = self.download_attachment(
                message_id=message_id,
                attachment_id=att["attachment_id"],
                filename=att["filename"],
                download_dir=download_dir
            )

            downloaded.append(result)

        return {
            "status": "success",
            "total": len(downloaded),
            "downloaded": downloaded
        }

    # ---------------------------------------------------------
    # Send Email with Generated Attachment (PDF / DOCX) 
    # ---------------------------------------------------------

    def send_email_with_attachment(
        self,
        to: str,
        subject: str,
        body: str,
        content: str,
        filename: str,
        file_format: str = "pdf"
    ):
        """
        Convert text content into a PDF or DOCX file and send it
        as an email attachment.

        Parameters
        ----------
        to : str
            Recipient email address.
        subject : str
            Email subject line.
        body : str
            Email body text (the message itself, not the attachment).
        content : str
            The text content to convert into the attachment file.
        filename : str
            Name for the attached file (e.g. "report.pdf").
            Extension is auto-corrected to match file_format.
        file_format : str
            "pdf" or "docx". Defaults to "pdf".
        """

        file_format = file_format.lower().strip()

        if file_format not in ("pdf", "docx"):
            return {
                "status": "error",
                "message": "file_format must be 'pdf' or 'docx'"
            }

        # Ensure filename has the correct extension
        base_name = os.path.splitext(filename)[0]
        filename = f"{base_name}.{file_format}"

        # --- Generate the file in a temp directory ---
        tmp_dir = tempfile.mkdtemp()
        file_path = os.path.join(tmp_dir, filename)

        if file_format == "pdf":
            from fpdf import FPDF

            pdf = FPDF()
            pdf.set_auto_page_break(auto=True, margin=15)
            pdf.add_page()
            pdf.set_font("Helvetica", size=12)

            # Replace unsupported Unicode characters (like emojis/smart quotes)
            # with standard equivalents or '?' so FPDF doesn't crash or skip text.
            safe_content = content.encode("latin-1", "replace").decode("latin-1")

            pdf.multi_cell(0, 7, text=safe_content)

            pdf.output(file_path)

        else:  # docx
            from docx import Document

            doc = Document()

            for paragraph in content.split("\n\n"):
                doc.add_paragraph(paragraph)

            doc.save(file_path)

        # --- Build MIME multipart message ---
        msg = MIMEMultipart()
        msg["To"] = to
        msg["Subject"] = subject

        # Email body
        msg.attach(MIMEText(body))

        # Attach the file
        with open(file_path, "rb") as f:
            attachment = MIMEBase("application", "octet-stream")
            attachment.set_payload(f.read())

        encoders.encode_base64(attachment)
        attachment.add_header(
            "Content-Disposition",
            f'attachment; filename="{filename}"'
        )
        msg.attach(attachment)

        # --- Send via Gmail API ---
        raw = base64.urlsafe_b64encode(
            msg.as_bytes()
        ).decode()

        sent = self.service.users().messages().send(
            userId="me",
            body={"raw": raw}
        ).execute()

        # Cleanup temp file
        os.remove(file_path)
        os.rmdir(tmp_dir)

        return {
            "status": "success",
            "message_id": sent["id"],
            "to": to,
            "subject": subject,
            "attachment": filename,
            "format": file_format
        }

    # ---------------------------------------------------------
    # Get Image Attachment (for displaying inside Claude)
    # ---------------------------------------------------------

    def get_image_attachment(self, message_id: str, attachment_id: str):
        """
        Fetch an image attachment from an email and return it as raw bytes.
        This is used to display images directly inside Claude Desktop.
        """
        try:
            attachment = self.service.users().messages().attachments().get(
                userId="me",
                messageId=message_id,
                id=attachment_id
            ).execute()

            file_data = base64.urlsafe_b64decode(attachment["data"])
            return file_data

        except Exception as e:
            return None


# ============================================================
# Testing
# ============================================================

if __name__ == "__main__":
    gmail = GmailConnector()

    # Test: Send an email with a PDF attachment
    result = gmail.send_email_with_attachment(
        to="jaiakash2393@gmail.com",
        subject="Test PDF from MCP",
        body="Hi, please find the attached test PDF.",
        content="This is a test document.\n\nIt was generated automatically by the Gmail MCP connector.\n\nIf you can read this, the attachment feature works!",
        filename="test_document",
        file_format="pdf"
    )

    print("Send result:", result)
