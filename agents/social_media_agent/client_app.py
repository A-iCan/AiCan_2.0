"""
Social Media Agent Web Interface - Client Portal
Flask application for clients to generate social media content
"""
from flask import Flask, request, jsonify, render_template_string
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from agents.social_media_agent.fb_ig_agent import SocialMediaAgent

app = Flask(__name__)
app.config['JSON_SORT_KEYS'] = False

# Initialize agent
try:
    agent = SocialMediaAgent()
except ValueError as e:
    print(f"❌ Error initializing agent: {e}")
    print("Please set ANTHROPIC_API_KEY environment variable")
    sys.exit(1)

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Social Media AI - Client Portal</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            max-width: 1000px;
            margin: 0 auto;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }

        .container {
            background: white;
            border-radius: 12px;
            padding: 30px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
        }

        h1 {
            color: #333;
            margin-bottom: 10px;
            font-size: 32px;
        }

        .subtitle {
            color: #666;
            margin-bottom: 30px;
            font-size: 16px;
        }

        .platform-select {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin: 30px 0;
        }

        .platform {
            padding: 20px;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.3s ease;
            text-align: center;
            font-size: 18px;
            background: white;
        }

        .platform:hover {
            border-color: #667eea;
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(102, 126, 234, 0.2);
        }

        .platform.selected {
            border-color: #667eea;
            background: linear-gradient(135deg, #667eea15, #764ba215);
            font-weight: bold;
        }

        .form-group {
            margin-bottom: 20px;
        }

        label {
            display: block;
            margin-bottom: 8px;
            font-weight: 600;
            color: #333;
        }

        textarea {
            width: 100%;
            padding: 12px;
            font-size: 16px;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            font-family: inherit;
            resize: vertical;
            transition: border-color 0.3s ease;
        }

        textarea:focus {
            outline: none;
            border-color: #667eea;
        }

        select {
            width: 100%;
            padding: 12px;
            font-size: 16px;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            background: white;
            cursor: pointer;
            transition: border-color 0.3s ease;
        }

        select:focus {
            outline: none;
            border-color: #667eea;
        }

        button {
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            padding: 14px 40px;
            border: none;
            font-size: 18px;
            font-weight: 600;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.3s ease;
            width: 100%;
        }

        button:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
        }

        button:active {
            transform: translateY(0);
        }

        button:disabled {
            background: #ccc;
            cursor: not-allowed;
            transform: none;
        }

        .result {
            background: linear-gradient(135deg, #f8f9fa, #e9ecef);
            padding: 25px;
            margin: 30px 0;
            border-radius: 8px;
            border-left: 4px solid #667eea;
        }

        .result h3 {
            color: #333;
            margin-bottom: 15px;
            font-size: 20px;
        }

        .result pre {
            white-space: pre-wrap;
            word-wrap: break-word;
            background: white;
            padding: 15px;
            border-radius: 6px;
            line-height: 1.6;
            font-size: 15px;
            margin: 10px 0;
            border: 1px solid #dee2e6;
        }

        .copy-btn {
            background: #28a745;
            padding: 8px 20px;
            margin-top: 10px;
            width: auto;
            font-size: 14px;
        }

        .copy-btn:hover {
            background: #218838;
        }

        .stats {
            display: flex;
            gap: 20px;
            margin-top: 15px;
            font-size: 14px;
            color: #666;
        }

        .stat-item {
            display: flex;
            align-items: center;
            gap: 5px;
        }

        .loading {
            display: none;
            text-align: center;
            padding: 20px;
        }

        .loading.active {
            display: block;
        }

        .spinner {
            border: 3px solid #f3f3f3;
            border-top: 3px solid #667eea;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 0 auto 10px;
        }

        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }

        .error {
            background: #f8d7da;
            color: #721c24;
            padding: 15px;
            border-radius: 8px;
            border-left: 4px solid #f5c6cb;
            margin: 20px 0;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 Social Media AI Generator</h1>
        <p class="subtitle">Create engaging content for Facebook & Instagram in seconds</p>

        <div class="platform-select">
            <div class="platform selected" onclick="selectPlatform('facebook', this)">
                📘 Facebook Post
            </div>
            <div class="platform" onclick="selectPlatform('instagram', this)">
                📸 Instagram Post
            </div>
            <div class="platform" onclick="selectPlatform('facebook_ad', this)">
                💼 Facebook Ad
            </div>
            <div class="platform" onclick="selectPlatform('instagram_story', this)">
                📱 Instagram Story
            </div>
        </div>

        <div class="form-group">
            <label for="topic">What do you want to post about?</label>
            <textarea id="topic" rows="4" placeholder="Example: Announcing our new product launch, sharing customer success story, promoting weekend sale..."></textarea>
        </div>

        <div id="options">
            <div class="form-group" id="tone-group">
                <label for="tone">Tone:</label>
                <select id="tone">
                    <option value="professional">Professional</option>
                    <option value="casual">Casual</option>
                    <option value="excited">Excited</option>
                    <option value="informative">Informative</option>
                    <option value="inspirational">Inspirational</option>
                    <option value="friendly">Friendly</option>
                </select>
            </div>

            <div class="form-group" id="hashtag-group" style="display: none;">
                <label for="hashtags">Number of hashtags:</label>
                <select id="hashtags">
                    <option value="5">5 hashtags</option>
                    <option value="10" selected>10 hashtags</option>
                    <option value="15">15 hashtags</option>
                    <option value="20">20 hashtags</option>
                </select>
            </div>

            <div class="form-group" id="audience-group" style="display: none;">
                <label for="audience">Target Audience:</label>
                <textarea id="audience" rows="2" placeholder="Example: Small business owners aged 30-50, entrepreneurs, marketing professionals..."></textarea>
            </div>

            <div class="form-group" id="goal-group" style="display: none;">
                <label for="goal">Ad Goal:</label>
                <select id="goal">
                    <option value="conversions">Conversions</option>
                    <option value="awareness">Awareness</option>
                    <option value="engagement">Engagement</option>
                    <option value="traffic">Traffic</option>
                </select>
            </div>
        </div>

        <button onclick="generate()" id="generateBtn">Generate Content</button>

        <div class="loading" id="loading">
            <div class="spinner"></div>
            <p>Generating your content...</p>
        </div>

        <div id="result"></div>
    </div>

    <script>
        let platform = 'facebook';

        function selectPlatform(p, element) {
            platform = p;
            document.querySelectorAll('.platform').forEach(el => el.classList.remove('selected'));
            element.classList.add('selected');

            // Show/hide relevant options
            document.getElementById('tone-group').style.display = (p === 'facebook' || p === 'facebook_ad') ? 'block' : 'none';
            document.getElementById('hashtag-group').style.display = (p === 'instagram') ? 'block' : 'none';
            document.getElementById('audience-group').style.display = (p === 'facebook_ad') ? 'block' : 'none';
            document.getElementById('goal-group').style.display = (p === 'facebook_ad') ? 'block' : 'none';
        }

        async function generate() {
            const topic = document.getElementById('topic').value.trim();
            if (!topic) {
                alert('Please enter a topic for your post');
                return;
            }

            const tone = document.getElementById('tone').value;
            const hashtags = parseInt(document.getElementById('hashtags').value);
            const audience = document.getElementById('audience').value.trim() || 'general audience';
            const goal = document.getElementById('goal').value;

            const generateBtn = document.getElementById('generateBtn');
            const loading = document.getElementById('loading');
            const resultDiv = document.getElementById('result');

            // Show loading state
            generateBtn.disabled = true;
            loading.classList.add('active');
            resultDiv.innerHTML = '';

            try {
                const response = await fetch('/generate', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        platform,
                        topic,
                        tone,
                        hashtags,
                        target_audience: audience,
                        goal
                    })
                });

                const data = await response.json();

                if (response.ok) {
                    const platformEmoji = {
                        'facebook': '📘 Facebook',
                        'instagram': '📸 Instagram',
                        'facebook_ad': '💼 Facebook Ad',
                        'instagram_story': '📱 Instagram Story'
                    };

                    resultDiv.innerHTML = `
                        <div class="result">
                            <h3>${platformEmoji[platform] || platform} Post</h3>
                            <pre id="generatedContent">${data.content}</pre>
                            <button class="copy-btn" onclick="copyToClipboard()">📋 Copy to Clipboard</button>
                            <div class="stats">
                                <div class="stat-item">
                                    <span>📊 Tokens:</span>
                                    <strong>${data.tokens}</strong>
                                </div>
                                <div class="stat-item">
                                    <span>💰 Cost:</span>
                                    <strong>$${data.cost.toFixed(6)}</strong>
                                </div>
                                <div class="stat-item">
                                    <span>⏰ Generated:</span>
                                    <strong>${new Date(data.timestamp).toLocaleTimeString()}</strong>
                                </div>
                            </div>
                        </div>
                    `;
                } else {
                    resultDiv.innerHTML = `
                        <div class="error">
                            <strong>Error:</strong> ${data.error || 'Failed to generate content'}
                        </div>
                    `;
                }
            } catch (error) {
                resultDiv.innerHTML = `
                    <div class="error">
                        <strong>Error:</strong> ${error.message}
                    </div>
                `;
            } finally {
                generateBtn.disabled = false;
                loading.classList.remove('active');
            }
        }

        function copyToClipboard() {
            const content = document.getElementById('generatedContent').textContent;
            navigator.clipboard.writeText(content).then(() => {
                const btn = event.target;
                const originalText = btn.textContent;
                btn.textContent = '✅ Copied!';
                setTimeout(() => {
                    btn.textContent = originalText;
                }, 2000);
            }).catch(err => {
                alert('Failed to copy to clipboard');
            });
        }

        // Allow Enter key to generate (with Shift+Enter for new line in textarea)
        document.getElementById('topic').addEventListener('keydown', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                generate();
            }
        });
    </script>
