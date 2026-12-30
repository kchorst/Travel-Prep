"""Apply exact product-specific reviewed source supersessions after historical overlays."""
from datetime import date
import json
from urllib.parse import urlsplit

FIELDS = {"text", "checked", "scope", "authority", "url"}

def load_entries(path):
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest["schema_version"] != 1:
        raise ValueError("Unknown maintenance overlay schema")
    seen = set()
    for entry in manifest["entries"]:
        key = (entry["product"], entry["code"], entry["id"])
        old, new = entry["before"], entry["after"]
        if key in seen or entry["product"] not in {"TP", "VB"}:
            raise ValueError(f"Duplicate/invalid maintenance key {key}")
        seen.add(key)
        changed = {k for k in old if old[k] != new.get(k)}
        urls = entry["evidence_urls"]
        if (set(old) != set(new) or not changed or changed - FIELDS
                or old["id"] != new["id"] or new["id"] != entry["id"]
                or not date.fromisoformat(old["checked"]) <= date.fromisoformat(new["checked"]) <= date.today()
                or not all(new[k].strip() for k in FIELDS)
                or new["url"] not in urls
                or not all(urlsplit(u).scheme == "https" and urlsplit(u).netloc for u in urls)):
            raise ValueError(f"Invalid maintenance evidence or immutable record fields {key}")
    return manifest["entries"]

def apply_maintenance_overlay(travel, visa, path, reverse=False):
    products = {"TP": travel, "VB": visa}
    for entry in load_entries(path):
        key = (entry["product"], entry["code"], entry["id"])
        notes = products[entry["product"]]["notes"].get(entry["code"], [])
        matches = [i for i, n in enumerate(notes) if n["id"] == entry["id"]]
        before, after = ("after", "before") if reverse else ("before", "after")
        if len(matches) != 1 or notes[matches[0]] != entry[before]:
            raise ValueError(f"Stale maintenance overlay {key}")
        notes[matches[0]] = entry[after].copy()
    return travel, visa
