#!/usr/bin/env python3
"""Reject resource and vehicle records that fail the collection contract.

Schema validation checks types and enums. This script checks the intake
rules that keep the library findable and educational:

- the filename stem equals the record id
- the id prefix matches the country (``global`` uses ``gl``)
- resource URLs are https and are not duplicated
- country codes are lowercase ISO alpha-2, ``global``, or ``africa``
- a vehicle ``docs_path`` points at a real page under ``docs/``
- titles and access sentences do not recommend a product

Coverage gaps (a country with no central-bank link, a topic with no
records) are reported on the generated access page. They are not errors:
a missing link is unfinished collection, not a broken record.
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
RESOURCES_DIR = ROOT / "data" / "resources"
VEHICLES_DIR = ROOT / "data" / "vehicles"
DOCS_DIR = ROOT / "docs"
SKIP_NAMES = {"_index.yaml", "_template.yaml"}
SKIP_PARTS = {"examples"}

# Recommendation language. Educational warnings ("not tax advice") stay allowed.
BANNED_PHRASES = (
    "you should buy",
    "you should invest",
    "you should sell",
    "we recommend",
    "guaranteed return",
    "best product",
    "open an account",
)


def iter_records(directory: Path):
    if not directory.exists():
        return
    for path in sorted(directory.rglob("*.yaml")) + sorted(directory.rglob("*.yml")):
        if path.name in SKIP_NAMES or SKIP_PARTS & set(path.parts):
            continue
        yield path


def load(path: Path) -> dict:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        return {}
    return data if isinstance(data, dict) else {}


def display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return path.name


def expected_prefix(country: str) -> str:
    code = country.strip().lower()
    if code == "global":
        return "gl"
    return code


def country_ok(country: object) -> bool:
    if not isinstance(country, str):
        return False
    if country in {"global", "africa"}:
        return True
    return len(country) == 2 and country.isalpha() and country.islower()


def advice_hits(text: str) -> list[str]:
    folded = text.casefold()
    return [phrase for phrase in BANNED_PHRASES if phrase in folded]


def normalize_url(url: str) -> str:
    return url.strip().rstrip("/")


def resource_errors(path: Path, data: dict) -> list[str]:
    errors: list[str] = []
    rel = display_path(path)
    record_id = str(data.get("id") or "")
    if path.stem != record_id:
        errors.append(f"{rel}: filename {path.stem!r} does not match id {record_id!r}")
    country = data.get("country")
    if not country_ok(country):
        errors.append(f"{rel}: country {country!r} must be lowercase ISO alpha-2, 'global', or 'africa'")
    elif record_id and not record_id.startswith(expected_prefix(str(country)) + "-"):
        errors.append(
            f"{rel}: id {record_id!r} must start with {expected_prefix(str(country)) + '-'!r}"
        )
    url = data.get("url")
    if not isinstance(url, str) or not url.startswith("https://"):
        errors.append(f"{rel}: url must start with https://")
    use_for = data.get("use_for")
    if not isinstance(use_for, str) or not use_for.strip():
        errors.append(f"{rel}: missing use_for")
    blob = " ".join(str(data.get(key) or "") for key in ("title", "use_for", "notes"))
    for phrase in advice_hits(blob):
        errors.append(f"{rel}: recommendation language {phrase!r}")
    return errors


def vehicle_errors(path: Path, data: dict) -> list[str]:
    errors: list[str] = []
    rel = display_path(path)
    record_id = str(data.get("id") or "")
    if path.stem != record_id:
        errors.append(f"{rel}: filename {path.stem!r} does not match id {record_id!r}")
    country = data.get("country")
    if not country_ok(country) or country in {"global", "africa"}:
        errors.append(f"{rel}: country {country!r} must be a lowercase ISO alpha-2 code")
    elif record_id and not record_id.startswith(expected_prefix(str(country)) + "-"):
        errors.append(
            f"{rel}: id {record_id!r} must start with {expected_prefix(str(country)) + '-'!r}"
        )
    docs_path = data.get("docs_path")
    if isinstance(docs_path, str) and docs_path.strip():
        page = DOCS_DIR / docs_path
        if not page.is_file():
            errors.append(f"{rel}: docs_path {docs_path!r} is not a file under docs/")
    url = data.get("official_url")
    if isinstance(url, str) and url and not url.startswith("https://"):
        errors.append(f"{rel}: official_url must start with https://")
    blob = " ".join(
        str(data.get(key) or "") for key in ("name", "suitability_notes", "risk_notes", "literacy_angle")
    )
    for phrase in advice_hits(blob):
        errors.append(f"{rel}: recommendation language {phrase!r}")
    return errors


def duplicate_url_errors(records: list[tuple[Path, dict]]) -> list[str]:
    seen: dict[str, str] = {}
    errors: list[str] = []
    for path, data in records:
        url = data.get("url")
        if not isinstance(url, str):
            continue
        key = normalize_url(url)
        rel = display_path(path)
        if key in seen:
            errors.append(f"{rel}: duplicate url {url} (also {seen[key]})")
        else:
            seen[key] = rel
    return errors


def main() -> int:
    errors: list[str] = []
    resources: list[tuple[Path, dict]] = []
    for path in iter_records(RESOURCES_DIR):
        data = load(path)
        if not data:
            errors.append(f"{display_path(path)}: could not read a mapping")
            continue
        resources.append((path, data))
        errors.extend(resource_errors(path, data))
    errors.extend(duplicate_url_errors(resources))

    vehicle_count = 0
    for path in iter_records(VEHICLES_DIR):
        data = load(path)
        if not data:
            errors.append(f"{display_path(path)}: could not read a mapping")
            continue
        vehicle_count += 1
        errors.extend(vehicle_errors(path, data))

    if errors:
        print("Collection check failed:", file=sys.stderr)
        for line in errors:
            print(f"  - {line}", file=sys.stderr)
        return 1

    print(f"OK: collection check passed for {len(resources)} resource(s) and {vehicle_count} vehicle(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
