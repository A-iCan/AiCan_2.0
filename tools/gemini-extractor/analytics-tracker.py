#!/usr/bin/env python3
"""
YOUTUBE ANALYTICS TRACKER
Monitors channel growth toward monetization threshold
"""

import json
import pickle
from datetime import datetime, timedelta
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

def track_monetization_progress(channel_id=None):
    """Track progress toward YPP requirements"""
    
    print("📊 YOUTUBE MONETIZATION TRACKER\n")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
    
    # Load credentials
    with open('youtube_token.pickle', 'rb') as token:
        creds = pickle.load(token)
    
    youtube = build('youtube', 'v3', credentials=creds)
    
    # Get channel info
    if not channel_id:
        request = youtube.channels().list(
            part='snippet,statistics,contentDetails',
            mine=True
        )
        response = request.execute()
        channel = response['items'][0]
    else:
        request = youtube.channels().list(
            part='snippet,statistics,contentDetails',
            id=channel_id
        )
        response = request.execute()
        channel = response['items'][0]
    
    channel_id = channel['id']
    channel_title = channel['snippet']['title']
    stats = channel['statistics']
    
    # Current metrics
    subscribers = int(stats.get('subscriberCount', 0))
    views = int(stats.get('viewCount', 0))
    videos = int(stats.get('videoCount', 0))
    
    # Get watch hours (requires Analytics API - approximation here)
    # Real implementation would use YouTube Analytics API
    avg_duration = 1  # Assume 1 minute average
    watch_hours_approx = (views * avg_duration) / 60
    
    print(f"📺 Channel: {channel_title}")
    print(f"🆔 ID: {channel_id}\n")
    
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("CURRENT METRICS")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
    
    print(f"👥 Subscribers: {subscribers:,} / 1,000")
    sub_progress = min(100, (subscribers / 1000) * 100)
    print(f"   Progress: {sub_progress:.1f}% {'✅' if subscribers >= 1000 else '⏳'}")
    print(f"   Needed: {max(0, 1000 - subscribers):,}\n")
    
    print(f"⏱️  Watch Hours: ~{watch_hours_approx:,.0f} / 4,000 (approximation)")
    hour_progress = min(100, (watch_hours_approx / 4000) * 100)
    print(f"   Progress: {hour_progress:.1f}% {'✅' if watch_hours_approx >= 4000 else '⏳'}")
    print(f"   Needed: ~{max(0, 4000 - watch_hours_approx):,.0f}\n")
    
    print(f"📹 Videos: {videos:,}")
    print(f"👀 Total Views: {views:,}\n")
    
    # Monetization eligibility
    eligible = subscribers >= 1000 and watch_hours_approx >= 4000
    
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("MONETIZATION STATUS")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")
    
    if eligible:
        print("✅ ELIGIBLE FOR YOUTUBE PARTNER PROGRAM!")
        print("\n🎯 Next Step: Apply at https://studio.youtube.com/monetization")
    else:
        print("⏳ NOT YET ELIGIBLE\n")
        
        # Projections
        if videos > 0:
            avg_views_per_video = views / videos
            avg_subs_per_100_views = (subscribers / views) * 100 if views > 0 else 1
            
            # Calculate videos needed
            views_needed_for_subs = max(0, (1000 - subscribers) / avg_subs_per_100_views * 100)
            views_needed_for_hours = max(0, (4000 - watch_hours_approx) * 60 / avg_duration)
            views_needed = max(views_needed_for_subs, views_needed_for_hours)
            videos_needed = int(views_needed / avg_views_per_video) if avg_views_per_video > 0 else 100
            
            print("📈 PROJECTIONS:")
            print(f"   Avg views per video: {avg_views_per_video:.0f}")
            print(f"   Videos needed: ~{videos_needed}")
            print(f"   Est. views needed: ~{views_needed:,.0f}")
            
            # Timeline
            upload_rate = 7  # Assume 7 videos/week
            weeks_needed = videos_needed / upload_rate
            months_needed = weeks_needed / 4.33
            
            print(f"\n⏱️  TIMELINE (at 7 videos/week):")
            print(f"   Weeks: ~{weeks_needed:.0f}")
            print(f"   Months: ~{months_needed:.1f}")
    
    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")

if __name__ == '__main__':
    track_monetization_progress()

