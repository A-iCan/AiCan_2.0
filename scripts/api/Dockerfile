FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY leads_mergeproof.py .

CMD ["uvicorn", "leads_mergeproof:app", "--host", "0.0.0.0", "--port", "8080"]

