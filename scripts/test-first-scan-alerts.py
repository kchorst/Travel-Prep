import csv
import json
import unittest
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def read_csv(name):
    with (root / "research" / "first-scan" / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class FirstScanAlertsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = (root / "first-scan-alerts.js").read_text(encoding="utf-8")
        cls.data = json.loads(text.removeprefix("globalThis.firstScanTravelAlerts = ").removesuffix(";\n"))
        from apply_maintenance_overlay import load_entries
        for entry in load_entries(root / "research/first-scan/maintenance-reviewed-overlay.json"):
            if entry["product"] != "TP":
                continue
            notes = cls.data["notes"][entry["code"]]
            matches = [i for i, n in enumerate(notes) if n["id"] == entry["id"]]
            if len(matches) != 1 or notes[matches[0]] != entry["after"]:
                raise ValueError(f"Missing exact maintenance entry {entry['id']}")
            notes[matches[0]] = entry["before"]
        cls.findings = {row["finding_id"]: row for row in read_csv("findings.csv")}
        cls.coverage = {row["destination_id"]: row for row in read_csv("coverage.csv")}
        manifest = root / "research" / "first-scan" / "cross-app-source-supersessions.json"
        reviews = json.loads(manifest.read_text(encoding="utf-8"))["supersessions"] if manifest.exists() else []
        cls.supersessions = {(r["code"], r["id"]): r for r in reviews}
        manifest = root / "research" / "first-scan" / "urgent-entry-source-rechecks.json"
        rechecks = json.loads(manifest.read_text())["rechecks"]
        cls.rechecks = {(r["code"], r["id"]): r for r in rechecks}
        regional = root / "research" / "first-scan" / "ecowas-reviewed-regional-overlay.json"
        from apply_ecowas_overlay import EXPECTED_SHA256
        import hashlib
        raw = regional.read_bytes()
        if hashlib.sha256(raw).hexdigest() != EXPECTED_SHA256:
            raise ValueError("Regional review manifest hash mismatch")
        entries = json.loads(raw)["entries"]
        cls.regional = {(e["code"], e["after"]["id"]): e for e in entries}
        if len(cls.regional) != 48:
            raise ValueError("Unexpected regional review count")
        if len(cls.supersessions) != len(reviews):
            raise ValueError("Duplicate cross-app supersession")

    def test_destinations_and_partial_statuses_preserved(self):
        self.assertEqual(set(self.data["destinations"]), set(self.coverage))
        self.assertEqual(len(self.data["destinations"]), 275)
        for key, destination in self.data["destinations"].items():
            self.assertEqual(destination["scanStatus"], self.coverage[key]["scan_status"])
            self.assertEqual(destination["openChecks"], int(self.coverage[key]["unverified_rows_without_findings"]))

    def test_alerts_keep_scope_source_and_dates(self):
        seen = set()
        for destination, notes in self.data["notes"].items():
            for note in notes:
                self.assertNotIn(note["id"], seen)
                seen.add(note["id"])
                key = (destination, note["id"])
                if key in self.regional:
                    review = self.regional[key]
                    self.assertEqual(note, review["after"])
                    # Every affected historical row must remain exactly represented
                    # by the preserved registry, including VB-only transition rows.
                    for previous in review["before"]["TP"] + review["before"]["VB"]:
                        old = self.findings[previous["id"]]
                        self.assertEqual(old["destination_id"], destination)
                        self.assertEqual(old["category"], previous["category"])
                        self.assertEqual(old["phase"], previous["phase"])
                        self.assertEqual(old["finding"], previous["text"])
                        self.assertEqual(old["jurisdiction_scope"], previous["scope"])
                        self.assertEqual(old["official_or_government_url"], previous["url"])
                        self.assertEqual(old["source_date_checked"], previous["checked"])
                        self.assertEqual(old["research_format"], previous["format"])
                    continue
                finding = self.findings[note["id"]]
                self.assertEqual(finding["destination_id"], destination)
                key = (destination, note["id"])
                if key in self.rechecks:
                    review = self.rechecks[key]
                    self.assertEqual(review["historical_row"], finding)
                    self.assertIsNone(review["before"]["TP"])
                    self.assertEqual(review["routing"], ["TP", "VB"])
                    self.assertEqual(note, review["after"])
                    continue
                if key in self.supersessions:
                    review = self.supersessions[key]
                    self.assertEqual(review["historical_row"], finding)
                    self.assertEqual(review["routing"], ["TP", "VB"])
                    self.assertEqual(review["before"]["TP"]["scope"], finding["jurisdiction_scope"])
                    self.assertEqual(review["before"]["TP"]["url"], finding["official_or_government_url"])
                    self.assertEqual(review["before"]["TP"]["checked"], finding["source_date_checked"])
                    self.assertEqual(review["before"]["TP"]["text"], finding["finding"])
                    self.assertEqual(note, review["after"])
                    self.assertEqual(note["format"], finding["research_format"])
                    continue
                self.assertEqual(note["scope"], finding["jurisdiction_scope"])
                self.assertEqual(note["url"], finding["official_or_government_url"])
                self.assertEqual(note["checked"], finding["source_date_checked"])
                self.assertEqual(note["format"], finding["research_format"])
                if finding["evidence_status"] == "conflicting_authority_guidance":
                    self.assertIn("Sources conflict", note["text"])
                else:
                    self.assertEqual(note["text"], finding["finding"])

        for destination, fid in self.regional:
            self.assertIn(fid, seen)
        for destination, fid in set(self.supersessions) | set(self.rechecks):
            self.assertIn(fid, seen)
            self.assertEqual(self.findings[fid]["destination_id"], destination)

    def test_special_places_and_global_aviation_remain_separate(self):
        galapagos = self.data["notes"]["X-GAL"]
        self.assertTrue(any("biosecurity inspection" in note["text"] for note in galapagos))
        self.assertTrue(all(note["scope"] for note in self.data["notes"]["X-ASH"]))
        self.assertIn("GLOBAL-AVIATION", self.data["notes"])
        self.assertNotEqual(self.data["destinations"]["X-SHT"]["scanStatus"], "")


if __name__ == "__main__":
    unittest.main()
