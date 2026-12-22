"""Builds card_index.json: every Standard-legal card, from TCGdex.

The controller searches this local file instead of calling the TCGdex API on
every search, which makes search instant and lets us filter by rarity.

Legality comes from each card's own `legal.standard` flag, so there is no
hand-maintained set list. To avoid fetching thousands of old cards, only sets
released in the last WINDOW_YEARS years are scanned (a set with no release date
is always scanned, to be safe). Standard library only.
"""
import datetime
import hashlib
import json
import os
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

API = "https://api.tcgdex.net/v2/en"
WINDOW_YEARS = 3          # Standard never reaches back further than this
MAX_AGE_HOURS = 24        # reuse an index younger than this on launch
WORKERS = 12
MAX_FAILURE_RATE = 0.05   # abort (keep the old index) if more cards fail than this
INDEX_VERSION = 2          # bump when the record format changes: older files are then rebuilt on launch (v2 added "dex")

# Fields that make two printings "the same card" (identical game text).
_KEY_FIELDS = ("name", "category", "stage", "hp", "types", "evolveFrom",
               "trainerType", "energyType", "effect", "abilities", "attacks",
               "weaknesses", "resistances", "retreat")

STATUS = {"state": "idle", "done": 0, "total": 0, "message": "", "generated": None}
_status_lock = threading.Lock()


def set_status(**kw):
    with _status_lock:
        STATUS.update(kw)


def get_status():
    with _status_lock:
        return dict(STATUS)


def fetch_json(path, attempts=3):
    """GET a TCGdex path and return parsed JSON, retrying a few times."""
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(API + path, headers={"User-Agent": "tcg-suite-overlay"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except Exception as e:  # network blip, 5xx, bad JSON
            last = e
            time.sleep(0.5 * (i + 1))
    raise last


def card_key(card):
    """Stable id for a card's game text, shared by all of its reprints."""
    payload = {k: card.get(k) for k in _KEY_FIELDS}
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:12]


def _cutoff(today):
    return today - datetime.timedelta(days=int(365.25 * WINDOW_YEARS))


def _in_window(release_date, today):
    if not release_date:
        return True
    try:
        d = datetime.date.fromisoformat(str(release_date).replace("/", "-")[:10])
    except ValueError:
        return True
    return d >= _cutoff(today)


def build_index(fetch=fetch_json, today=None, progress=None):
    """Return the index dict. Raises RuntimeError if too many fetches fail."""
    today = today or datetime.date.today()
    progress = progress or (lambda **kw: None)

    progress(state="building", message="Listing sets...", done=0, total=0)
    all_sets = fetch("/sets")

    def set_detail(s):
        try:
            return fetch(f"/sets/{s['id']}")
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        details = [d for d in pool.map(set_detail, all_sets) if d]
    if not details:
        raise RuntimeError("could not load any set details")

    sets = [d for d in details if _in_window(d.get("releaseDate"), today)]
    jobs = []  # (card id, set id, set name, release date)
    for s in sets:
        for c in s.get("cards", []):
            jobs.append((c["id"], s["id"], s.get("name", s["id"]), s.get("releaseDate") or ""))

    progress(message=f"Fetching {len(jobs)} cards from {len(sets)} sets...", total=len(jobs))
    counter = {"n": 0}
    lock = threading.Lock()

    def one(job):
        cid, sid, sname, date = job
        try:
            card = fetch(f"/cards/{cid}")
        except Exception:
            card = None
        with lock:
            counter["n"] += 1
            if counter["n"] % 50 == 0:
                progress(done=counter["n"])
        return job, card

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        results = list(pool.map(one, jobs))

    failed = sum(1 for _, c in results if c is None)
    if jobs and failed / len(jobs) > MAX_FAILURE_RATE:
        raise RuntimeError(f"{failed} of {len(jobs)} card fetches failed; keeping the old index")

    cards = []
    rarity_counts = {}
    kept_sets = {}
    for (cid, sid, sname, date), card in results:
        if not card or not (card.get("legal") or {}).get("standard"):
            continue
        if not card.get("image"):
            continue
        rarity = card.get("rarity") or "Unknown"
        dex_ids = card.get("dexId") or []
        dex = dex_ids[0] if dex_ids and isinstance(dex_ids[0], int) else None   # Pokemon number, for sprites
        cards.append({
            "id": cid,
            "name": card.get("name", ""),
            "set": sid,
            "setName": sname,
            "num": card.get("localId", ""),
            "rarity": rarity,
            "mark": (card.get("regulationMark") or "").upper(),
            "image": card["image"],
            "date": date,
            "key": card_key(card),
            "dex": dex,
        })
        rarity_counts[rarity] = rarity_counts.get(rarity, 0) + 1
        kept_sets[sid] = kept_sets.get(sid, 0) + 1

    cards.sort(key=lambda c: (c["name"].lower(), c["date"], c["id"]))
    return {
        "version": INDEX_VERSION,
        "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "window_years": WINDOW_YEARS,
        "sets": kept_sets,
        "rarities": [{"name": r, "count": n} for r, n in
                     sorted(rarity_counts.items(), key=lambda kv: -kv[1])],
        "cards": cards,
    }


def _read_field(path, field):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f).get(field)
    except Exception:
        return None


def _read_generated(path):
    return _read_field(path, "generated")


def is_fresh(path, now=None):
    if _read_field(path, "version") != INDEX_VERSION:
        return False          # written by an older version of this code
    gen = _read_generated(path)
    if not gen:
        return False
    try:
        when = datetime.datetime.fromisoformat(gen)
    except ValueError:
        return False
    now = now or datetime.datetime.now(datetime.timezone.utc)
    return (now - when) < datetime.timedelta(hours=MAX_AGE_HOURS)


def write_index(path, index):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(index, f, separators=(",", ":"))
    os.replace(tmp, path)  # atomic, so the controller never reads half a file


def refresh(path, fetch=fetch_json):
    """Build and save the index. On failure the old file is left untouched."""
    with _status_lock:  # check-and-set so two refreshes can't run at once
        if STATUS["state"] == "building":
            return
        STATUS["state"] = "building"
    try:
        index = build_index(fetch=fetch, progress=set_status)
        write_index(path, index)
        set_status(state="ready", done=len(index["cards"]), total=len(index["cards"]),
                   generated=index["generated"],
                   message=f"{len(index['cards'])} Standard-legal cards indexed.")
    except Exception as e:
        old = _read_generated(path)
        set_status(state="error", generated=old,
                   message=f"Index refresh failed: {e}" + (" Using the previous index." if old else ""))


def ensure_index(path, force=False, background=True, fetch=fetch_json):
    """Called on launch: rebuild if missing or stale, without blocking the server."""
    if not force and is_fresh(path):
        set_status(state="ready", generated=_read_generated(path), message="Index is up to date.")
        return None
    set_status(generated=_read_generated(path))
    if background:
        t = threading.Thread(target=refresh, args=(path, fetch), daemon=True)
        t.start()
        return t
    refresh(path, fetch)
    return None
