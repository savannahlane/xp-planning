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


SERVED = [ROOT / "index.html", ROOT / "assets" / "dashboard.js", ROOT / "assets" / "dashboard.css"]


class NoCustomerData(unittest.TestCase):
    """The site serves index.html and assets/ (see Dockerfile). Neither may carry customer names or ARR."""

    @classmethod
    def setUpClass(cls):
        cls.text = "\n".join(f.read_text() for f in SERVED)
        cls.low = cls.text.lower()

    def test_no_account_names(self):
        rows = common.read_page()["rows"]
        csc = json.loads((ROOT / "data" / "csc_coverage.json").read_text())["accounts"]
        names = {r["acct"] for r in rows} | {a["account"] for a in csc if isinstance(a, dict) and a.get("account")}
        allowed = {n.lower() for n in json.loads((ROOT / "data" / "us_states.json").read_text())["names"].values()}
        allowed |= {t["name"].lower() for t in common.load_territories()}
        leaked = sorted(n for n in names if len(n) >= 4 and n.lower() not in allowed and n.lower() in self.low)
        self.assertEqual(leaked, [], "customer names in served files")

    def test_no_arr_figures(self):
        import re
        self.assertIsNone(re.search(r"\bARR\b", self.text), "the word ARR appears in served files")
        self.assertIsNone(re.search(r"\$\s?\d", self.text), "a dollar figure appears in served files")
        arrs = {str(int(round(r["arr"]))) for r in common.read_page()["rows"] if r["arr"] >= 10000}
        hits = sorted(a for a in arrs if re.search(r"(?<![\d.])" + a + r"(?![\d.])", self.text))
        self.assertEqual(hits, [], "an account's ARR value appears in served files")

    def test_dockerfile_copies_only_the_page(self):
        copies = [l.split()[1] for l in (ROOT / "Dockerfile").read_text().splitlines() if l.startswith("COPY")]
        self.assertEqual(sorted(copies), ["assets/", "index.html"])

    def test_page_has_no_account_payload(self):
        self.assertNotIn("const PAGE", self.text)
        self.assertNotIn('"acct":', self.text)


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


class AssetVersions(unittest.TestCase):
    def test_asset_links_carry_the_current_content_hash(self):
        import hashlib
        html = (ROOT / "index.html").read_text()
        for name in ("assets/dashboard.css", "assets/dashboard.js"):
            digest = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()[:10]
            self.assertIn(f'{name}?v={digest}"', html, f"run scripts/embed_data.py after editing {name}")


class ProposedTerritories(unittest.TestCase):
    """data/territories_proposed.json is a guess for review; these keep it honest."""

    def setUp(self):
        self.p = load("territories_proposed.json")
        self.t = self.p["territories"]
        self.states = sorted(s for s in load("us_states.json")["names"] if s != "DC")

    def count(self, book, role):
        return sum(1 for t in self.t if t["book"] == book and t["role"] == role)

    def test_headcount(self):
        self.assertEqual(self.count("state", "AE"), 14)
        self.assertEqual(self.count("state", "SAM"), 5)
        self.assertEqual(self.count("local_ent", "AE"), 13)
        self.assertEqual(self.count("local_mm", "AE"), 24)
        self.assertEqual(self.count("local_mm", "SD"), 7)
        self.assertEqual(self.count("local_mm", "Edu"), 2)

    def test_every_state_has_an_owner_in_each_set(self):
        sets = {"state AE": ("state", "AE"), "local ENT": ("local_ent", "AE"), "SMG core": ("local_mm", "AE"),
                "SMG SD": ("local_mm", "SD"), "SMG Edu": ("local_mm", "Edu")}
        for label, (book, role) in sets.items():
            covered = set()
            for t in self.t:
                if t["book"] == book and t["role"] == role and not t.get("selector"):
                    covered |= set(t["states"]) | {x["state"] for x in t.get("substates", [])}
            self.assertEqual([s for s in self.states if s not in covered], [], label)

    def test_state_ae_territories_do_not_overlap(self):
        seen = [s for t in self.t if t["book"] == "state" and t["role"] == "AE" for s in t["states"]]
        self.assertEqual(sorted(seen), self.states)

    def test_labelled_as_a_proposal_and_real_file_untouched(self):
        self.assertTrue(self.p["status"].startswith("PROPOSAL"))
        self.assertEqual(len([t for t in load("territories.json")["territories"] if t["book"] == "state"]), 13)


if __name__ == "__main__":
    unittest.main()
