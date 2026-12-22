import datetime
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import card_index as ci

TODAY = datetime.date(2026, 12, 20)


def make_fake(cards, sets):
    """cards: {id: detail dict}; sets: {id: {name, releaseDate, cards:[ids]}}"""
    def fetch(path):
        if path == "/sets":
            return [{"id": sid} for sid in sets]
        if path.startswith("/sets/"):
            sid = path.split("/")[2]
            s = sets[sid]
            return {"id": sid, "name": s["name"], "releaseDate": s.get("releaseDate"),
                    "cards": [{"id": c} for c in s["cards"]]}
        if path.startswith("/cards/"):
            cid = path.split("/")[2]
            if cid not in cards:
                raise RuntimeError("404")
            return cards[cid]
        raise RuntimeError("bad path " + path)
    return fetch


def card(cid, name, rarity="Common", legal=True, image="https://x/img", **kw):
    d = {"id": cid, "name": name, "rarity": rarity, "localId": cid.split("-")[1],
         "legal": {"standard": legal}, "regulationMark": "h", "image": image,
         "category": "Pokemon", "hp": 60, "attacks": [{"name": "Tackle", "damage": 10}]}
    d.update(kw)
    return d


class IndexTests(unittest.TestCase):
    def test_only_standard_legal_and_with_images(self):
        cards = {"a-1": card("a-1", "Pidgey"),
                 "a-2": card("a-2", "Rattata", legal=False),
                 "a-3": card("a-3", "Zubat", image=None)}
        sets = {"a": {"name": "A", "releaseDate": "2025-01-01", "cards": list(cards)}}
        idx = ci.build_index(fetch=make_fake(cards, sets), today=TODAY)
        self.assertEqual([c["name"] for c in idx["cards"]], ["Pidgey"])
        self.assertEqual(idx["cards"][0]["mark"], "H")  # upper-cased

    def test_old_sets_skipped_undated_sets_kept(self):
        cards = {"old-1": card("old-1", "Oldie"), "new-1": card("new-1", "Newbie"),
                 "und-1": card("und-1", "Undated")}
        sets = {"old": {"name": "Old", "releaseDate": "2019-05-01", "cards": ["old-1"]},
                "new": {"name": "New", "releaseDate": "2026-05-01", "cards": ["new-1"]},
                "und": {"name": "Und", "cards": ["und-1"]}}
        idx = ci.build_index(fetch=make_fake(cards, sets), today=TODAY)
        self.assertEqual(sorted(c["name"] for c in idx["cards"]), ["Newbie", "Undated"])

    def test_reprints_share_a_key_but_different_cards_do_not(self):
        cards = {"a-1": card("a-1", "Pikachu"),
                 "b-1": card("b-1", "Pikachu"),                       # reprint
                 "b-2": card("b-2", "Pikachu", attacks=[{"name": "Zap", "damage": 30}])}
        sets = {"a": {"name": "A", "releaseDate": "2025-01-01", "cards": ["a-1"]},
                "b": {"name": "B", "releaseDate": "2026-01-01", "cards": ["b-1", "b-2"]}}
        idx = ci.build_index(fetch=make_fake(cards, sets), today=TODAY)
        keys = {c["id"]: c["key"] for c in idx["cards"]}
        self.assertEqual(keys["a-1"], keys["b-1"])
        self.assertNotEqual(keys["a-1"], keys["b-2"])

    def test_dex_number_is_indexed_for_pokemon_only(self):
        cards = {"a-1": card("a-1", "Pikachu", dexId=[25]),
                 "a-2": card("a-2", "Professor's Research", category="Trainer")}
        sets = {"a": {"name": "A", "releaseDate": "2025-01-01", "cards": list(cards)}}
        idx = ci.build_index(fetch=make_fake(cards, sets), today=TODAY)
        dex = {c["id"]: c["dex"] for c in idx["cards"]}
        self.assertEqual(dex["a-1"], 25)
        self.assertIsNone(dex["a-2"])

    def test_too_many_failures_aborts(self):
        ids = [f"a-{i}" for i in range(20)]
        cards = {i: card(i, "X") for i in ids[:10]}  # half 404
        sets = {"a": {"name": "A", "releaseDate": "2025-01-01", "cards": ids}}
        with self.assertRaises(RuntimeError):
            ci.build_index(fetch=make_fake(cards, sets), today=TODAY)

    def test_failed_refresh_keeps_old_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "card_index.json")
            ci.write_index(path, {"generated": "2020-01-01T00:00:00+00:00", "cards": []})
            def boom(_): raise RuntimeError("offline")
            ci.set_status(state="idle")
            ci.refresh(path, fetch=boom)
            self.assertEqual(ci.get_status()["state"], "error")
            self.assertEqual(json.load(open(path))["generated"], "2020-01-01T00:00:00+00:00")

    def test_freshness(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "i.json")
            self.assertFalse(ci.is_fresh(path))
            now = datetime.datetime.now(datetime.timezone.utc)
            ci.write_index(path, {"generated": now.isoformat(), "version": ci.INDEX_VERSION, "cards": []})
            self.assertTrue(ci.is_fresh(path))
            self.assertFalse(ci.is_fresh(path, now=now + datetime.timedelta(hours=25)))

    def test_index_from_an_older_format_is_rebuilt(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "i.json")
            now = datetime.datetime.now(datetime.timezone.utc)
            ci.write_index(path, {"generated": now.isoformat(), "version": ci.INDEX_VERSION - 1, "cards": []})
            self.assertFalse(ci.is_fresh(path))          # recent, but the wrong format
            ci.write_index(path, {"generated": now.isoformat(), "cards": []})   # no version at all (the original v1 files)
            self.assertFalse(ci.is_fresh(path))


if __name__ == "__main__":
    unittest.main()
