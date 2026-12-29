"""Smoke test for a running server: the website opens, the rules answer, and a case goes from start to approval.

Usage: python scripts/smoke.py http://127.0.0.1:8000
"""

import json
import sys
import time
import urllib.request
from http.cookiejar import CookieJar

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
BROWSER = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(CookieJar()), urllib.request.ProxyHandler({})
)


def call(path: str, body: dict | None = None) -> str:
    """One request. Any error status stops the script."""
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(BASE + path, data, {"Content-Type": "application/json"})
    with BROWSER.open(request, timeout=30) as answer:
        return answer.read().decode()


def wait_until_up() -> None:
    """Give the server up to a minute to start."""
    for _ in range(60):
        try:
            call("/api/health")
            return
        except OSError:
            time.sleep(1)
    sys.exit("The server did not start")


def main() -> None:
    """Check the public side, then the officer side."""
    wait_until_up()
    assert '<div id="root">' in call("/"), "the website is missing"
    form = {"what_happened": "customer_negligence", "amount_lost": "40000", "fraud_date": "2027-02-01"}
    form |= {"bank_report_date": "2027-02-03", "portal_report_date": "2027-02-03"}
    assert json.loads(call("/api/check", form))["decision"]["compensation"] == "25000.00"

    call("/api/demo/cases")
    call("/api/demo/cases/FC-0001/run", {})
    for _ in range(60):
        case = json.loads(call("/api/demo/cases/FC-0001"))
        if case["status"] == "waiting_officer":
            break
        time.sleep(0.5)
    assert case["status"] == "waiting_officer", case["status"]
    decision = {"action": "approve", "category": "customer_negligence", "bona_fide": True}
    call("/api/demo/cases/FC-0001/act", decision)
    final = json.loads(call("/api/demo/cases/FC-0001"))
    assert final["status"] == "closed" and "Rs 25,000" in final["final"]["letter"]
    print("Smoke test passed")


if __name__ == "__main__":
    main()
