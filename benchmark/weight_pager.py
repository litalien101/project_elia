"""Synthetic trace benchmark using real GGUF expert byte ranges."""
from __future__ import annotations

import argparse
import json
import os
import resource
import time
from pathlib import Path

from elia.weight_pager import ExpertPager, GGUFExpertManifest


def rss_bytes() -> int:
    with open("/proc/self/status", "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) * 1024
    return 0


def trace(manifest: GGUFExpertManifest, grouped: bool):
    families = [0, 1, 2, 3]
    rows = []
    for i in range(40):
        family = families[i % len(families)] if not grouped else families[(i // 10) % len(families)]
        # A request traverses every transformer layer; each layer selects top-k experts.
        for layer in range(manifest.layers):
            experts = tuple((family * 7 + j + layer) % manifest.experts for j in range(manifest.top_k))
            rows.extend((layer, expert) for expert in experts)
    return rows


def run(args):
    manifest = GGUFExpertManifest.load(args.inventory)
    rows = trace(manifest, args.grouped)
    before = rss_bytes()
    faults_before = resource.getrusage(resource.RUSAGE_SELF)
    start = time.monotonic()
    with ExpertPager(args.model, manifest, args.capacity, drop_file_cache=args.drop_file_cache) as pager:
        pager.touch(rows)
        stats = dict(pager.stats())
    elapsed = time.monotonic() - start
    after = rss_bytes()
    faults_after = resource.getrusage(resource.RUSAGE_SELF)
    stats.update({
        "model": os.path.basename(args.model),
        "trace_requests": len(rows) // (manifest.top_k * manifest.layers),
        "trace_accesses": len(rows),
        "grouped": args.grouped,
        "elapsed_seconds": elapsed,
        "rss_before_bytes": before,
        "rss_after_bytes": after,
        "rss_delta_bytes": after - before,
        "minor_faults": faults_after.ru_minflt - faults_before.ru_minflt,
        "major_faults": faults_after.ru_majflt - faults_before.ru_majflt,
        "manifest": manifest.describe(),
    })
    print(json.dumps(stats, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--inventory", required=True)
    parser.add_argument("--capacity", type=int, required=True)
    parser.add_argument("--grouped", action="store_true")
    parser.add_argument("--drop-file-cache", action="store_true")
    run(parser.parse_args())
