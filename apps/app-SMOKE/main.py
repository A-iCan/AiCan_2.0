from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
app = FastAPI()
@app.get("/live") 
def live(): return {"status":"live"}
@app.get("/ready")
def ready(): return {"status":"ready"}
@app.get("/metrics", response_class=PlainTextResponse)
def metrics(): return "# HELP app_info Application info\n# TYPE app_info gauge\napp_info{version=\"v7.0\"} 1\n"
