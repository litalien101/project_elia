"""Bounded synthetic scaling profile for ELIA's indexed reasoner."""
import json
import os
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def child(count):
    from elia.reasoning import ReasoningStore
    home = Path(tempfile.mkdtemp(prefix="elia-scale-"))
    start = time.perf_counter()
    store = ReasoningStore(home)
    episode = store.add_source("synthetic scale")
    for number in range(count - 1):
        store.add_fact("noise{}(item)".format(number), "noise", episode)
    store.add_fact("target(dana)", "target", episode)
    store.add_rule("target(X) -> eligible(X)", "target rule", episode)
    build_ms = (time.perf_counter() - start) * 1000
    times = []
    report = None
    for _ in range(3):
        started = time.perf_counter()
        report = store.ask("eligible(dana)")
        times.append((time.perf_counter() - started) * 1000)
    return {"facts": count, "build_ms": build_ms, "query_median_ms": statistics.median(times),
            "query_max_ms": max(times), "match_attempts": report["match_attempts"],
            "status": report["status"], "answers": len(report["answers"]),
            "derived_facts": report["derived_facts"], "peak_rss_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--child":
        print(json.dumps(child(int(sys.argv[2]))))
        return
    rows = []
    for count in (500, 1000, 2500, 5000):
        runs = []
        for _ in range(3):
            result = subprocess.run([sys.executable, __file__, "--child", str(count)],
                                    cwd=str(Path(__file__).resolve().parents[1]),
                                    text=True, capture_output=True, check=True)
            runs.append(json.loads(result.stdout))
        rows.append({"facts": count,
                     "runs": runs,
                     "median_query_ms": statistics.median(r["query_median_ms"] for r in runs),
                     "max_peak_rss_kb": max(r["peak_rss_kb"] for r in runs),
                     "statuses": sorted(set(r["status"] for r in runs)),
                     "match_attempts": sorted(set(r["match_attempts"] for r in runs))})
    print(json.dumps({"scales": rows, "stop_limits": {"max_facts": 5000, "max_peak_rss_mb": 512, "max_child_seconds": 10}}, indent=2))

if __name__ == "__main__":
    main()
