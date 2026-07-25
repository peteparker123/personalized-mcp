import os
# Relax OAuth scope requirements so it doesn't crash if the user forgets to check a box
os.environ["OAUTHLIB_RELAX_TOKEN_SCOPE"] = "1"

import tempfile
from fastmcp import FastMCP
from fastmcp.utilities.types import Image
from gmail_connector import GmailConnector
from local_fs_connector import LocalFSConnector
from calendar_connector import CalendarConnector
from drive_connector import DriveConnector
from youtube_connector import YouTubeConnector
from whatsapp_connector import WhatsAppConnector
from system_control_connector import SystemControlConnector
from google_forms_connector import GoogleFormsConnector
from google_contacts_connector import GoogleContactsConnector

# ---------------------------------------------------
# Create MCP Server
# ---------------------------------------------------

mcp = FastMCP("Unified MCP")

# Initialize connectors
gmail = GmailConnector()
local_fs = LocalFSConnector()
calendar = CalendarConnector()
drive = DriveConnector()
youtube = YouTubeConnector()
whatsapp = WhatsAppConnector()
system = SystemControlConnector()
google_forms = GoogleFormsConnector()
contacts = GoogleContactsConnector()

# ---------------------------------------------------
# WhatsApp Tools
# ---------------------------------------------------

@mcp.tool
def open_whatsapp():
    """
    Open WhatsApp Web in a Chrome browser.
    First time will require QR code scan with phone.
    After that, the session stays saved automatically.
    """
    return whatsapp.open_whatsapp()

@mcp.tool
def send_whatsapp_message(contact_name: str, message: str):
    """
    Send a WhatsApp message to a specific contact or group.
    The contact_name must match exactly as it appears in WhatsApp.
    """
    return whatsapp.send_message(contact_name, message)

@mcp.tool
def read_whatsapp_messages(contact_name: str, count: int = 10):
    """
    Read recent messages from a specific WhatsApp contact or group.
    Returns the last 'count' messages with sender direction and timestamp.
    """
    return whatsapp.read_recent_messages(contact_name, count)

@mcp.tool
def check_unread_whatsapp():
    """
    Check for unread WhatsApp messages across all chats.
    Returns a list of contacts with unread message counts.
    """
    return whatsapp.check_unread_chats()

@mcp.tool
def close_whatsapp():
    """
    Close the WhatsApp Web browser window.
    """
    return whatsapp.close_browser()

# ---------------------------------------------------
# YouTube Tools
# ---------------------------------------------------

@mcp.tool
def search_youtube(query: str, max_results: int = 5):
    """
    Search YouTube for videos. 
    Returns the title, channel name, description, and link to the video.
    """
    return youtube.search_youtube(query, max_results)

@mcp.tool
def get_youtube_video_details(video_id: str):
    """
    Get detailed statistics and info about a specific YouTube video using its video_id.
    Returns view count, likes, comments, and the full description.
    """
    return youtube.get_video_details(video_id)

@mcp.tool
def get_my_youtube_subscriptions(max_results: int = 20):
    """
    List the YouTube channels the user is subscribed to.
    """
    return youtube.get_my_subscriptions(max_results)

@mcp.tool
def get_my_liked_youtube_videos(max_results: int = 10):
    """
    List the user's most recently liked YouTube videos.
    Returns the video title, channel, views, likes, and a clickable link.
    """
    return youtube.get_my_liked_videos(max_results)

@mcp.tool
def comment_on_youtube_video(video_id: str, comment_text: str):
    """
    Post a new top-level comment on a specific YouTube video on behalf of the user.
    """
    return youtube.comment_on_video(video_id, comment_text)

@mcp.tool
def delete_youtube_comment(comment_id: str):
    """
    Delete a YouTube comment using its comment_id.
    """
    return youtube.delete_comment(comment_id)

@mcp.tool
def like_youtube_video(video_id: str):
    """
    Like a YouTube video.
    """
    return youtube.rate_video(video_id, "like")

@mcp.tool
def remove_youtube_like(video_id: str):
    """
    Remove a like from a YouTube video (unlike).
    """
    return youtube.rate_video(video_id, "none")

