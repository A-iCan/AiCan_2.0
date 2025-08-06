#!/usr/bin/env python3
"""
Open the karaoke web interface directly
"""
import webbrowser
import time

print("🎵 Opening Vietnamese Karaoke Web Interface...")
print("=" * 50)

# Check if server is running
import requests
try:
    response = requests.get("http://localhost:3000/health", timeout=2)
    if response.status_code == 200:
        print("✅ Karaoke server is running!")
        print("\n🌐 Opening in your browser...")
        webbrowser.open("http://localhost:3000/enhanced")
        
        print("\n📋 INSTRUCTIONS:")
        print("1. Enter a Vietnamese YouTube URL")
        print("2. Click 'Create Professional Karaoke'")
        print("3. Wait for processing to complete")
        print("4. Download buttons will appear")
        print("\n💡 TIP: The downloads are demo files.")
        print("   For real video processing, install:")
        print("   brew install yt-dlp ffmpeg")
    else:
        print("⚠️ Server not responding properly")
except:
    print("❌ Karaoke server is not running!")
    print("\n🔧 To start the server:")
    print("   python3 /Users/nguythe/AiCan_2.0/stable_karaoke_server.py")

print("\n" + "=" * 50)