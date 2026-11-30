import argparse
import json
import math
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ENDPOINTS = ("/api/v1/cars/",)


def _worker(
    base_url: str, deadline: float
) -> list[tuple[float, int | None, str | None]]:
    results = []
    request_number = 0
    while time.monotonic() < deadline:
        url = f"{base_url.rstrip('/')}{ENDPOINTS[request_number % len(ENDPOINTS)]}"
        request = Request(url, headers={"Accept": "application/json"})
        started = time.monotonic()
        try:
            with urlopen(request, timeout=5) as response:
                results.append((time.monotonic() - started, response.status, None))
        except HTTPError as error:
            results.append((time.monotonic() - started, error.code, None))
        except (URLError, TimeoutError, OSError) as error:
            results.append((time.monotonic() - started, None, type(error).__name__))
        request_number += 1
    return results


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run a low-concurrency HTTP smoke test against local endpoints."
    )
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--concurrency", type=int, default=5)
    parser.add_argument("--duration-seconds", type=int, default=30)
    parser.add_argument("--p95-ms", type=float, default=1000)
    args = parser.parse_args()
    if args.concurrency < 1 or args.duration_seconds < 1 or args.p95_ms <= 0:
        parser.error("concurrency, duration, and p95 threshold must be positive")

    deadline = time.monotonic() + args.duration_seconds
    with ThreadPoolExecutor(max_workers=args.concurrency) as executor:
        futures = [
            executor.submit(_worker, args.base_url, deadline)
            for _ in range(args.concurrency)
        ]
        results = [result for future in futures for result in future.result()]

    latencies = sorted(result[0] for result in results)
    p95_ms = (
        latencies[math.ceil(0.95 * len(latencies)) - 1] * 1000 if latencies else None
    )
    failed_statuses = Counter(
        str(status)
        for _, status, error in results
        if error is None and (status is None or not 200 <= status < 300)
    )
    transport_errors = Counter(error for _, _, error in results if error is not None)
    failed_count = sum(failed_statuses.values()) + sum(transport_errors.values())
    report = {
        "base_url": args.base_url.rstrip("/"),
        "endpoints": list(ENDPOINTS),
        "concurrency": args.concurrency,
        "duration_seconds": args.duration_seconds,
        "requests": len(results),
        "failed_requests": failed_count,
        "failed_statuses": dict(failed_statuses),
        "transport_errors": dict(transport_errors),
        "p95_latency_ms": round(p95_ms, 2) if p95_ms is not None else None,
        "p95_limit_ms": args.p95_ms,
    }
    sys.stdout.write(json.dumps(report, indent=2) + "\n")

    if not results or failed_count or p95_ms is None or p95_ms > args.p95_ms:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
