from fastapi import FastAPI
from prometheus_client import CollectorRegistry, Counter, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response
app = FastAPI()
reg = CollectorRegistry()
hits = Counter("http_hits_total","HTTP hits", registry=reg)
@app.get("/live")
def live(): hits.inc(); return {"status":"ok","component":"critical-analysis-test"}
@app.get("/ready")
def ready(): hits.inc(); return {"status":"ok","framework":"fastapi"}
@app.get("/metrics")
def metrics(): return Response(content=generate_latest(reg), media_type=CONTENT_TYPE_LATEST)
