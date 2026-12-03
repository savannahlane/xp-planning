#!/usr/bin/env python3
"""Invariant checks on the generated data. Run after scripts/build_all.py:

    python3 -m unittest discover -s tests -v

These test the data shape and the join and validation rules; they do not test the page.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import common  # noqa: E402

BOOKS = {"state", "local_ent", "local_mm", "federal"}
TYPES = {"geographic", "named_accounts"}


def load(name):
    return json.loads((ROOT / "data" / name).read_text())


class Territories(unittest.TestCase):
    def test_schema(self):
        terrs = load("territories.json")["territories"]
        ids = [t["id"] for t in terrs]
        self.assertEqual(len(ids), len(set(ids)), "duplicate territory ids")
        for t in terrs:
            self.assertIn(t["book"], BOOKS, t["id"])
            self.assertIn(t["type"], TYPES, t["id"])
            self.assertTrue(t["name"], t["id"])
            self.assertIsInstance(t["states"], list, t["id"])
            if t["type"] == "named_accounts":
                self.assertIn("selector", t, t["id"])

    def test_no_state_twice_in_one_territory(self):
        for t in load("territories.json")["territories"]:
            self.assertEqual(len(t["states"]), len(set(t["states"])), t["id"])

    def test_dc_is_federal(self):
        terrs = load("territories.json")["territories"]
        owners = [t["id"] for t in terrs if "DC" in t["states"]]
        self.assertEqual(owners, ["fed"])


class Csc(unittest.TestCase):
    def test_every_row_has_the_documented_shape(self):
        d = load("csc_coverage.json")
        self.assertEqual(d["shape_check"]["deviants"], [])
        self.assertEqual(d["shape_check"]["rows_read"], d["shape_check"]["rows_valid"])


class Join(unittest.TestCase):
    def test_one_to_one(self):
        m = load("csc_xp_joined.json")["matches"]
        self.assertEqual(len(m), len({(x["acct"], x["state"]) for x in m}))
        self.assertEqual(len(m), len({(x["csc_account"], x["csc_state"], x["seat_id"]) for x in m}))

    def test_same_state_and_no_fuzzy_basis(self):
        for x in load("csc_xp_joined.json")["matches"]:
            self.assertEqual(x["state"], x["csc_state"])
            self.assertIn(x["match"], {"exact", "normalized", "override"})

    def test_xp_arr_is_not_overwritten(self):
        rows = {(r["acct"], r["state"]): r for r in common.read_page()["rows"]}
        for x in load("csc_xp_joined.json")["matches"]:
            self.assertEqual(x["xp_arr"], rows[(x["acct"], x["state"])]["arr"])


class Validation(unittest.TestCase):
    def test_every_account_has_exactly_one_status(self):
        rows = common.read_page()["rows"]
        for r in rows:
            self.assertIn(r["mstat"], {"ok", "none", "ambiguous", "substate_unassigned", "no_state", "no_book"}, r["acct"])
            self.assertEqual(bool(r["mterr"]), r["mstat"] == "ok", r["acct"])

    def test_validation_report_lists_the_known_conflicts(self):
        v = load("validation.json")
        by_id = {c["id"]: c for c in v["checks"]}
        self.assertEqual(by_id["coverage_gap_state"]["status"], "fail")
        self.assertIn("OH", json.dumps(v["duplicate_states"]))
        self.assertEqual(len(v["failing"]), sum(c["status"] == "fail" for c in v["checks"]))

    def test_federal_and_dc(self):
        for r in common.read_page()["rows"]:
            if r["state"] == "DC":
                self.assertEqual(r["book"], "federal", r["acct"])


if __name__ == "__main__":
    unittest.main()
