from fastapi import FastAPI
from prometheus_client import CollectorRegistry, Counter, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response

app = FastAPI(title="AiCan Smoke Test API", version="1.0.0")
reg = CollectorRegistry()
hits = Counter("http_hits_total", "HTTP hits", registry=reg)

@app.get("/live")
def live():
    hits.inc()
    return {"status": "ok", "component": "smoke-app", "uptime": "active"}

@app.get("/ready")
def ready():
    hits.inc()
    return {"status": "ok", "framework": "fastapi", "ready": True}

@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(reg), media_type=CONTENT_TYPE_LATEST)

@app.get("/")
def root():
    hits.inc()
    return {"message": "AiCan Smoke Test API", "endpoints": ["/live", "/ready", "/metrics"]}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8787)