#!/usr/bin/env python3
"""
YOUTUBE UPLOAD AUTOMATION
Uses YouTube Data API v3 to upload videos programmatically
Requires: google-auth, google-api-python-client
"""

import os
import sys
import json
import pickle
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# OAuth2 scopes for YouTube upload
SCOPES = ['https://www.googleapis.com/auth/youtube.upload']
TOKEN_FILE = 'youtube_token.pickle'
CLIENT_SECRETS = 'client_secrets.json'

def get_authenticated_service():
    """Authenticate and return YouTube API service"""
    
    creds = None
    
    # Load existing credentials
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, 'rb') as token:
            creds = pickle.load(token)
    
    # Refresh or get new credentials
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CLIENT_SECRETS):
                print(f"❌ {CLIENT_SECRETS} not found!")
                print("\n📋 Setup Instructions:")
                print("1. Go to: https://console.cloud.google.com")
                print("2. Create project → Enable YouTube Data API v3")
                print("3. Create OAuth2 credentials")
                print("4. Download as client_secrets.json")
                print("5. Place in this directory")
                sys.exit(1)
            
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS, SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Save credentials
        with open(TOKEN_FILE, 'wb') as token:
            pickle.dump(creds, token)
    
    return build('youtube', 'v3', credentials=creds)

def upload_video(video_path, manifest_path, thumbnail_path=None):
    """Upload video to YouTube with metadata from manifest"""
    
    print("🎬 YOUTUBE UPLOAD AUTOMATION\n")
    
    # Load manifest
    with open(manifest_path) as f:
        manifest = json.load(f)
    
    title = manifest.get('title', 'Storybook Adventure')
    author = manifest.get('author', '[A]iCan Read')
    language = manifest.get('language', 'en')
    
    print(f"Title: {title}")
    print(f"Author: {author}")
    print(f"Language: {language}")
    
    # Prepare metadata
    body = {
        'snippet': {
            'title': f"{title} | Bedtime Story for Kids",
            'description': f"""Join the adventure in "{title}"! 🌟

A charming children's storybook with beautiful illustrations and narration.

Created by {author} - Transforming storybooks into engaging video content.

📚 Perfect for:
• Bedtime stories
• English learning
• Educational entertainment
• Family-friendly viewing

Subscribe for more magical adventures!

#Storybook #BedtimeStory #KidsContent #Educational

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{author} - Making reading accessible through video
""",
            'tags': [
                'storybook', 'bedtime story', 'kids', 'children', 
                'educational', 'learning', 'read aloud', 'storytime',
                'family friendly', 'bedtime', 'kids content'
            ],
            'categoryId': '27',  # Education
            'defaultLanguage': language,
            'defaultAudioLanguage': language
        },
        'status': {
            'privacyStatus': 'private',  # Start as private for testing
            'selfDeclaredMadeForKids': True,  # COPPA compliance
            'embeddable': True,
            'publicStatsViewable': True
        }
    }
    
    # Upload video
    print("\n📤 Uploading to YouTube...")
    
    youtube = get_authenticated_service()
    
    media = MediaFileUpload(
        video_path,
        chunksize=1024*1024,  # 1MB chunks
        resumable=True
    )
    
    request = youtube.videos().insert(
        part='snippet,status',
        body=body,
        media_body=media
    )
    
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            progress = int(status.progress() * 100)
            print(f"\r📊 Upload progress: {progress}%", end='', flush=True)
    
    print("\n✅ Upload complete!")
    
    video_id = response['id']
    video_url = f"https://www.youtube.com/watch?v={video_id}"
    
    # Upload thumbnail if provided
    if thumbnail_path and os.path.exists(thumbnail_path):
        print(f"\n🎨 Uploading thumbnail...")
        youtube.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(thumbnail_path)
        ).execute()
        print("✅ Thumbnail uploaded")
    
    print(f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print(f"✅ VIDEO PUBLISHED")
    print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print(f"\n📺 Video ID: {video_id}")
    print(f"🔗 URL: {video_url}")
    print(f"\n⚠️  Status: PRIVATE (change in YouTube Studio)")
    print(f"\n🎯 Next: Add captions.srt in YouTube Studio")
    print()
    
    return video_id, video_url

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: python3 upload-to-youtube.py <video.mp4> <manifest.json> [thumbnail.jpg]")
        print("\nFirst-time setup:")
        print("1. pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client Pillow")
        print("2. Get client_secrets.json from Google Cloud Console")
        print("3. Run this script (will open browser for OAuth)")
        sys.exit(1)
    
    video = Path(sys.argv[1])
    manifest = Path(sys.argv[2])
    thumbnail = Path(sys.argv[3]) if len(sys.argv) > 3 else None
    
    if not video.exists():
        print(f"❌ Video not found: {video}")
        sys.exit(1)
    
    upload_video(video, manifest, thumbnail)

