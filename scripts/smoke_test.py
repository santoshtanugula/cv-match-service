"""Check a running copy of the service from the outside.

Usage: uv run python -m scripts.smoke_test http://127.0.0.1:8000

It waits for the service to come up, then sends the made-up sample CV as
text, as a PDF and as a Word file, matches it to a made-up job, and checks
each answer.
"""

import json
import sys
import time
import urllib.error
import urllib.request
from typing import Any

from tests.files import pdf_of, word_of
from tests.samples import FULL_STACK_JOB, MEERA


def call(url: str, body: bytes | None = None, content_type: str = "") -> tuple[int, Any]:
    request = urllib.request.Request(url, data=body, method="POST" if body is not None else "GET")
    if content_type:
        request.add_header("content-type", content_type)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


def wait_until_up(base: str, seconds: int = 30) -> None:
    deadline = time.monotonic() + seconds
    while True:
        try:
            if call(f"{base}/health")[0] == 200:
                return
        except OSError:
            pass
        if time.monotonic() > deadline:
            raise SystemExit(f"The service at {base} did not come up in {seconds} seconds.")
        time.sleep(0.5)


def check(label: str, passed: bool) -> None:
    print(("ok    " if passed else "FAIL  ") + label)
    if not passed:
        raise SystemExit(1)


def main(base: str) -> None:
    wait_until_up(base)

    status, health = call(f"{base}/health")
    check("health check answers ok", status == 200 and health["status"] == "ok")

    uploads = {
        "text": ("/cv/parse", json.dumps({"text": MEERA}).encode(), "application/json"),
        "PDF": ("/cv/parse-file", pdf_of(MEERA), "application/pdf"),
        "Word file": ("/cv/parse-file", word_of(MEERA), "application/octet-stream"),
    }
    for label, (path, body, content_type) in uploads.items():
        status, cv = call(base + path, body, content_type)
        check(
            f"sample CV sent as {label} is read",
            status == 200
            and cv["name"] == "Meera Kapoor"
            and cv["email"] == "meera.kapoor@example.com"
            and "Python" in cv["skills"]
            and cv["warnings"] == [],
        )

    status, _ = call(f"{base}/cv/parse-file", b"\x89PNG\r\n\x1a\n\x00", "image/png")
    check("a picture is refused", status == 415)

    body = json.dumps({"cv_text": MEERA, "job_text": FULL_STACK_JOB}).encode()
    status, result = call(f"{base}/match", body, "application/json")
    check(
        "sample CV is matched to the sample job",
        status == 200
        and result["verdict"] == "strong"
        and result["required_skills"]["missing"] == []
        and len(result["reasons"]) == 3,
    )


if __name__ == "__main__":
    main(sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8000")
