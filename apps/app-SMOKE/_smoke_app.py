from fastapi import FastAPI
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response
from threading import Thread
import uvicorn, time

app = FastAPI()
hits = Counter("smoke_hits","")

@app.get("/live") 
def live(): return {"ok": True}
@app.get("/ready") 
def ready(): return {"ready": True}
@app.get("/metrics") 
def metrics(): return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int("8011"))
