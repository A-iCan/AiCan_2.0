"""
IAF Webhook Server
FastAPI server for n8n integration - receives webhooks and processes via LangGraph
"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import sys
import os
from datetime import datetime
from typing import Optional

# Add workflows directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from workflows.gmail_auto_responder import handle_email
except ImportError as e:
    print(f"Warning: Could not import gmail_auto_responder: {e}")
    handle_email = None

app = FastAPI(
    title="IAF Webhook Server",
    description="Integrated Automation Fabric - Webhook endpoints for n8n integration",
    version="1.0.0"
)

class EmailWebhook(BaseModel):
    """Email webhook payload from n8n"""
    from_email: str = Field(..., alias="from", description="Sender email address")
    subject: str = Field(..., description="Email subject")
    body: str = Field(..., description="Email body content")
    
    class Config:
        populate_by_name = True

class EmailResponse(BaseModel):
    """Response from email processing"""
    status: str
    response: Optional[str] = None
    sentiment: Optional[str] = None
    should_send: bool
    processed_at: str
    error: Optional[str] = None

@app.post("/webhook/email", response_model=EmailResponse)
async def process_email(email: EmailWebhook):
    """
    Process email via LangGraph workflow
    
    This endpoint receives email data from n8n, processes it through
    the LangGraph auto-responder workflow, and returns a drafted response.
    """
    if handle_email is None:
        raise HTTPException(
            status_code=503,
            detail="Email handler not available - LangGraph workflow not loaded"
        )
    
    try:
        # Convert to dict for workflow
        email_data = {
            "from": email.from_email,
            "subject": email.subject,
            "body": email.body
        }
        
        # Process via LangGraph
        result = handle_email(email_data)
        
        if result.get("status") == "error":
            raise HTTPException(
                status_code=500,
                detail=f"Email processing failed: {result.get('error', 'Unknown error')}"
            )
        
        return EmailResponse(
            status="success",
            response=result.get("response"),
            sentiment=result.get("sentiment"),
            should_send=result.get("should_send", False),
            processed_at=datetime.utcnow().isoformat() + "Z"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error: {str(e)}"
        )

@app.post("/webhook/test")
async def test_webhook(request: Request):
    """
    Test webhook endpoint for n8n testing
    
    Returns the received payload for debugging.
    """
    try:
        body = await request.json()
        return JSONResponse({
            "status": "success",
            "message": "Webhook received",
            "received_data": body,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        })
    except Exception as e:
        return JSONResponse({
            "status": "error",
            "error": str(e)
        }, status_code=400)

@app.get("/health")
async def health_check():
    """
    Health check endpoint
    
    Returns service status and availability of dependencies.
    """
    status = {
        "status": "healthy",
        "service": "IAF Webhook Server",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "dependencies": {
            "langgraph_workflow": handle_email is not None,
            "anthropic_api_key": os.getenv("ANTHROPIC_API_KEY") is not None
        }
    }
    
    # Check if critical dependencies are missing
    if not status["dependencies"]["langgraph_workflow"]:
        status["status"] = "degraded"
        status["warning"] = "LangGraph workflow not loaded"
    
    if not status["dependencies"]["anthropic_api_key"]:
        status["status"] = "degraded"
        status["warning"] = "ANTHROPIC_API_KEY not set"
    
    return JSONResponse(status)

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "service": "IAF Webhook Server",
        "version": "1.0.0",
        "endpoints": {
            "email": "/webhook/email (POST)",
            "test": "/webhook/test (POST)",
            "health": "/health (GET)",
            "docs": "/docs (GET)"
        },
        "status": "running"
    }

# Error handlers
@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    return JSONResponse(
        status_code=404,
        content={
            "status": "error",
            "error": "Endpoint not found",
            "path": str(request.url)
        }
    )

@app.exception_handler(500)
async def internal_error_handler(request: Request, exc):
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "error": "Internal server error",
            "detail": str(exc)
        }
    )

if __name__ == "__main__":
    import uvicorn
    
    # Get port from environment or default to 8080
    port = int(os.getenv("IAF_PORT", "8080"))
    
    print(f"""
╔══════════════════════════════════════════════════════════╗
║           IAF Webhook Server Starting                    ║
╠══════════════════════════════════════════════════════════╣
║  Service:  Integrated Automation Fabric                  ║
║  Port:     {port}                                        ║
║  Health:   http://localhost:{port}/health                ║
║  Docs:     http://localhost:{port}/docs                  ║
╚══════════════════════════════════════════════════════════╝
    """)
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        log_level="info"
    )

