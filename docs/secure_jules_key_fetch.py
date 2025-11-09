from google.cloud import secretmanager
import requests

PROJECT_ID = "gen-lang-client-0749691400"
SECRET = f"projects/{PROJECT_ID}/secrets/JULES_API_KEY/versions/latest"

def get_jules_key():
    client = secretmanager.SecretManagerServiceClient()
    return client.access_secret_version(request={"name": SECRET}).payload.data.decode()

def jules_post(payload: dict) -> dict:
    key = get_jules_key()
    r = requests.post(
        "https://jules.googleapis.com/v1alpha/sessions",
        headers={"X-Goog-Api-Key": key, "Content-Type": "application/json"},
        json=payload, timeout=60
    )
    r.raise_for_status()
    return r.json()
