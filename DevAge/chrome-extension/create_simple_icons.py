#!/usr/bin/env python3
"""
Create simple extension icons using PIL
"""
from PIL import Image, ImageDraw, ImageFont
import os

def create_icon(size, filename):
    # Create a blue gradient background
    img = Image.new('RGB', (size, size), color='#1a73e8')
    draw = ImageDraw.Draw(img)
    
    # Add a camera/record icon suggestion (simple circle)
    center = size // 2
    radius = size // 3
    draw.ellipse([center-radius, center-radius, center+radius, center+radius], 
                 fill='#ffffff', outline='#1a73e8', width=2)
    
    # Add smaller inner circle (record button)
    inner_radius = radius // 2
    draw.ellipse([center-inner_radius, center-inner_radius, center+inner_radius, center+inner_radius], 
                 fill='#ea4335', outline='#ffffff', width=1)
    
    img.save(filename, 'PNG')
    print(f"✅ Created {filename} ({size}x{size})")

os.chdir('chrome-extension/icons')
create_icon(16, 'icon-16.png')
create_icon(48, 'icon-48.png')
create_icon(128, 'icon-128.png')
print("✅ All extension icons created!")
