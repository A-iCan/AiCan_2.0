"""
Client Onboarding Script
Send access details and documentation to new clients
"""
import json
from datetime import datetime
from typing import Dict, List


def generate_welcome_email(client_email: str, client_name: str, portal_url: str = "http://localhost:5000") -> str:
    """
    Generate welcome email content for new client

    Args:
        client_email: Client's email address
        client_name: Client's full name
        portal_url: URL to the client portal

    Returns:
        Email content as string
    """
    message = f"""
Subject: Welcome to Social Media AI - Your Account is Ready! 🚀

Hi {client_name},

Welcome to Social Media AI! Your account is now active and ready to use.

🔗 ACCESS DETAILS
Portal: {portal_url}
Email: {client_email}

✨ FEATURES INCLUDED
✓ Unlimited Facebook posts
✓ Unlimited Instagram captions & stories
✓ Facebook ad copy generation
✓ Multiple tones and styles
✓ Instant generation (2-5 seconds)
✓ Copy-paste ready content
✓ Bulk generation API

🚀 QUICK START GUIDE

1. Open the portal: {portal_url}

2. Choose your platform:
   - 📘 Facebook Post
   - 📸 Instagram Post
   - 💼 Facebook Ad
   - 📱 Instagram Story

3. Enter your topic:
   Example: "Announcing our new product launch"

4. Select tone/style (if applicable)

5. Click "Generate Content"

6. Copy and paste to your social media!

💡 PRO TIPS

- Be specific in your topic description for better results
- Try different tones to match your brand voice
- Use the batch API endpoint for generating multiple posts at once
- Each generation costs only fractions of a cent

📊 API ACCESS (For developers)

POST {portal_url}/generate
{{
    "platform": "facebook",
    "topic": "your topic here",
    "tone": "professional"
}}

POST {portal_url}/batch
{{
    "posts": [
        {{"platform": "facebook", "topic": "topic 1"}},
        {{"platform": "instagram", "topic": "topic 2"}}
    ]
}}

GET {portal_url}/health
Check service status

🆘 SUPPORT

Questions? Issues? Contact us:
Email: support@yourdomain.com
Response time: Within 24 hours

📚 BEST PRACTICES

1. Facebook Posts:
   - Include a hook in the first line
   - Keep it conversational
   - Add a clear call-to-action
   - Try different tones: professional, casual, excited

2. Instagram Captions:
   - Start with an engaging first line
   - Use emojis strategically
   - Hashtags are automatically included
   - Keep it authentic, not salesy

3. Facebook Ads:
   - Specify your target audience clearly
   - Define your goal (conversions, awareness, etc.)
   - Test multiple variations
   - Use action-oriented language

4. Instagram Stories:
   - Keep it punchy (max 3 lines)
   - Make it attention-grabbing
   - Use for time-sensitive content

💰 BILLING

Usage-based pricing: Pay only for what you generate
Current rate: $0.001-0.005 per generation
Monthly invoicing
No minimum commitment

We're excited to have you on board! Start creating amazing social media content today.

Best regards,
The Social Media AI Team

---
This is an automated message. Please do not reply to this email.
For support, contact: support@yourdomain.com
    """
    return message.strip()