@mcp.tool
def subscribe_to_youtube_channel(channel_id: str):
    """
    Subscribe to a YouTube channel.
    """
    return youtube.subscribe_to_channel(channel_id)

@mcp.tool
def unsubscribe_from_youtube_channel(subscription_id: str):
    """
    Unsubscribe from a YouTube channel. You must first use get_my_youtube_subscriptions to find the subscription_id.
    """
    return youtube.unsubscribe_from_channel(subscription_id)

@mcp.tool
def play_youtube_video(video_id: str):
    """
    Play a YouTube video by automatically opening it in the user's default web browser.
    Use this when the user says 'play', 'open', or 'watch' a video.
    """
    return youtube.open_video(video_id)

# ---------------------------------------------------
# Google Drive Tools
# ---------------------------------------------------

@mcp.tool
def list_drive_files(max_results: int = 10, query: str = ""):
    """
    List files and folders in the user's Google Drive.
    You can optionally pass a query to search (e.g. "name contains 'report'").
    """
    return drive.list_drive_files(max_results, query)

@mcp.tool
def download_drive_file(file_id: str, filename: str, download_dir: str = ""):
    """
    Download a file from Google Drive to the local machine using its file_id.
    If it's a Google Doc/Sheet/Slide, it automatically exports it as a PDF or Excel file.
    """
    return drive.download_file(file_id, filename, download_dir)

@mcp.tool
def upload_drive_file(local_filepath: str, drive_filename: str = ""):
    """
    Upload a local file to Google Drive.
    Pass the absolute local_filepath. Optionally provide a different name to save it as in Drive.
    """
    return drive.upload_file(local_filepath, drive_filename)

@mcp.tool
def delete_drive_file(file_id: str):
    """
    Delete a file or folder from Google Drive PERMANENTLY.
    """
    return drive.delete_file(file_id)

@mcp.tool
def list_trashed_drive_files(max_results: int = 20):
    """
    List files and folders currently in the Google Drive trash.
    """
    return drive.list_trashed_files(max_results)

@mcp.tool
def trash_drive_file(file_id: str):
    """
    Move a file or folder to the Google Drive trash (it can be restored later).
    """
    return drive.trash_file(file_id)

@mcp.tool
def restore_drive_file(file_id: str):
    """
    Restore a file or folder from the Google Drive trash back to normal.
    """
    return drive.restore_file(file_id)

@mcp.tool
def analyze_drive_file(file_id: str):
    """
    Analyze a file directly from Google Drive without permanently saving it.
    Supports .ipynb notebooks, .pdf, .docx, code, and images.
    """
    try:
        file_meta = drive.service.files().get(fileId=file_id, fields="name").execute()
        filename = file_meta.get('name', 'temp_file')
        
        with tempfile.TemporaryDirectory() as temp_dir:
            result = drive.download_file(file_id, filename, temp_dir)
            if "error" in result:
                return result
                
            downloaded_files = os.listdir(temp_dir)
            if not downloaded_files:
                return {"error": "File failed to download."}
                
            actual_path = os.path.join(temp_dir, downloaded_files[0])
            analysis = local_fs.analyze_file(actual_path)
            
            # Clean up the temp path from the output so the user doesn't get confused
            if "path" in analysis:
                analysis["path"] = f"Google Drive (ID: {file_id})"
                
            return analysis
    except Exception as e:
        return {"error": f"Failed to analyze drive file: {str(e)}"}

@mcp.tool
def analyze_drive_folder(folder_id: str, max_files: int = 10):
    """
    Analyze a Google Drive folder.
    It automatically lists the files in the folder and analyzes only the relevant ones.
    """
    query = f"'{folder_id}' in parents and trashed = false"
    files = drive.list_drive_files(max_results=50, query=query)
    
    if isinstance(files, dict) and ("error" in files or "message" in files):
        return files

    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            downloaded = 0
            for f in files:
                if downloaded >= max_files:
                    break
                # Skip sub-folders
                if f.get('type') == 'application/vnd.google-apps.folder':
                    continue
                    
                drive.download_file(f['id'], f['name'], temp_dir)
                downloaded += 1
                
            if downloaded == 0:
                return {"message": "No analyzable files found in this folder."}
                
            analysis = local_fs.analyze_directory(temp_dir, max_files)
            analysis["directory"] = f"Google Drive Folder (ID: {folder_id})"
            return analysis
    except Exception as e:
        return {"error": f"Failed to analyze drive folder: {str(e)}"}

