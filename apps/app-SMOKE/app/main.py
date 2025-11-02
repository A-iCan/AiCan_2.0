from fastapi import FastAPI, Response
app = FastAPI()
@app.get("/live")  # k8s liveness
def live():  return {"status":"live"}
@app.get("/ready") # k8s readiness
def ready(): return {"status":"ready"}
@app.get("/metrics")
def metrics():
    body = "# HELP app_info Application info\n# TYPE app_info gauge\napp_info{version=\"v7.5\"} 1\n"
    return Response(content=body, media_type="text/plain")
  