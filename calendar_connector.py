import os
from datetime import datetime, timedelta
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from pathlib import Path

# Same scopes as gmail_connector.py so they can share the token.json
SCOPES = [
    "https://mail.google.com/",
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/contacts",
    "https://www.googleapis.com/auth/contacts.other.readonly"
]

class CalendarConnector:
    def __init__(self):
        self.service = self.authenticate()

    def authenticate(self):
        """Authenticate with Google Calendar API."""
        creds = None
        BASE_DIR = Path(__file__).resolve().parent
        TOKEN_FILE = BASE_DIR / "token.json"
        CREDENTIALS_FILE = BASE_DIR / "credentials.json"

        if TOKEN_FILE.exists():
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(CREDENTIALS_FILE), SCOPES
                )
                creds = flow.run_local_server(port=0)

            with open(TOKEN_FILE, "w") as token:
                token.write(creds.to_json())

        return build("calendar", "v3", credentials=creds)

    # ---------------------------------------------------------
    # List Events
    # ---------------------------------------------------------

    def list_events(self, max_results: int = 20, days_back: int = 0, days_forward: int = 30):
        """List events on the user's primary calendar within a time range."""
        time_min = (datetime.utcnow() - timedelta(days=days_back)).isoformat() + "Z"
        time_max = (datetime.utcnow() + timedelta(days=days_forward)).isoformat() + "Z"
        
        try:
            events_result = self.service.events().list(
                calendarId="primary",
                timeMin=time_min,
                timeMax=time_max,
                maxResults=max_results,
                singleEvents=True,
                orderBy="startTime"
            ).execute()
            
            events = events_result.get("items", [])
            
            if not events:
                return {"message": "No upcoming events found."}
                
            formatted_events = []
            for event in events:
                start = event["start"].get("dateTime", event["start"].get("date"))
                end = event["end"].get("dateTime", event["end"].get("date"))
                
                formatted_events.append({
                    "id": event["id"],
                    "summary": event.get("summary", "(No title)"),
                    "start": start,
                    "end": end,
                    "description": event.get("description", ""),
                    "location": event.get("location", ""),
                    "link": event.get("htmlLink", "")
                })
                
            return formatted_events
            
        except Exception as e:
            return {"error": f"Failed to list events: {str(e)}"}

    # ---------------------------------------------------------
    # Create Event
    # ---------------------------------------------------------

    def create_event(
        self,
        summary: str,
        start_time: str,
        end_time: str,
        description: str = "",
        location: str = "",
        attendees: list = None
    ):
        """
        Create a new calendar event.
        Time format should be ISO 8601, e.g., '2026-07-22T10:00:00+05:30'
        """
        event_body = {
            "summary": summary,
            "description": description,
            "location": location,
            "start": {
                "dateTime": start_time,
            },
            "end": {
                "dateTime": end_time,
            }
        }
        
        if attendees:
            event_body["attendees"] = [{"email": email.strip()} for email in attendees]

        try:
            event = self.service.events().insert(
                calendarId="primary",
                body=event_body,
                sendUpdates="all" if attendees else "none"
            ).execute()
            
            return {
                "message": "Event created successfully!",
                "id": event["id"],
                "link": event.get("htmlLink")
            }
            
        except Exception as e:
            return {"error": f"Failed to create event: {str(e)}"}

    # ---------------------------------------------------------
    # Delete Event
    # ---------------------------------------------------------

    def delete_event(self, event_id: str):
        """Delete a calendar event by ID."""
        try:
            self.service.events().delete(
                calendarId="primary",
                eventId=event_id,
                sendUpdates="all"
            ).execute()
            
            return {"message": f"Event {event_id} deleted successfully."}
            
        except Exception as e:
            return {"error": f"Failed to delete event: {str(e)}"}
