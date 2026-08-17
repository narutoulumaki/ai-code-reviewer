import hmac
import hashlib
import json
import requests
import os

# Create a mock payload for a PR "opened" event
payload = {
    "action": "opened",
    "pull_request": {
        "number": 123
    },
    "repository": {
        "name": "mock-repo",
        "owner": {
            "login": "mock-owner"
        }
    }
}
payload_bytes = json.dumps(payload).encode('utf-8')

# Calculate signature
secret = os.getenv("GITHUB_WEBHOOK_SECRET", "")
mac = hmac.new(secret.encode('utf-8'), msg=payload_bytes, digestmod=hashlib.sha256)
signature = "sha256=" + mac.hexdigest()

headers = {
    "X-GitHub-Event": "pull_request",
    "X-Hub-Signature-256": signature,
    "Content-Type": "application/json"
}

resp = requests.post("http://127.0.0.1:8000/api/github/webhook", data=payload_bytes, headers=headers)
print(f"Status: {resp.status_code}")
print(f"Response: {resp.json()}")
