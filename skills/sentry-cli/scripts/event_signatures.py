#!/usr/bin/env python3
"""Group Sentry issue events by signature and find last occurrence of a message.

Input: JSON array from
  /api/0/organizations/<org>/issues/<id>/events/?full=true&limit=100
piped on stdin.

Usage:
  curl ... | event_signatures.py
  curl ... | event_signatures.py --match "Queue limit reached." --since 2026-06-28T05:00:00Z
"""
import sys
import json
import argparse
from collections import Counter


def extract_message(ctx):
    err = ctx.get("errorResponses")
    if isinstance(err, str):
        try:
            j = json.loads(err)
            if isinstance(j, list) and j:
                return j[0].get("message", "?")
        except Exception:
            return err[:60]
    msg = ctx.get("message")
    return msg if isinstance(msg, str) else "?"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--match", help="message substring to track last occurrence of")
    ap.add_argument("--since", help="ISO ts; only count events with dateCreated >= this")
    args = ap.parse_args()

    try:
        evs = json.load(sys.stdin)
    except Exception as e:
        print(f"failed to parse stdin JSON: {e}", file=sys.stderr)
        return 1
    if not isinstance(evs, list):
        print(f"expected JSON array, got: {str(evs)[:200]}", file=sys.stderr)
        return 1

    if args.since:
        evs = [e for e in evs if e.get("dateCreated", "") >= args.since]

    sig = Counter()
    last_match = None
    tmin = tmax = None
    for e in evs:
        ctx = e.get("context", {}) or {}
        op = ctx.get("operationName") or "?"
        msg = extract_message(ctx)
        sig[(op, msg)] += 1
        t = e.get("dateCreated", "")
        tmin = t if tmin is None or t < tmin else tmin
        tmax = t if tmax is None or t > tmax else tmax
        if args.match and args.match in msg:
            last_match = t if last_match is None or t > last_match else last_match

    print(f"events: {len(evs)}  range: {tmin} ~ {tmax}")
    print("--- signatures (count | operationName | message) ---")
    for (op, msg), c in sig.most_common():
        m = " ".join(str(msg).split())[:60]
        print(f"{c:4d}  {op[:42]:42s} | {m}")
    if args.match:
        print(f"--- last occurrence of {args.match!r}: {last_match} ---")
    return 0


if __name__ == "__main__":
    sys.exit(main())