def generate_api_documentation(portal_url: str = "http://localhost:5000") -> str:
    """
    Generate API documentation for clients

    Args:
        portal_url: Base URL of the portal

    Returns:
        API documentation as markdown
    """
    docs = f"""
# Social Media AI - API Documentation

## Base URL
```
{portal_url}
```

## Authentication
Currently no authentication required. Will be added in future versions.

## Endpoints

### 1. Generate Single Post

**Endpoint:** `POST /generate`

**Request Body:**
```json
{{
    "platform": "facebook|instagram|facebook_ad|instagram_story",
    "topic": "Your post topic",
    "tone": "professional|casual|excited|informative",  // Optional, for Facebook
    "hashtags": 10,  // Optional, for Instagram (5-20)
    "target_audience": "Description of audience",  // Optional, for Facebook ads
    "goal": "conversions|awareness|engagement"  // Optional, for Facebook ads
}}
```

**Example - Facebook Post:**
```bash
curl -X POST {portal_url}/generate \\
  -H "Content-Type: application/json" \\
  -d '{{
    "platform": "facebook",
    "topic": "Announcing our new AI product",
    "tone": "excited"
  }}'
```

**Example - Instagram Post:**
```bash
curl -X POST {portal_url}/generate \\
  -H "Content-Type: application/json" \\
  -d '{{
    "platform": "instagram",
    "topic": "Behind the scenes at our startup",
    "hashtags": 15
  }}'
```

**Response:**
```json
{{
    "platform": "facebook",
    "content": "Generated post content...",
    "tokens": 150,
    "cost": 0.000125,
    "timestamp": "2024-11-16T10:30:00"
}}
```

### 2. Batch Generation

**Endpoint:** `POST /batch`

**Request Body:**
```json
{{
    "posts": [
        {{
            "platform": "facebook",
            "topic": "Topic 1",
            "tone": "professional"
        }},
        {{
            "platform": "instagram",
            "topic": "Topic 2",
            "hashtags": 10
        }}
    ]
}}
```

**Example:**
```bash
curl -X POST {portal_url}/batch \\
  -H "Content-Type: application/json" \\
  -d '{{
    "posts": [
        {{"platform": "facebook", "topic": "Product launch", "tone": "excited"}},
        {{"platform": "instagram", "topic": "Team celebration", "hashtags": 10}}
    ]
  }}'
```

**Response:**
```json
{{
    "results": [
        {{
            "platform": "facebook",
            "content": "Post 1 content...",
            "tokens": 150,
            "cost": 0.000125
        }},
        {{
            "platform": "instagram",
            "content": "Post 2 content...",
            "tokens": 120,
            "cost": 0.0001
        }}
    ],
    "count": 2
}}
```

### 3. Health Check

**Endpoint:** `GET /health`

**Example:**
```bash
curl {portal_url}/health
```

**Response:**
```json
{{
    "status": "healthy",
    "service": "social-media-agent",
    "version": "1.0.0"
}}
```

## Platform Options

### Facebook Post
- **Required:** `topic`
- **Optional:** `tone` (professional, casual, excited, informative, inspirational, friendly)

### Instagram Post
- **Required:** `topic`
- **Optional:** `hashtags` (number, default: 10)

### Facebook Ad
- **Required:** `topic`
- **Optional:** `target_audience`, `goal` (conversions, awareness, engagement, traffic)

### Instagram Story
- **Required:** `topic`
- **No additional options**

## Error Responses

```json
{{
    "error": "Error description"
}}
```

**Common Error Codes:**
- `400` - Bad Request (missing required fields)
- `500` - Internal Server Error

## Rate Limits
Currently no rate limits. May be added in future versions.

## Best Practices

1. **Be specific in topics:** "Launching our new AI-powered email tool for small businesses" is better than "new product"

2. **Test different tones:** Try multiple tones to find what works best for your brand

3. **Batch requests for efficiency:** Use `/batch` endpoint when generating multiple posts

4. **Handle errors gracefully:** Always check response status and handle errors appropriately

5. **Cache responses:** Generated content doesn't change, so cache it on your end

## Code Examples

### Python
```python
import requests

response = requests.post(
    "{portal_url}/generate",
    json={{
        "platform": "facebook",
        "topic": "New product launch",
        "tone": "excited"
    }}
)

data = response.json()
print(data['content'])
```

### JavaScript
```javascript
fetch('{portal_url}/generate', {{
    method: 'POST',
    headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{
        platform: 'instagram',
        topic: 'Behind the scenes',
        hashtags: 15
    }})
}})
.then(res => res.json())
.then(data => console.log(data.content));
```

### cURL
```bash
curl -X POST {portal_url}/generate \\
  -H "Content-Type: application/json" \\
  -d '{{"platform": "facebook", "topic": "Your topic", "tone": "professional"}}'
```

## Support

For questions or issues:
- Email: support@yourdomain.com
- Response time: Within 24 hours
    """
    return docs.strip()


def onboard_clients(clients: List[Dict], portal_url: str = "http://localhost:5000"):
    """
    Onboard multiple clients

    Args:
        clients: List of client dictionaries with 'email' and 'name' keys
        portal_url: URL to the client portal
    """
    print(f"\n{'='*60}")
    print("CLIENT ONBOARDING - SOCIAL MEDIA AI")
    print(f"{'='*60}\n")

    for i, client in enumerate(clients, 1):
        email = client.get('email', '')
        name = client.get('name', '')

        if not email or not name:
            print(f"⚠️  Skipping client {i}: Missing email or name")
            continue

        print(f"\n📧 Client {i}/{len(clients)}: {name} ({email})")
        print("-" * 60)

        # Generate welcome email
        email_content = generate_welcome_email(email, name, portal_url)

        # Save to file
        filename = f"onboarding_{email.replace('@', '_at_').replace('.', '_')}_{datetime.now().strftime('%Y%m%d')}.txt"

        with open(filename, 'w') as f:
            f.write(email_content)

        print(f"✅ Welcome email generated: {filename}")
        print(f"   Send this to: {email}")

    # Generate API documentation
    print(f"\n{'='*60}")
    print("GENERATING API DOCUMENTATION")
    print(f"{'='*60}\n")

    api_docs = generate_api_documentation(portal_url)
    api_docs_filename = f"api_documentation_{datetime.now().strftime('%Y%m%d')}.md"

    with open(api_docs_filename, 'w') as f:
        f.write(api_docs)

    print(f"✅ API documentation generated: {api_docs_filename}")

    print(f"\n{'='*60}")
    print("ONBOARDING COMPLETE!")
    print(f"{'='*60}\n")
    print(f"📊 Summary:")
    print(f"   - Clients processed: {len(clients)}")
    print(f"   - Welcome emails: {len(clients)}")
    print(f"   - API documentation: 1")
    print(f"\n🚀 Next steps:")
    print(f"   1. Review the generated emails")
    print(f"   2. Send welcome emails to clients")
    print(f"   3. Share API documentation with developers")
    print(f"   4. Ensure portal is running at: {portal_url}\n")


# Example usage
if __name__ == "__main__":
    # Sample clients
    sample_clients = [
        {"email": "client1@example.com", "name": "John Smith"},
        {"email": "client2@example.com", "name": "Jane Doe"},
        {"email": "startup@example.com", "name": "Tech Startup Inc"}
    ]

    # Onboard clients
    # Change portal_url to your actual deployment URL
    onboard_clients(sample_clients, portal_url="http://localhost:5000")

    print("\n💡 To onboard your actual clients:")
    print("   1. Edit the sample_clients list with real client data")
    print("   2. Update portal_url to your deployment URL")
    print("   3. Run: python client_onboard.py")