</body>
</html>
'''


@app.route('/')
def index():
    """Main page - client portal"""
    return render_template_string(HTML_TEMPLATE)


@app.route('/generate', methods=['POST'])
def generate():
    """Generate social media content"""
    try:
        data = request.json
        platform = data.get('platform', '').lower()
        topic = data.get('topic', '')

        if not topic:
            return jsonify({"error": "Topic is required"}), 400

        # Generate content based on platform
        if platform == 'facebook':
            result = agent.generate_fb_post(topic, data.get('tone', 'professional'))
        elif platform == 'instagram':
            result = agent.generate_ig_post(topic, data.get('hashtags', 10))
        elif platform == 'facebook_ad':
            result = agent.generate_fb_ad(
                topic,
                data.get('target_audience', 'general audience'),
                data.get('goal', 'conversions')
            )
        elif platform == 'instagram_story':
            result = agent.generate_ig_story(topic)
        else:
            return jsonify({"error": f"Unknown platform: {platform}"}), 400

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/batch', methods=['POST'])
def batch():
    """API endpoint for bulk generation"""
    try:
        posts = request.json.get('posts', [])
        if not posts:
            return jsonify({"error": "No posts provided"}), 400

        results = agent.batch_generate(posts)
        return jsonify({"results": results, "count": len(results)})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "social-media-agent",
        "version": "1.0.0"
    })


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV') == 'development'

    print(f"""
    🚀 Social Media Agent is running!

    📍 Access the client portal at: http://localhost:{port}
    💻 API endpoints:
       - POST /generate - Generate single post
       - POST /batch - Generate multiple posts
       - GET /health - Health check

    Press CTRL+C to stop
    """)

    app.run(host='0.0.0.0', port=port, debug=debug)
