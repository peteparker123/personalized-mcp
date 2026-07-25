import webbrowser
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://mail.google.com/",
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/contacts",
    "https://www.googleapis.com/auth/contacts.other.readonly"
]

class YouTubeConnector:
    def __init__(self):
        self.service = self.authenticate()

    def authenticate(self):
        """Authenticate with Google YouTube API."""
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

        return build("youtube", "v3", credentials=creds)

    def search_youtube(self, query: str, max_results: int = 5):
        """Search YouTube for videos."""
        try:
            request = self.service.search().list(
                part="snippet",
                q=query,
                type="video",
                maxResults=max_results
            )
            response = request.execute()
            
            videos = []
            for item in response.get("items", []):
                videos.append({
                    "title": item["snippet"]["title"],
                    "description": item["snippet"]["description"],
                    "channel": item["snippet"]["channelTitle"],
                    "video_id": item["id"]["videoId"],
                    "link": f"https://www.youtube.com/watch?v={item['id']['videoId']}"
                })
                
            return videos if videos else {"message": "No videos found."}
        except Exception as e:
            return {"error": f"Failed to search YouTube: {str(e)}"}

    def get_video_details(self, video_id: str):
        """Get detailed statistics and info about a YouTube video."""
        try:
            request = self.service.videos().list(
                part="snippet,statistics",
                id=video_id
            )
            response = request.execute()
            
            items = response.get("items", [])
            if not items:
                return {"error": "Video not found."}
                
            item = items[0]
            return {
                "title": item["snippet"]["title"],
                "channel": item["snippet"]["channelTitle"],
                "views": item["statistics"].get("viewCount", "0"),
                "likes": item["statistics"].get("likeCount", "0"),
                "comments": item["statistics"].get("commentCount", "0"),
                "published_at": item["snippet"]["publishedAt"],
                "description": item["snippet"]["description"][:500] + "..." # truncate for brevity
            }
        except Exception as e:
            return {"error": f"Failed to get video details: {str(e)}"}

    def get_my_subscriptions(self, max_results: int = 20):
        """Get the channels the user is subscribed to."""
        try:
            request = self.service.subscriptions().list(
                part="snippet",
                mine=True,
                maxResults=max_results
            )
            response = request.execute()
            
            subs = []
            for item in response.get("items", []):
                subs.append({
                    "subscription_id": item["id"],
                    "channel_title": item["snippet"]["title"],
                    "description": item["snippet"]["description"],
                    "channel_id": item["snippet"]["resourceId"]["channelId"]
                })
                
            return subs if subs else {"message": "No subscriptions found."}
        except Exception as e:
            return {"error": f"Failed to list subscriptions: {str(e)}"}

    def get_my_liked_videos(self, max_results: int = 10):
        """Get the user's liked videos."""
        try:
            request = self.service.videos().list(
                part="snippet,statistics",
                myRating="like",
                maxResults=max_results
            )
            response = request.execute()
            
            liked = []
            for item in response.get("items", []):
                liked.append({
                    "title": item["snippet"]["title"],
                    "channel": item["snippet"]["channelTitle"],
                    "views": item["statistics"].get("viewCount", "0"),
                    "likes": item["statistics"].get("likeCount", "0"),
                    "link": f"https://www.youtube.com/watch?v={item['id']}"
                })
                
            return liked if liked else {"message": "No liked videos found."}
        except Exception as e:
            return {"error": f"Failed to list liked videos: {str(e)}"}

    def comment_on_video(self, video_id: str, comment_text: str):
        """Post a top-level comment on a YouTube video."""
        try:
            request = self.service.commentThreads().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": video_id,
                        "topLevelComment": {
                            "snippet": {
                                "textOriginal": comment_text
                            }
                        }
                    }
                }
            )
            response = request.execute()
            return {"message": "Comment posted successfully!", "comment_id": response["id"]}
        except Exception as e:
            return {"error": f"Failed to post comment: {str(e)}"}

    def delete_comment(self, comment_id: str):
        """Delete a YouTube comment."""
        try:
            self.service.comments().delete(id=comment_id).execute()
            return {"message": "Successfully deleted comment."}
        except Exception as e:
            return {"error": f"Failed to delete comment: {str(e)}"}

    def rate_video(self, video_id: str, rating: str):
        """Rate a YouTube video (rating can be 'like', 'dislike', or 'none')."""
        try:
            self.service.videos().rate(id=video_id, rating=rating).execute()
            return {"message": f"Successfully rated video as {rating}."}
        except Exception as e:
            return {"error": f"Failed to rate video: {str(e)}"}

    def subscribe_to_channel(self, channel_id: str):
        """Subscribe to a YouTube channel."""
        try:
            request = self.service.subscriptions().insert(
                part="snippet",
                body={
                    "snippet": {
                        "resourceId": {
                            "kind": "youtube#channel",
                            "channelId": channel_id
                        }
                    }
                }
            )
            response = request.execute()
            return {"message": "Successfully subscribed to channel!", "subscription_id": response["id"]}
        except Exception as e:
            return {"error": f"Failed to subscribe to channel: {str(e)}"}

    def unsubscribe_from_channel(self, subscription_id: str):
        """Unsubscribe from a YouTube channel using the subscription_id."""
        try:
            self.service.subscriptions().delete(id=subscription_id).execute()
            return {"message": "Successfully unsubscribed from channel."}
        except Exception as e:
            return {"error": f"Failed to unsubscribe: {str(e)}"}

    def open_video(self, video_id: str):
        """Open a YouTube video directly in the user's default web browser."""
        try:
            url = f"https://www.youtube.com/watch?v={video_id}"
            webbrowser.open(url)
            return {"message": f"Opened video in your browser: {url}"}
        except Exception as e:
            return {"error": f"Failed to open video: {str(e)}"}
