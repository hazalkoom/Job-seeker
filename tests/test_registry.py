import csv
import re
from pathlib import Path
from app.config import _load_ats_registry
from app.sources import PROVIDERS


def _rows():
    with Path("data/ats_companies.csv").open(newline="") as stream:
        return list(csv.DictReader(stream))


def test_registry_has_no_duplicate_tenants_or_unregistered_adapters():
    rows = _rows()
    keys = [(row["ats"], row["slug"].casefold()) for row in rows]
    assert len(keys) == len(set(keys))
    assert all(row["ats"] in dict(PROVIDERS) and row["company"].strip() for row in rows)
    assert all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", row["slug"]) for row in rows)


def test_verified_egyptian_tenants_are_loaded_by_their_actual_adapters():
    assert ("Money Fellows", "moneyfellows") in _load_ats_registry("pinpoint")
    assert ("Tabby", "tabby") in _load_ats_registry("pinpoint")
    assert ("inDrive", "indrive") in _load_ats_registry("pinpoint")
    assert ("Property Finder", "propertyfinder") in _load_ats_registry("teamtailor")
    assert ("Incision", "incision") in _load_ats_registry("teamtailor")
    assert ("PetroApp", "petroapp") in _load_ats_registry("workable")
