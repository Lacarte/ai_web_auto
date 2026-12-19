"""Orchestrate public collection, optional read-only AWA Studio, cached peers and local report."""

import argparse
import asyncio
import json
import subprocess
from pathlib import Path

import requests

import collect
from collect import CACHE, HERE, channel, get, normalize
from enrich import enrich
from market import QUERIES, discover
from report import CID, generate
from sample import group, sample


def bridge(info):
    """Only public aggregates go to an explicitly enabled local ChatGPT bridge."""
    url = "http://127.0.0.1:8767"
    try:
        health = requests.get(url + "/health", timeout=3, allow_redirects=False).json()
        if health.get("extension_connected") is not True:
            return "Bridge extension disconnected"
        prompt = f"Critique the evidence for reviving {info['source']} with {info['uploads']} listed uploads and {info['subs']} subscribers. Give three falsifiable public-data research questions only. No private data."
        return (
            requests.post(
                url + "/prompt",
                json={"prompt": prompt},
                allow_redirects=False,
                timeout=180,
            )
            .json()
            .get("response")
            or "No bridge response"
        )
    except (requests.RequestException, ValueError):
        return "Local ChatGPT bridge unavailable. No generated facts used."


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("url")
    p.add_argument(
        "--depth", type=int, default=0, help="Maximum per tab. Zero reads all."
    )
    p.add_argument("--hours", type=float, default=24)
    p.add_argument("--peers", type=int, default=58)
    p.add_argument("--query", action="append")
    p.add_argument("--studio", type=int, metavar="AWA_PORT")
    p.add_argument("--chatgpt", action="store_true")
    p.add_argument("--rebuild", action="store_true")
    p.add_argument("--no-book", action="store_true")
    args = p.parse_args()
    if min(args.hours, args.depth, args.peers) < 0:
        p.error("Depth, TTL and peer count must be nonnegative")
    url = normalize(args.url)
    collect.TTL = float("inf") if args.rebuild else args.hours
    info = get(url + "/videos", channel) or get(url, channel)
    if not info:
        raise RuntimeError("No public channel identity")
    cid = info["id"]
    if args.studio:
        from studio import read

        asyncio.run(
            read(
                cid,
                [
                    "monetization/overview",
                    "analytics/hub_overview",
                    "analytics/hub_audience",
                    "analytics/hub_content",
                    "videos/upload",
                ],
                args.studio,
            )
        )
    source = CACHE.parent / cid
    saved = CACHE.parent / ("verified.json" if cid == CID else cid + "-peers.json")
    if args.rebuild:
        if not source.exists():
            raise RuntimeError("No cached channel")
        peers = json.loads(saved.read_text()) if saved.exists() else {}
    else:
        info = collect.target(url, args.depth)
        queries = args.query or (
            QUERIES
            if cid == CID
            else [v["title"][:55] for v in info["videos"][:3]] or [info["name"]]
        )
        peers = discover(queries, args.peers) if args.peers else {}
        peers = {
            k: v
            for k, v in peers.items()
            if v["id"] != cid and (cid != CID or args.query or group(k))
        }
        if peers:
            sample(enrich(peers), 3)
        saved.write_text(json.dumps(peers))
    listing = source / "listing.txt"
    files = (
        [source / (i + ".json") for i in listing.read_text().splitlines()]
        if listing.exists()
        else source.glob("*.json")
    )
    rows = [json.loads(f.read_text()) for f in files if f.is_file()]
    if not rows:
        raise RuntimeError("No videos collected. Inspect @downloads/errors.log")
    out = generate(info, rows, peers)
    if args.no_book:
        page = out / "dashboard.html"
        page.write_text(
            page.read_text("utf8").replace(
                '<a href="monetization-calculator.xlsx">Calculator</a>', ""
            ),
            "utf8",
        )
    if args.chatgpt:
        (out / "research-review.txt").write_text(bridge(info), "utf8")
    if not args.no_book:
        rt = (
            Path.home()
            / ".cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe"
        )
        subprocess.run(
            [
                str(rt) if rt.exists() else "node",
                str(HERE / "calculator.mjs"),
                str(out),
            ],
            check=True,
        )
        (out / "monetization-calculator.xlsx.inspect.ndjson").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
