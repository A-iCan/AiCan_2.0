"""
IAF MVP: Gmail Auto-Responder
Receives email via n8n webhook, uses Gemini to draft response, returns to n8n
"""

import os
from typing import Optional, TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, StateGraph


class EmailState(TypedDict):
    """State for email processing workflow"""

    from_email: str
    subject: str
    body: str
    response: Optional[str]
    sentiment: Optional[str]
    should_send: bool


# Initialize Claude (Haiku for speed, Sonnet for quality)
llm_fast = ChatAnthropic(
    model="claude-3-haiku-20240307",  # Fast sentiment analysis
    api_key=os.getenv("ANTHROPIC_API_KEY"),
    temperature=0.3,
)

llm_quality = ChatAnthropic(
    model="claude-3-5-sonnet-20241022",  # Quality response drafting
    api_key=os.getenv("ANTHROPIC_API_KEY"),
    temperature=0.7,
)


def analyze_sentiment(state: EmailState) -> dict:
    """Analyze email sentiment using Haiku (fast + cheap)"""
    prompt = f"""Analyze the sentiment of this email in ONE WORD (positive/neutral/negative):

From: {state['from_email']}
Subject: {state['subject']}
Body: {state['body']}

Respond with ONLY: positive, neutral, or negative"""

    try:
        sentiment = llm_fast.invoke(prompt).content.strip().lower()
        # Validate response
        if sentiment not in ["positive", "neutral", "negative"]:
            sentiment = "neutral"  # Default fallback
        return {"sentiment": sentiment}
    except Exception as e:
        print(f"Sentiment analysis error: {e}")
        return {"sentiment": "neutral"}  # Fail-safe


def draft_response(state: EmailState) -> dict:
    """Draft professional response using Sonnet (quality)"""
    prompt = f"""You are a professional customer service representative.

Draft a helpful, professional email response to:

From: {state['from_email']}
Subject: {state['subject']}
Message: {state['body']}

Sentiment: {state['sentiment']}

Guidelines:
- Be concise (2-4 sentences)
- Be professional and friendly
- Address their specific question/concern
- If negative sentiment, be especially empathetic
- If inquiry, provide helpful next steps

Write ONLY the response body (no greeting/signature needed)."""

    try:
        response = llm_quality.invoke(prompt).content.strip()
        return {"response": response}
    except Exception as e:
        print(f"Response drafting error: {e}")
        return {
            "response": "Thank you for your message. We'll review this and get back to you shortly."
        }


def decide_action(state: EmailState) -> str:
    """Decide whether to auto-send or flag for review"""
    # Auto-send for positive/neutral, review for negative
    if state["sentiment"] == "negative":
        return "review"
    return "send"


def mark_for_send(state: EmailState) -> dict:
    """Mark email as ready to send"""
    return {"should_send": True}


def mark_for_review(state: EmailState) -> dict:
    """Mark email for human review"""
    return {"should_send": False}


# Build LangGraph workflow
workflow = StateGraph(EmailState)

# Add nodes
workflow.add_node("analyze", analyze_sentiment)
workflow.add_node("draft", draft_response)
workflow.add_node("send", mark_for_send)
workflow.add_node("review", mark_for_review)

# Define flow
workflow.set_entry_point("analyze")
workflow.add_edge("analyze", "draft")
workflow.add_conditional_edges("draft", decide_action, {"send": "send", "review": "review"})
workflow.add_edge("send", END)
workflow.add_edge("review", END)

# Compile the workflow
app = workflow.compile()


def handle_email(email_data: dict) -> dict:
    """
    Handle incoming email from n8n webhook

    Args:
        email_data: Dict with keys: from, subject, body

    Returns:
        Dict with response, sentiment, should_send
    """
    try:
        result = app.invoke(
            EmailState(
                from_email=email_data.get("from", ""),
                subject=email_data.get("subject", ""),
                body=email_data.get("body", ""),
                response=None,
                sentiment=None,
                should_send=False,
            )
        )

        return {
            "response": result["response"],
            "sentiment": result["sentiment"],
            "should_send": result["should_send"],
            "status": "success",
        }
    except Exception as e:
        return {
            "response": "Error processing email",
            "sentiment": "error",
            "should_send": False,
            "status": "error",
            "error": str(e),
        }


# Test function
if __name__ == "__main__":
    # Test cases
    test_emails = [
        {
            "from": "customer@example.com",
            "subject": "Product inquiry",
            "body": "I'm interested in your automation services. Can you tell me more about pricing and features?",
        },
        {
            "from": "angry@example.com",
            "subject": "Service complaint",
            "body": "I've been waiting for 3 days and still no response! This is unacceptable.",
        },
        {
            "from": "user@example.com",
            "subject": "Quick question",
            "body": "Does your service integrate with Gmail?",
        },
    ]

    print("=== LangGraph Email Auto-Responder Test ===\n")

    for i, email in enumerate(test_emails, 1):
        print(f"Test {i}/{len(test_emails)}")
        print(f"From: {email['from']}")
        print(f"Subject: {email['subject']}")
        print(f"Body: {email['body']}")

        result = handle_email(email)

        print(f"Sentiment: {result['sentiment']}")
        print(f"Response: {result['response']}")
        print(f"Auto-send: {result['should_send']}")
        print(f"Status: {result['status']}")
        print("-" * 80)
        print()
