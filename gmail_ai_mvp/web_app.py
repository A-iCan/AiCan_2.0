#!/usr/bin/env python3
"""
Gmail AI Web Interface - MVP
Simple Flask app for email generation
"""

import os
from flask import Flask, request, jsonify, render_template_string
from minimal_gmail_agent import GmailAI

app = Flask(__name__)
agent = GmailAI()

# Simple HTML interface
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Gmail AI - $49/month</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            max-width: 900px;
            margin: 0 auto;
            padding: 40px 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }
        .container {
            background: white;
            border-radius: 16px;
            padding: 40px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }
        h1 {
            color: #667eea;
            margin-bottom: 10px;
            font-size: 2.5em;
        }
        .subtitle {
            color: #666;
            margin-bottom: 30px;
            font-size: 1.1em;
        }
        .pricing {
            background: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 30px;
            text-align: center;
        }
        .price {
            font-size: 3em;
            font-weight: bold;
            color: #667eea;
        }
        .price-sub {
            color: #666;
            margin-top: 5px;
        }
        label {
            display: block;
            margin: 20px 0 8px;
            font-weight: 600;
            color: #333;
        }
        select, textarea {
            width: 100%;
            padding: 12px;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            font-size: 16px;
            transition: border-color 0.3s;
        }
        select:focus, textarea:focus {
            outline: none;
            border-color: #667eea;
        }
        textarea {
            resize: vertical;
            font-family: inherit;
        }
        button {
            width: 100%;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 16px;
            border: none;
            border-radius: 8px;
            font-size: 18px;
            font-weight: 600;
            cursor: pointer;
            margin-top: 20px;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        button:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 25px rgba(102, 126, 234, 0.5);
        }
        button:active {
            transform: translateY(0);
        }
        .result {
            background: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
            margin-top: 20px;
            display: none;
            white-space: pre-wrap;
            line-height: 1.6;
            border-left: 4px solid #667eea;
        }
        .result.show {
            display: block;
            animation: slideIn 0.3s ease-out;
        }
        @keyframes slideIn {
            from {
                opacity: 0;
                transform: translateY(-10px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }
        .loading {
            display: none;
            text-align: center;
            margin-top: 20px;
            color: #667eea;
        }
        .loading.show {
            display: block;
        }
        .stats {
            display: flex;
            justify-content: space-around;
            margin-top: 30px;
            padding-top: 30px;
            border-top: 2px solid #e0e0e0;
        }
        .stat {
            text-align: center;
        }
        .stat-value {
            font-size: 2em;
            font-weight: bold;
            color: #667eea;
        }
        .stat-label {
            color: #666;
            margin-top: 5px;
            font-size: 0.9em;
        }
        .features {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-top: 30px;
        }
        .feature {
            text-align: center;
            padding: 20px;
        }
        .feature-icon {
            font-size: 2.5em;
            margin-bottom: 10px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>✉️ Gmail AI</h1>
        <p class="subtitle">Professional Email Generation Powered by Claude</p>

        <div class="pricing">
            <div class="price">$49</div>
            <div class="price-sub">per month • unlimited emails</div>
        </div>

        <div class="features">
            <div class="feature">
                <div class="feature-icon">⚡</div>
                <strong>Instant Generation</strong>
                <div>Generate emails in seconds</div>
            </div>
            <div class="feature">
                <div class="feature-icon">🎯</div>
                <strong>Multiple Types</strong>
                <div>Sales, support, follow-ups</div>
            </div>
            <div class="feature">
                <div class="feature-icon">💰</div>
                <strong>Fixed Price</strong>
                <div>No per-email charges</div>
            </div>
        </div>

        <form id="emailForm">
            <label for="type">Email Type:</label>
            <select id="type" name="type">
                <option value="professional">Professional</option>
                <option value="followup">Follow-up</option>
                <option value="sales">Sales</option>
                <option value="support">Customer Support</option>
            </select>

            <label for="context">Context (what you want to say):</label>
            <textarea id="context" name="context" rows="4" placeholder="e.g., Just had a demo call with ACME Corp. They want pricing for 50 users. Need to follow up with proposal by Friday."></textarea>

            <button type="submit">Generate Email ✨</button>
        </form>

        <div class="loading" id="loading">
            <p>⏳ Generating your email...</p>
        </div>

        <div class="result" id="result"></div>

        <div class="stats" id="stats" style="display: none;">
            <div class="stat">
                <div class="stat-value" id="tokenCount">0</div>
                <div class="stat-label">Tokens Used</div>
            </div>
            <div class="stat">
                <div class="stat-value" id="costAmount">$0.00</div>
                <div class="stat-label">Cost</div>
            </div>
            <div class="stat">
                <div class="stat-value" id="marginAmount">$49.00</div>
                <div class="stat-label">Your Margin</div>
            </div>
        </div>
    </div>

    <script>
        const form = document.getElementById('emailForm');
        const result = document.getElementById('result');
        const loading = document.getElementById('loading');
        const stats = document.getElementById('stats');

        form.addEventListener('submit', async (e) => {
            e.preventDefault();

            const context = document.getElementById('context').value;
            const type = document.getElementById('type').value;

            if (!context.trim()) {
                alert('Please enter context for your email');
                return;
            }

            // Show loading
            loading.classList.add('show');
            result.classList.remove('show');
            stats.style.display = 'none';

            try {
                const response = await fetch('/generate', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ context, type })
                });

                const data = await response.json();

                // Hide loading
                loading.classList.remove('show');

                if (data.success) {
                    result.textContent = data.email;
                    result.classList.add('show');

                    // Update stats
                    document.getElementById('tokenCount').textContent = data.tokens.toLocaleString();
                    document.getElementById('costAmount').textContent = '$' + data.cost.toFixed(4);
                    document.getElementById('marginAmount').textContent = '$' + (49 - data.cost).toFixed(2);
                    stats.style.display = 'flex';
                } else {
                    result.textContent = '❌ Error: ' + data.error;
                    result.classList.add('show');
                }
            } catch (error) {
                loading.classList.remove('show');
                result.textContent = '❌ Error: ' + error.message;
                result.classList.add('show');
            }
        });
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    """Serve the main page"""
    return render_template_string(HTML_TEMPLATE)


