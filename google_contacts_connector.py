import os
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from pathlib import Path

# Same scopes as other connectors so they share token.json
SCOPES = [
    "https://mail.google.com/",
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/contacts",
    "https://www.googleapis.com/auth/contacts.other.readonly"
]

class GoogleContactsConnector:
    def __init__(self):
        self.service = self.authenticate()

    def authenticate(self):
        """Authenticate with Google People API (Contacts)."""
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

        return build("people", "v1", credentials=creds)

    def _extract_primary(self, field_list):
        """Helper to get the primary value from a list of Google Contact fields."""
        if not field_list:
            return None
        for item in field_list:
            if item.get("metadata", {}).get("primary"):
                return item.get("value")
        return field_list[0].get("value")

    def _format_contact(self, person):
        """Format raw Google Person object into a clean dictionary."""
        name = self._extract_primary(person.get("names", []))
        if not name and person.get("names"):
            name = person["names"][0].get("displayName")
            
        email = self._extract_primary(person.get("emailAddresses", []))
        phone = self._extract_primary(person.get("phoneNumbers", []))
        
        resource_name = person.get("resourceName", "")
        
        return {
            "name": name or "Unknown Name",
            "email": email,
            "phone": phone,
            "id": resource_name
        }

    def list_contacts(self, limit: int = 20):
        """List the user's saved contacts."""
        try:
            results = self.service.people().connections().list(
                resourceName='people/me',
                pageSize=limit,
                personFields='names,emailAddresses,phoneNumbers',
                sortOrder='FIRST_NAME_ASCENDING'
            ).execute()
            
            connections = results.get('connections', [])
            if not connections:
                return {"message": "No contacts found."}
                
            formatted = [self._format_contact(c) for c in connections]
            return {"contacts": formatted, "count": len(formatted)}
            
        except Exception as e:
            return {"error": f"Failed to list contacts: {str(e)}"}

    def search_contacts(self, query: str):
        """
        Search contacts by name, email, or phone number.
        This searches both saved contacts and 'Other Contacts' (people you've emailed).
        """
        try:
            results = self.service.people().searchContacts(
                query=query,
                readMask='names,emailAddresses,phoneNumbers'
            ).execute()
            
            matches = results.get('results', [])
            if not matches:
                return {"message": f"No contacts found matching '{query}'."}
                
            formatted = [self._format_contact(m.get('person', {})) for m in matches]
            return {"results": formatted, "count": len(formatted)}
            
        except Exception as e:
            return {"error": f"Failed to search contacts: {str(e)}"}

    def create_contact(self, given_name: str, family_name: str = "", email: str = "", phone: str = ""):
        """Create a new contact in Google Contacts."""
        try:
            new_contact = {
                "names": [{"givenName": given_name, "familyName": family_name}]
            }
            
            if email:
                new_contact["emailAddresses"] = [{"value": email}]
            if phone:
                new_contact["phoneNumbers"] = [{"value": phone}]
                
            result = self.service.people().createContact(
                body=new_contact
            ).execute()
            
            return {
                "status": "success",
                "message": f"Contact '{given_name} {family_name}'.strip() created.",
                "contact": self._format_contact(result)
            }
        except Exception as e:
            return {"error": f"Failed to create contact: {str(e)}"}