# ---------------------------------------------------
# Calendar Tools
# ---------------------------------------------------

@mcp.tool
def list_events(max_results: int = 20, days_back: int = 0, days_forward: int = 30):
    """
    List Google Calendar events within a specific time range.
    Use days_back to see past events (e.g. days_back=7 for last week).
    Use days_forward to see future events (e.g. days_forward=30 for next month).
    Returns the event title, start/end times, and ID for each event.
    """
    return calendar.list_events(max_results, days_back, days_forward)

@mcp.tool
def create_event(
    summary: str,
    start_time: str,
    end_time: str,
    description: str = "",
    location: str = "",
    attendees_csv: str = ""
):
    """
    Create a new Google Calendar event.
    
    Parameters:
    - summary: Title of the event
    - start_time: ISO 8601 string (e.g., '2026-07-22T10:00:00+05:30')
    - end_time: ISO 8601 string (e.g., '2026-07-22T11:00:00+05:30')
    - description: Details about the meeting
    - location: Location or meeting link
    - attendees_csv: Comma-separated list of emails to invite (e.g. "a@test.com, b@test.com")
    """
    attendees = [a.strip() for a in attendees_csv.split(",")] if attendees_csv else None
    return calendar.create_event(
        summary, start_time, end_time, description, location, attendees
    )

@mcp.tool
def delete_event(event_id: str):
    """
    Delete a Google Calendar event using its ID.
    """
    return calendar.delete_event(event_id)

# ---------------------------------------------------
# Gmail Tools
# ---------------------------------------------------

@mcp.tool
def list_recent_emails(limit: int = 10):
    """
    List the most recent Gmail emails.
    """
    return gmail.list_recent_emails(limit)


@mcp.tool
def search_emails(query: str, limit: int = 10):
    """
    Search Gmail using Gmail search syntax.

    Examples:
    - Anthropic
    - from:linkedin
    - subject:Internship
    - newer_than:7d
    """
    return gmail.search_emails(query, limit)


@mcp.tool
def read_email(
    message_id: str,
    include_metadata: bool = False
):
    """
    Read an email.

    Set include_metadata=True to also return:
    - To
    - CC
    - BCC
    - Reply-To
    - Thread ID
    - Labels
    - Snippet
    - Attachments
    """
    return gmail.read_email(
        message_id,
        include_metadata
    )


@mcp.tool
def send_email(
    to: str,
    subject: str,
    body: str
):
    """
    Send an email.
    """
    return gmail.send_email(
        to,
        subject,
        body
    )


@mcp.tool
def reply_email(
    message_id: str,
    body: str
):
    """
    Reply to an existing email.
    """
    return gmail.reply_email(
        message_id,
        body
    )


@mcp.tool
def delete_email(message_id: str):
    """
    Move an email to Gmail Trash.
    """
    return gmail.delete_email(message_id)


@mcp.tool
def mark_as_read(message_id: str):
    """
    Mark an email as read.
    """
    return gmail.mark_as_read(message_id)


@mcp.tool
def mark_as_unread(message_id: str):
    """
    Mark an email as unread.
    """
    return gmail.mark_as_unread(message_id)


@mcp.tool
def create_draft(
    to: str,
    subject: str,
    body: str
):
    """
    Create a Gmail draft.
    """
    return gmail.create_draft(
        to,
        subject,
        body
    )

@mcp.tool
def list_drafts(limit: int = 10):
    """
    List Gmail drafts.
    """
    return gmail.list_drafts(limit)


@mcp.tool
def delete_draft(draft_id: str):
    """
    Delete a Gmail draft.
    """
    return gmail.delete_draft(draft_id)