@app.route('/generate', methods=['POST'])
def generate():
    """Generate email via API"""
    try:
        data = request.get_json()
        context = data.get('context', '')
        email_type = data.get('type', 'professional')

        if not context:
            return jsonify({
                "success": False,
                "error": "Context is required"
            }), 400

        result = agent.generate_email(context, email_type)
        return jsonify(result)

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/categorize', methods=['POST'])
def categorize():
    """Categorize email via API"""
    try:
        data = request.get_json()
        subject = data.get('subject', '')
        sender = data.get('sender', '')
        body = data.get('body', '')

        result = agent.categorize_email(subject, sender, body)
        return jsonify(result)

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/reply', methods=['POST'])
def suggest_reply():
    """Suggest reply via API"""
    try:
        data = request.get_json()
        email_content = data.get('content', '')
        tone = data.get('tone', 'professional')

        result = agent.suggest_reply(email_content, tone)
        return jsonify(result)

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route('/stats')
def stats():
    """Get usage statistics"""
    try:
        stats = agent.get_usage_stats()
        return jsonify(stats)
    except Exception as e:
        return jsonify({
            "error": str(e)
        }), 500


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "gmail-ai-mvp",
        "version": "1.0.0"
    })


if __name__ == '__main__':
    # Check for API key
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("❌ Error: ANTHROPIC_API_KEY environment variable not set")
        print("\nSet it with:")
        print("  export ANTHROPIC_API_KEY='your-api-key'")
        exit(1)

    print("\n🚀 Gmail AI Web App Starting...")
    print("📍 Open http://localhost:5000 in your browser")
    print("💰 Pricing: $49/month subscription")
    print("\n")

    app.run(host='0.0.0.0', port=5000, debug=True)
