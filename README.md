# Unified Windows MCP Server 🚀

This is a powerful, unified Model Context Protocol (MCP) server for Claude Desktop on Windows. It connects Claude to your Google Workspace, local system, and web applications, acting as a deeply personalized AI assistant.

## Features Included:
- 📧 **Gmail:** Search, read, draft, send emails, and process attachments.
- 📅 **Google Calendar:** View schedule, create, and delete events.
- ☁️ **Google Drive:** List, upload, download, and analyze files.
- 👤 **Google Contacts:** Search and create contacts.
- 📝 **Google Forms:** Automatically read and fill out forms.
- 📺 **YouTube:** Search, play videos in browser, like, comment, and list subscriptions.
- 💬 **WhatsApp Web:** Send messages, read chats, and check for unread messages.
- 💻 **System Control:** Open apps, control volume, lock screen, type text, and press shortcuts.
- 📂 **Local Filesystem:** Read, write, rename, move, delete, search files, and analyze docs/images.
- 🌐 **Network:** Check IP, Wi-Fi status, and internet connectivity.

## 🛠️ Prerequisites
1. **Windows OS** (macOS/Linux not fully supported due to Windows-specific system controls).
2. **Python 3.10+** installed.
3. A **Google Cloud Console** account (to generate OAuth credentials).

## 🚀 Setup Instructions

### Step 1: Install Dependencies
Run the included installation script to set up a virtual environment and install all packages:
```cmd
install.bat
```
*(Alternatively, you can manually run `pip install -r requirements.txt`)*

### Step 2: Get Google Credentials
1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project.
3. Go to **APIs & Services > Library** and enable the following APIs:
   - Gmail API
   - Google Calendar API
   - Google Drive API
   - YouTube Data API v3
   - Google People API (Contacts)
4. Go to **APIs & Services > Credentials**.
5. Click **Create Credentials > OAuth client ID**.
6. Select **Desktop App** as the application type.
7. Download the JSON file, rename it to `credentials.json`, and place it in this project folder.

### Step 3: Connect to Claude Desktop
Open your Claude Desktop config file. On Windows, this is located at:
`%APPDATA%\Claude\claude_desktop_config.json`

Add the following configuration, **making sure to replace `C:\\path\\to\\unified-mcp` with the actual path to where you saved this project**:

```json
{
  "mcpServers": {
    "unified-assistant": {
      "command": "C:\\path\\to\\unified-mcp\\myvenv\\Scripts\\python.exe",
      "args": [
        "C:\\path\\to\\unified-mcp\\server.py"
      ]
    }
  }
}
```

### Step 4: First Run & Authentication
1. Restart Claude Desktop.
2. Ask Claude to do something (e.g., *"Show my latest emails"*).
3. A browser window will open asking you to log into Google. 
4. **IMPORTANT:** Make sure you check **ALL** the permission boxes to grant access to Drive, Gmail, Calendar, Contacts, etc.
5. Once complete, you can close the browser. A `token.json` file will be generated locally.

## 🔒 Security Note
**Never** commit your `credentials.json`, `token.json`, or `whatsapp_profile/` folder to GitHub. The included `.gitignore` handles this automatically for you.