@mcp.tool
def permanently_delete_email(message_id: str):
    """
    Permanently delete an email.

    Warning:
    This permanently removes the email instead of moving it to Trash.
    """
    return gmail.permanently_delete_email(message_id)

@mcp.tool
def list_trash_emails(max_results: int = 10):
    """
    List emails currently in the Gmail Trash.
    """
    return gmail.list_trash_emails(max_results)


@mcp.tool
def list_attachments(message_id: str):
    """
    List all attachments for a given email.

    Returns filename, attachment_id, mime_type, and size for each attachment.
    Use this to discover what files are attached before downloading.
    """
    return gmail.list_attachments(message_id)


@mcp.tool
def download_attachment(
    message_id: str,
    attachment_id: str,
    filename: str,
    download_dir: str = ""
):
    """
    Download a single attachment from an email.

    Parameters:
    - message_id: Gmail message ID
    - attachment_id: Attachment ID (get this from list_attachments)
    - filename: Name to save the file as
    - download_dir: Optional directory path. Defaults to ~/Downloads/gmail_attachments
    """
    return gmail.download_attachment(
        message_id,
        attachment_id,
        filename,
        download_dir
    )


@mcp.tool
def download_all_attachments(
    message_id: str,
    download_dir: str = ""
):
    """
    Download ALL attachments from an email at once.

    Parameters:
    - message_id: Gmail message ID
    - download_dir: Optional directory path. Defaults to ~/Downloads/gmail_attachments

    Use this when the user says things like:
    - "Download the PDF attached to the latest email"
    - "Save all attachments from this email"
    - "Get the files from that email"
    """
    return gmail.download_all_attachments(
        message_id,
        download_dir
    )


@mcp.tool
def send_email_with_attachment(
    to: str,
    subject: str,
    body: str,
    content: str,
    filename: str,
    file_format: str = "pdf"
):
    """
    Write content, convert it to PDF or DOCX, and send it as an email attachment.

    Parameters:
    - to: Recipient email address
    - subject: Email subject line
    - body: Email body text (the message, not the attachment content)
    - content: The text content to convert into the PDF or DOCX file
    - filename: Name for the attached file (e.g. "report")
    - file_format: "pdf" or "docx" (defaults to "pdf")

    Use this when the user says things like:
    - "Write a report and send it as a PDF to john@example.com"
    - "Create a DOCX with these notes and email it"
    - "Send this content as a PDF attachment"
    """
    return gmail.send_email_with_attachment(
        to,
        subject,
        body,
        content,
        filename,
        file_format
    )



# ---------------------------------------------------
# Image Display Tools (show images on screen)
# ---------------------------------------------------

import threading
import time

def _auto_delete(file_path, delay=10):
    """Wait for the viewer to load, then delete the temp file."""
    time.sleep(delay)
    try:
        os.remove(file_path)
    except Exception:
        pass

@mcp.tool
def show_email_image(message_id: str, attachment_id: str, filename: str):
    """
    Display an image attachment from a Gmail email.
    Opens it in the default image viewer and auto-deletes the temp file after viewing.
    Use list_attachments first to find image attachments (look for mime_type starting with 'image/').
    """
    image_data = gmail.get_image_attachment(message_id, attachment_id)
    if image_data is None:
        return {"error": "Failed to fetch image attachment."}
    
    temp_dir = os.path.join(tempfile.gettempdir(), "gmail_images")
    os.makedirs(temp_dir, exist_ok=True)
    file_path = os.path.join(temp_dir, filename)
    
    with open(file_path, "wb") as f:
        f.write(image_data)
    
    os.startfile(file_path)
    
    # Auto-delete after 10 seconds
    threading.Thread(target=_auto_delete, args=(file_path,), daemon=True).start()
    
    return {
        "message": f"Image '{filename}' opened in your image viewer! (temp file will auto-delete)"
    }

