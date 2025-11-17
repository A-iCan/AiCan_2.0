"""
Cloud Run entry point for Gmail Product Agent V2
"""
import os
import uvicorn
from fastapi_wrapper import app

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
