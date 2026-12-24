import base64
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://agentengine.mongodb.com/api/v1"
_token = {"value": None, "expires": 0.0}
_token_lock = threading.Lock()


def _post(url, data, headers, timeout):
    # Send a POST request and parse the JSON response.
    request = urllib.request.Request(
        url, data=data, headers=headers, method="POST"
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def access_token():
    # Let one request fetch the token while the others wait for it. Without the
    # lock, visitors who arrive together can hit the token service's rate limit.
    with _token_lock:
        if _token["value"] and time.time() < _token["expires"]:
            return _token["value"]

        # Exchange the service account credentials for a bearer token.
        pair = f"{os.environ['AE_CLIENT_ID']}:{os.environ['AE_CLIENT_SECRET']}"
        credentials = base64.b64encode(pair.encode()).decode()
        body = _post(
            f"{BASE}/oauth/token",
            urllib.parse.urlencode({"grant_type": "client_credentials"}).encode(),
            {"Authorization": f"Basic {credentials}"},
            30,
        )
        _token["value"] = body["access_token"]
        # Treat the token as expired one minute early.
        _token["expires"] = time.time() + body["expires_in"] - 60
        return _token["value"]


def invoke(message, session_id):
    # Build the invocation URL for the deployed workspace.
    url = (
        f"{BASE}/projects/{os.environ['AE_PROJECT_ID']}"
        f"/workspaces/{os.environ['AE_WORKSPACE_ID']}/invoke"
    )
    body = json.dumps({"message": message}).encode()
    headers = {
        "Authorization": f"Bearer {access_token()}",
        "Content-Type": "application/json",
        # Reuse this ID for every question in the same chat.
        "X-Session-ID": session_id,
    }
    # A 503 means every sandbox is in use. Wait as long as the platform asks.
    for attempt in range(3):
        try:
            return _post(url, body, headers, 120)
        except urllib.error.HTTPError as error:
            if error.code != 503 or attempt == 2:
                raise
            time.sleep(int(error.headers.get("Retry-After", 10)))