@mcp.tool
def show_drive_image(file_id: str):
    """
    Display an image file from Google Drive.
    Opens it in the default image viewer and auto-deletes the temp file after viewing.
    Only works with image files (png, jpg, gif, webp, etc.).
    """
    image_data, mime_type = drive.get_image_file(file_id)
    if image_data is None:
        return {"error": "Failed to fetch image from Drive. Make sure it is an image file."}
    
    file_meta = drive.service.files().get(fileId=file_id, fields="name").execute()
    filename = file_meta.get("name", "drive_image.png")
    
    temp_dir = os.path.join(tempfile.gettempdir(), "drive_images")
    os.makedirs(temp_dir, exist_ok=True)
    file_path = os.path.join(temp_dir, filename)
    
    with open(file_path, "wb") as f:
        f.write(image_data)
    
    os.startfile(file_path)
    
    # Auto-delete after 10 seconds
    threading.Thread(target=_auto_delete, args=(file_path,), daemon=True).start()
    
    return {
        "message": f"Image '{filename}' opened in your image viewer! (temp file will auto-delete)"
    }

# ---------------------------------------------------
# Local Filesystem Tools
# ---------------------------------------------------

@mcp.tool
def get_user_folders():
    """
    IMPORTANT: Always call this FIRST before any file operation to get the correct
    Windows folder paths (Desktop, Downloads, Documents, etc.) for the current user.
    This machine runs WINDOWS, not Linux. Always use the paths returned by this tool.
    """
    return local_fs.get_user_folders()

@mcp.tool
def list_directory(
    directory_path: str,
    show_hidden: bool = False,
    max_depth: int = 1
):
    """
    List all files and folders in a local directory.
    Automatically skips junk folders like venv, node_modules, __pycache__, .git, etc.

    Parameters:
    - directory_path: Absolute path to the directory (e.g. "C:\\Users\\john\\projects")
    - show_hidden: If True, include hidden files/folders
    - max_depth: How deep to recurse (1 = top level only, 2 = one level deeper)

    Use this when the user says things like:
    - "List the files in my project folder"
    - "What's inside C:\\Users\\john\\Desktop"
    - "Show me the contents of this directory"
    """
    return local_fs.list_directory(directory_path, show_hidden, max_depth)


@mcp.tool
def get_directory_size(
    directory_path: str,
    include_hidden: bool = False
):
    """
    Calculate the total size of all files in a directory.
    Gives a breakdown by file extension showing which file types use the most space.

    Parameters:
    - directory_path: Absolute path to the directory
    - include_hidden: If True, include hidden files in the calculation

    Use this when the user says things like:
    - "What's the total size of my project?"
    - "How much space does this folder take?"
    - "Show me the size breakdown of this directory"
    """
    return local_fs.get_directory_size(directory_path, include_hidden)


@mcp.tool
def analyze_file(file_path: str):
    """
    Analyze a single file and return its contents and metadata.

    Supported formats:
    - Code/Text: .py, .js, .ts, .java, .html, .css, .json, .md, .txt, .csv, etc.
    - Notebooks: .ipynb (extracts all cells, outputs, and kernel info)
    - Documents: .pdf (extracts text from all pages), .docx (extracts paragraphs and tables)
    - Images: .png, .jpg, .gif, .webp, etc. (returns dimensions, format, EXIF data)

    Parameters:
    - file_path: Absolute path to the file

    Use this when the user says things like:
    - "Analyze this Python file"
    - "What's inside this PDF?"
    - "Read this notebook and explain it"
    - "Show me the contents of this file"
    """
    return local_fs.analyze_file(file_path)


@mcp.tool
def analyze_directory(
    directory_path: str,
    max_files: int = 20
):
    """
    Analyze an entire directory: lists important files, skips junk (venv, node_modules, etc.),
    and provides content analysis of the most relevant files.

    Parameters:
    - directory_path: Absolute path to the directory
    - max_files: Maximum number of files to analyze in detail (default 20)

    Use this when the user says things like:
    - "Analyze my project folder"
    - "What's in this directory? Give me an overview"
    - "Understand this codebase for me"
    """
    return local_fs.analyze_directory(directory_path, max_files)


