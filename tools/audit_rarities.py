#!/usr/bin/env python3
"""Step 1 audit: list rarity values and Standard legality in TCGdex data.

Run this on a machine with internet access:

    python tools/audit_rarities.py            # sets from stream_data.json
    python tools/audit_rarities.py sv08 me01  # specific set ids

It prints, per rarity, how many cards exist and how many are flagged
Standard-legal, plus which fields the card detail endpoint returns, so we can
decide the base-rarity allowlist from real data. Standard library only.
"""
import json
import os
import sys
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

API = "https://api.tcgdex.net/v2/en"
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "stream_data.json")


def get(path):
    req = urllib.request.Request(API + path, headers={"User-Agent": "tcg-suite-audit"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def set_ids():
    if len(sys.argv) > 1:
        return sys.argv[1:]
    with open(DATA, encoding="utf-8") as f:
        return json.load(f).get("standard_sets", [])


def main():
    ids = set_ids()
    print(f"Auditing {len(ids)} sets: {', '.join(ids)}\n")

    card_ids = []
    for sid in ids:
        try:
            card_ids += [c["id"] for c in get(f"/sets/{sid}").get("cards", [])]
        except Exception as e:  # keep going if one set id is unknown
            print(f"  ! could not load set {sid}: {e}")

    print(f"Fetching {len(card_ids)} card details...\n")

    def detail(cid):
        try:
            return get(f"/cards/{cid}")
        except Exception as e:
            return {"id": cid, "_error": str(e)}

    with ThreadPoolExecutor(max_workers=8) as pool:
        cards = list(pool.map(detail, card_ids))

    errors = [c for c in cards if "_error" in c]
    cards = [c for c in cards if "_error" not in c]

    by_rarity = Counter()
    standard_by_rarity = Counter()
    sets_by_rarity = defaultdict(set)
    marks = Counter()
    keys = Counter()

    for c in cards:
        r = c.get("rarity") or "(none)"
        by_rarity[r] += 1
        sets_by_rarity[r].add(c["id"].rsplit("-", 1)[0])
        if (c.get("legal") or {}).get("standard"):
            standard_by_rarity[r] += 1
        marks[c.get("regulationMark") or "(none)"] += 1
        keys.update(c.keys())

    print(f"{'rarity':<28}{'cards':>7}{'standard':>10}  sets")
    for r, n in by_rarity.most_common():
        print(f"{r:<28}{n:>7}{standard_by_rarity[r]:>10}  {','.join(sorted(sets_by_rarity[r]))}")

    print("\nRegulation marks:", dict(marks))
    print("Fields seen on card detail:", ", ".join(sorted(keys)))
    if errors:
        print(f"\n{len(errors)} cards failed to load, e.g. {errors[0]['id']}: {errors[0]['_error']}")


if __name__ == "__main__":
    main()
