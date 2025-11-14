import uvicorn
import os

if __name__ == "__main__":
    print("Starting AiCan Orchestrator Webhook Server...")
    uvicorn.run(
        "orchestrator.server.webhook_handler:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8080)),
        reload=True
    )