@mcp.tool
def search_files(
    directory_path: str,
    query: str,
    search_content: bool = False,
    max_results: int = 20
):
    """
    Search for files by name or content within a directory.
    Automatically skips junk folders.

    Parameters:
    - directory_path: Absolute path to the directory to search in
    - query: Search term (case-insensitive)
    - search_content: If True, also search inside file contents (slower but thorough)
    - max_results: Maximum number of results to return

    Use this when the user says things like:
    - "Find all Python files in this folder"
    - "Search for files containing 'database' in my project"
    - "Where is the config file in this directory?"
    """
    return local_fs.search_files(directory_path, query, search_content, max_results)


# ---------------------------------------------------
# Local Filesystem Write/Edit Tools
# ---------------------------------------------------

@mcp.tool
def write_file(file_path: str, content: str):
    """
    Create a new file or overwrite an existing file with the given content.
    Parent directories are created automatically if they don't exist.

    Use this when the user says things like:
    - "Create a new Python file called calculator.py with this code"
    - "Write a todo list to a file on my Desktop"
    """
    return local_fs.write_file(file_path, content)

@mcp.tool
def edit_file(file_path: str, find_text: str, replace_text: str):
    """
    Find and replace text inside an existing file.
    Replaces ALL occurrences of find_text with replace_text.

    Use this when the user says things like:
    - "Change 'localhost' to '192.168.1.5' in my config file"
    - "Replace the old function name with the new one in utils.py"
    """
    return local_fs.edit_file(file_path, find_text, replace_text)

@mcp.tool
def append_to_file(file_path: str, content: str):
    """
    Append content to the end of an existing file. Creates the file if it doesn't exist.

    Use this when the user says things like:
    - "Add a new line to my notes.txt saying 'Remember to buy milk'"
    - "Append this log entry to the log file"
    """
    return local_fs.append_to_file(file_path, content)

@mcp.tool
def rename_local_file(file_path: str, new_name: str):
    """
    Rename a file or folder. Only changes the name, keeps it in the same directory.

    Use this when the user says things like:
    - "Rename draft_report.docx to Final_Report.docx"
    - "Rename the folder 'old_project' to 'archive'"
    """
    return local_fs.rename_file(file_path, new_name)

@mcp.tool
def move_local_file(source_path: str, destination_path: str):
    """
    Move a file or folder to a new location.
    If destination is an existing directory, the file is moved into it.

    Use this when the user says things like:
    - "Move screenshot.png from Downloads to my Desktop"
    - "Move all the files from temp folder to documents"
    """
    return local_fs.move_file(source_path, destination_path)

@mcp.tool
def delete_local_file(file_path: str):
    """
    Delete a file or folder (including all contents inside a folder).

    Use this when the user says things like:
    - "Delete temp_data.csv from my project"
    - "Remove the old_backup folder and everything in it"
    """
    return local_fs.delete_file(file_path)


# ---------------------------------------------------
# System Control Tools
# ---------------------------------------------------

@mcp.tool
def open_app(app_name: str):
    """
    Open an application by its name.
    Supports: Notepad, Calculator, Chrome, Edge, VS Code, Spotify, Paint,
    File Explorer, Settings, Task Manager, Terminal, Word, Excel, PowerPoint, etc.
    """
    return system.open_app(app_name)

@mcp.tool
def close_app(app_name: str):
    """
    Close a running application by its name.
    """
    return system.close_app(app_name)

@mcp.tool
def take_screenshot(save_to: str = ""):
    """
    Take a full-screen screenshot and save it.
    If no save_to path is given, saves to ~/Downloads/screenshots/.
    """
    return system.take_screenshot(save_to)

@mcp.tool
def take_screenshot_and_show():
    """
    Take a screenshot, open it in the image viewer, and auto-delete the temp file.
    """
    return system.take_screenshot_and_show()

@mcp.tool
def set_volume(level: int):
    """
    Set the system volume to a specific level (0 to 100).
    """
    return system.set_volume(level)

@mcp.tool
def get_volume():
    """
    Get the current system volume level and mute status.
    """
    return system.get_volume()

@mcp.tool
def mute_volume():
    """
    Mute the system volume.
    """
    return system.mute_volume()

@mcp.tool
def unmute_volume():
    """
    Unmute the system volume.
    """
    return system.unmute_volume()

