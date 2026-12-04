"""Confirm the public status file matches the bytes in this deployment."""
import hashlib
import http.client
from pathlib import Path
import sys
import time
from urllib.request import Request, urlopen

PUBLIC_URL = "https://platform.caelicode.com/status-page/status.json"
MAX_BODY_BYTES = 1024 * 1024


def fetch_public_status():
    request = Request(
        f"{PUBLIC_URL}?verify={time.time_ns()}",
        headers={"Cache-Control": "no-cache", "Accept": "application/json"},
    )
    with urlopen(request, timeout=5) as response:
        if response.status != 200:
            raise OSError(f"Unexpected public HTTP status: {response.status}")
        body = response.read(MAX_BODY_BYTES + 1)
    if len(body) > MAX_BODY_BYTES:
        raise OSError("Public status response exceeded the size limit")
    return body


def verify(expected, *, attempts=8, delay=5, fetch=fetch_public_status, pause=time.sleep):
    expected_digest = hashlib.sha256(expected).hexdigest()
    for attempt in range(1, attempts + 1):
        try:
            public = fetch()
        except (OSError, http.client.HTTPException) as exc:
            print(f"Attempt {attempt}/{attempts}: public status request failed ({type(exc).__name__})")
        else:
            if public == expected:
                print(f"Public status matches deployed artifact (sha256 {expected_digest}).")
                return True
            public_digest = hashlib.sha256(public).hexdigest()
            print(f"Attempt {attempt}/{attempts}: public sha256 {public_digest}; expected {expected_digest}.")
        if attempt < attempts:
            pause(delay)
    return False


def main():
    expected = Path("github-pages/status.json").read_bytes()
    if verify(expected):
        return 0
    print("::error::GitHub Pages reported success, but the public status file does not match this deployment.",
          file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
