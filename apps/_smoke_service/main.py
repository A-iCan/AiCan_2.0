from fastapi import FastAPI
from prometheus_client import CollectorRegistry, Counter, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response

app = FastAPI()
reg = CollectorRegistry()
hits = Counter("http_hits_total", "HTTP hits", registry=reg)

@app.get("/live")
def live(): 
    hits.inc(); 
    return {"status":"ok","component":"smoke"}

@app.get("/ready")
def ready():
    hits.inc()
    return {"status":"ok"}

@app.get("/metrics")
def metrics():
    data = generate_latest(reg)
    return Response(content=data, media_type=CONTENT_TYPE_LATEST)