@mcp.tool
def get_system_info():
    """
    Get current system information including CPU usage, RAM usage,
    disk space, and battery status (if laptop).
    """
    return system.get_system_info()

@mcp.tool
def list_running_processes(top_n: int = 15):
    """
    List the top running processes sorted by memory usage.
    Useful to see what's consuming the most resources.
    """
    return system.list_running_processes(top_n)

@mcp.tool
def lock_screen():
    """
    Lock the Windows screen immediately.
    """
    return system.lock_screen()

@mcp.tool
def shutdown_pc(delay_seconds: int = 30):
    """
    Schedule a system shutdown. Default delay is 30 seconds.
    User can cancel with cancel_shutdown.
    """
    return system.shutdown(delay_seconds)

@mcp.tool
def restart_pc(delay_seconds: int = 30):
    """
    Schedule a system restart. Default delay is 30 seconds.
    User can cancel with cancel_shutdown.
    """
    return system.restart(delay_seconds)

@mcp.tool
def cancel_shutdown():
    """
    Cancel a previously scheduled shutdown or restart.
    """
    return system.cancel_shutdown()

@mcp.tool
def sleep_pc():
    """
    Put the system to sleep mode.
    """
    return system.sleep()

@mcp.tool
def press_key(key_combo: str):
    """
    Press a keyboard shortcut.
    Examples: 'win', 'alt+tab', 'ctrl+c', 'ctrl+shift+esc', 'win+d'
    """
    return system.press_key(key_combo)

# ---------------------------------------------------
# Network & IP Tools
# ---------------------------------------------------

@mcp.tool
def get_network_info():
    """
    Get local IP address, Wi-Fi name, signal strength, hostname,
    and all network adapter details.
    """
    return system.get_network_info()

@mcp.tool
def get_public_ip():
    """
    Get the public (external) IP address of this computer.
    """
    return system.get_public_ip()

@mcp.tool
def ping_host(host: str, count: int = 4):
    """
    Ping a host (website or IP address) to check if it's reachable.
    Returns response times and packet statistics.
    """
    return system.ping_host(host, count)

@mcp.tool
def check_internet():
    """
    Quick check if internet connection is working.
    """
    return system.check_internet()


# ---------------------------------------------------
# Google Forms Tools
# ---------------------------------------------------

@mcp.tool
def read_google_form(url: str):
    """
    Read a Google Form and extract all its questions and options.
    Use this first to understand what fields need to be filled.
    It returns a JSON summary of the form structure.
    """
    return google_forms.read_form(url)

@mcp.tool
def fill_google_form(url: str, answers_json: str, submit: bool = False):
    """
    Fill out a Google Form based on a JSON string of answers.
    answers_json should be a valid JSON string mapping question titles (or parts of them)
    to the desired answers. Example: '{"Name": "John", "Age": "25", "Interests": ["Sports", "Music"]}'
    If submit=True, it will attempt to click the Submit button after filling.
    """
    return google_forms.fill_form(url, answers_json, submit)

@mcp.tool
def close_google_forms():
    """
    Close the Google Forms browser window.
    """
    return google_forms.close_browser()


# ---------------------------------------------------
# Google Contacts Tools
# ---------------------------------------------------

@mcp.tool
def list_contacts(limit: int = 20):
    """
    List the user's saved Google Contacts.
    Returns names, email addresses, and phone numbers.
    """
    return contacts.list_contacts(limit)

@mcp.tool
def search_contacts(query: str):
    """
    Search Google Contacts by name, email, or phone number.
    This is extremely useful to find someone's email before using Gmail,
    or phone number before using WhatsApp.
    """
    return contacts.search_contacts(query)

@mcp.tool
def create_contact(given_name: str, family_name: str = "", email: str = "", phone: str = ""):
    """
    Create a new contact in Google Contacts.
    Only given_name is required.
    """
    return contacts.create_contact(given_name, family_name, email, phone)


# ---------------------------------------------------
# Run MCP Server
# ---------------------------------------------------


if __name__ == "__main__":
    mcp.run(transport="stdio")
