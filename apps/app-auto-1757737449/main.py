from fastapi import FastAPI
app = FastAPI()

@app.get("/")
def root():
    return {"status": "auto-generated", "source": "T3-DevAge"}

@app.get("/health")
def health():
    return {"status": "healthy", "timestamp": "2025-09-13T04:24:09Z"}
