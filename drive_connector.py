import io
import os
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaFileUpload

# Keep all 3 scopes so they share a single token.json
SCOPES = [
    "https://mail.google.com/",
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/contacts",
    "https://www.googleapis.com/auth/contacts.other.readonly"
]

class DriveConnector:
    def __init__(self):
        self.service = self.authenticate()

    def authenticate(self):
        """Authenticate with Google Drive API."""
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

        return build("drive", "v3", credentials=creds)

    # ---------------------------------------------------------
    # List Files
    # ---------------------------------------------------------

    def list_drive_files(self, max_results: int = 10, query: str = ""):
        """List files in Google Drive. Optionally provide a search query."""
        try:
            results = self.service.files().list(
                pageSize=max_results,
                q=query if query else None,
                fields="nextPageToken, files(id, name, mimeType, modifiedTime, size)",
                orderBy="modifiedTime desc"
            ).execute()
            
            items = results.get('files', [])
            
            if not items:
                return {"message": "No files found."}
                
            formatted_files = []
            for item in items:
                # Convert size from string bytes to MB if it exists
                size_str = item.get("size", "")
                size_mb = f"{int(size_str) / (1024*1024):.2f} MB" if size_str else "N/A"
                
                # Identify if it's a folder or file
                mime = item["mimeType"]
                is_folder = (mime == "application/vnd.google-apps.folder")
                item_type = "folder" if is_folder else mime
                
                formatted_files.append({
                    "id": item["id"],
                    "name": item["name"],
                    "type": item_type,
                    "is_folder": is_folder,
                    "modified": item.get("modifiedTime", ""),
                    "size": size_mb if not is_folder else "-"
                })
                
            return formatted_files
            
        except Exception as e:
            return {"error": f"Failed to list Drive files: {str(e)}"}

    # ---------------------------------------------------------
    # Download File
    # ---------------------------------------------------------

    def download_file(self, file_id: str, filename: str, download_dir: str = ""):
        """
        Download a file from Google Drive to the local machine.
        If it's a Google Doc/Sheet/Slide, it exports it.
        """
        try:
            # First, check the mime type to see if we need to export it
            file_meta = self.service.files().get(fileId=file_id, fields="name, mimeType").execute()
            mime_type = file_meta.get('mimeType', '')
            
            # Map Google formats to export formats
            export_formats = {
                'application/vnd.google-apps.document': 'application/pdf',
                'application/vnd.google-apps.spreadsheet': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                'application/vnd.google-apps.presentation': 'application/pdf'
            }
            
            if mime_type in export_formats:
                request = self.service.files().export_media(
                    fileId=file_id, 
                    mimeType=export_formats[mime_type]
                )
                if mime_type == 'application/vnd.google-apps.document' and not filename.endswith('.pdf'):
                    filename += '.pdf'
                elif mime_type == 'application/vnd.google-apps.spreadsheet' and not filename.endswith('.xlsx'):
                    filename += '.xlsx'
                elif mime_type == 'application/vnd.google-apps.presentation' and not filename.endswith('.pdf'):
                    filename += '.pdf'
            else:
                request = self.service.files().get_media(fileId=file_id)

            if not download_dir:
                download_dir = str(Path.home() / "Downloads" / "google_drive")
                
            os.makedirs(download_dir, exist_ok=True)
            save_path = Path(download_dir) / filename

            fh = io.BytesIO()
            downloader = MediaIoBaseDownload(fh, request)
            
            done = False
            while done is False:
                status, done = downloader.next_chunk()
                
            with open(save_path, 'wb') as f:
                f.write(fh.getvalue())
                
            return {"message": f"File successfully downloaded to {save_path}"}
            
        except Exception as e:
            return {"error": f"Failed to download file: {str(e)}"}

    # ---------------------------------------------------------
    # Upload File
    # ---------------------------------------------------------

    def upload_file(self, local_filepath: str, drive_filename: str = ""):
        """Upload a local file to Google Drive."""
        path = Path(local_filepath)
        
        if not path.exists():
            return {"error": f"File not found: {local_filepath}"}
            
        name = drive_filename if drive_filename else path.name
        
        try:
            file_metadata = {'name': name}
            media = MediaFileUpload(str(path), resumable=True)
            
            file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id, name'
            ).execute()
            
            return {
                "message": "File uploaded successfully!",
                "id": file.get('id'),
                "name": file.get('name')
            }
            
        except Exception as e:
            return {"error": f"Failed to upload file: {str(e)}"}

    # ---------------------------------------------------------
    # Delete / Trash Management
    # ---------------------------------------------------------

    def trash_file(self, file_id: str):
        """Move a file to Google Drive trash (recoverable)."""
        try:
            self.service.files().update(fileId=file_id, body={'trashed': True}).execute()
            return {"message": "File moved to trash successfully."}
        except Exception as e:
            return {"error": f"Failed to trash file: {str(e)}"}

    def restore_file(self, file_id: str):
        """Restore a file from Google Drive trash."""
        try:
            self.service.files().update(fileId=file_id, body={'trashed': False}).execute()
            return {"message": "File restored from trash successfully."}
        except Exception as e:
            return {"error": f"Failed to restore file: {str(e)}"}

    def delete_file(self, file_id: str):
        """Delete a file from Google Drive PERMANENTLY."""
        try:
            self.service.files().delete(fileId=file_id).execute()
            return {"message": "File deleted PERMANENTLY from Google Drive."}
        except Exception as e:
            return {"error": f"Failed to delete file: {str(e)}"}
            
    def list_trashed_files(self, max_results: int = 20):
        """List files and folders currently in the trash."""
        try:
            results = self.service.files().list(
                pageSize=max_results,
                q="trashed = true",
                fields="nextPageToken, files(id, name, mimeType, modifiedTime, size)",
                orderBy="modifiedTime desc"
            ).execute()
            
            items = results.get('files', [])
            
            if not items:
                return {"message": "The trash is empty."}
                
            formatted_files = []
            for item in items:
                size_str = item.get("size", "")
                size_mb = f"{int(size_str) / (1024*1024):.2f} MB" if size_str else "N/A"
                
                mime = item["mimeType"]
                is_folder = (mime == "application/vnd.google-apps.folder")
                item_type = "folder" if is_folder else mime
                
                formatted_files.append({
                    "id": item["id"],
                    "name": item["name"],
                    "type": item_type,
                    "is_folder": is_folder,
                    "size": size_mb if not is_folder else "-"
                })
                
            return formatted_files
            
        except Exception as e:
            return {"error": f"Failed to list trashed files: {str(e)}"}

    # ---------------------------------------------------------
    # Get Image File (for displaying inside Claude)
    # ---------------------------------------------------------

    def get_image_file(self, file_id: str):
        """
        Fetch an image file from Google Drive and return raw bytes + mime type.
        Used to display images directly inside Claude Desktop.
        """
        try:
            file_meta = self.service.files().get(
                fileId=file_id, fields="name, mimeType"
            ).execute()
            
            mime_type = file_meta.get("mimeType", "")
            
            # Only allow image types
            if not mime_type.startswith("image/"):
                return None, None
            
            request = self.service.files().get_media(fileId=file_id)
            
            file_data = io.BytesIO()
            from googleapiclient.http import MediaIoBaseDownload
            downloader = MediaIoBaseDownload(file_data, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
            
            return file_data.getvalue(), mime_type
            
        except Exception as e:
            return None, None
