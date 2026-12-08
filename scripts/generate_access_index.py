#!/usr/bin/env python3
"""Generate docs/resources/access.md — a static find-a-source index.

Readers who do not use the JavaScript explorer still need a way to reach
the right official page. This page groups the same YAML records by the
question (topic) and by country, and prints each record's ``use_for``
sentence. It also lists collection gaps: topics with no link, and source
roles a country does not yet have in the library.

Nothing here is invented. Counts and sentences come from the records and
from the vehicle pages already in ``docs/vehicles/``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
RESOURCES_DIR = ROOT / "data" / "resources"
VEHICLES_DIR = ROOT / "data" / "vehicles"
DOCS_VEHICLES_DIR = ROOT / "docs" / "vehicles"
SCHEMA = ROOT / "data" / "schemas" / "resource.schema.json"
OUT = ROOT / "docs" / "resources" / "access.md"
SKIP_NAMES = {"_index.yaml", "_template.yaml"}
SKIP_PARTS = {"examples"}

COUNTRY_LABELS: dict[str, str] = {
    "br": "Brazil",
    "ca": "Canada",
    "cn": "China",
    "de": "Germany",
    "eg": "Egypt",
    "fr": "France",
    "gb": "United Kingdom",
    "gh": "Ghana",
    "global": "Global",
    "in": "India",
    "it": "Italy",
    "jp": "Japan",
    "ke": "Kenya",
    "ng": "Nigeria",
    "us": "United States",
    "za": "South Africa",
}

SOURCE_LABELS: dict[str, str] = {
    "central-bank": "Central bank",
    "securities-regulator": "Securities regulator",
    "treasury": "Treasury",
    "ministry": "Ministry",
    "government-portal": "Government portal",
    "ngo": "NGO",
    "multilateral": "Multilateral",
    "university": "University",
    "other-public": "Other public body",
}

# Question order for household readers. Every schema topic has a label.
TOPIC_LABELS: dict[str, str] = {
    "emergency-fund": "Emergency savings",
    "budgeting": "Budgeting",
    "savings": "Savings",
    "banking": "Banking and deposits",
    "debt": "Debt",
    "scams": "Scams and unregulated schemes",
    "inflation": "Inflation",
    "women": "Women and household money",
    "mobile-money": "Mobile money",
    "pensions": "Pensions",
    "insurance": "Insurance",
    "remittances": "Remittances",
    "investing-basics": "Investing basics",
    "financial-literacy": "Financial education",
    "regulation": "Regulators and rules",
}

# Prose that already teaches the question, linked beside the official sources.
TOPIC_READING: dict[str, tuple[str, str]] = {
    "emergency-fund": ("Emergency savings", "../guides/emergency-savings.md"),
    "savings": ("Emergency savings", "../guides/emergency-savings.md"),
    "inflation": ("Inflation and capital preservation", "../guides/inflation-capital-preservation.md"),
    "scams": ("Spotting unregulated schemes", "../guides/spotting-unregulated-schemes.md"),
    "women": ("Woman-led household pathway", "../pathways/woman-led-household.md"),
    "financial-literacy": ("Guides", "../guides/index.md"),
}

AUDIENCE_LABELS: dict[str, str] = {
    "women": "Women",
    "low-income": "Low-income households",
    "rural": "Rural readers",
    "gig": "Gig workers",
    "urban": "Urban readers",
}

ROLE_COLUMNS = (
    "central-bank",
    "securities-regulator",
    "treasury",
    "ministry",
    "government-portal",
)

HEADER = """---
title: Find a source
description: Official links by question and by country, each with what to open it for
status: published
---

# Find a source

!!! warning "Educational only"
    This page is for financial literacy. It is **not** personalized advice,
    an offer to sell, or a recommendation to buy, sell, or hold any product.
    Rules differ by country; verify with official sources in your jurisdiction.

This page is **generated** from the YAML records under `data/resources/`.
Do not edit it by hand. After a record change, run `make catalog`
(or `python3 scripts/generate_access_index.py`).

Each row's **What to open it for** sentence is stored on the record as
`use_for`. It says which official page to open. It does not state a rate,
a coverage limit, or a product to choose. Read the figure on the official
site. The Checked column is the date this library last opened the link.

The [resource catalog](catalog.md) is the same records in compact country
tables. [Explore and tools](tools.md) filters them when JavaScript is
available. [How links are collected](collection.md) is the intake rule
for a new record.

"""


def iter_resource_paths() -> list[Path]:
    paths: list[Path] = []
    if not RESOURCES_DIR.exists():
        return paths
    for path in sorted(RESOURCES_DIR.rglob("*.yaml")) + sorted(RESOURCES_DIR.rglob("*.yml")):
        if path.name in SKIP_NAMES or SKIP_PARTS & set(path.parts):
            continue
        paths.append(path)
    return paths


def load_record(path: Path) -> dict | None:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        return None
    return data if isinstance(data, dict) else None


def escape_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def country_label(code: str) -> str:
    return COUNTRY_LABELS.get(code, code.upper())


def source_label(code: str) -> str:
    return SOURCE_LABELS.get(code, code.replace("-", " ").title())


def heading(tag: str, anchor: str, text: str) -> str:
    return f'<{tag} id="{anchor}">{text}</{tag}>\n'


def docs_coverage() -> dict[str, int]:
    coverage: dict[str, int] = {}
    if DOCS_VEHICLES_DIR.exists():
        for country_dir in sorted(DOCS_VEHICLES_DIR.iterdir()):
            if country_dir.is_dir():
                pages = [p for p in country_dir.glob("*.md") if p.name != "index.md"]
                coverage[country_dir.name] = len(pages)
    return coverage


def vehicle_yaml_counts() -> dict[str, int]:
    counts: dict[str, int] = {}
    if not VEHICLES_DIR.exists():
        return counts
    for path in sorted(VEHICLES_DIR.glob("*.yaml")) + sorted(VEHICLES_DIR.glob("*.yml")):
        if path.name in SKIP_NAMES:
            continue
        data = load_record(path) or {}
        code = data.get("country")
        if isinstance(code, str):
            counts[code] = counts.get(code, 0) + 1
    return counts


def schema_topics() -> list[str]:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    return list(schema["properties"]["topics"]["items"]["enum"])


def sort_countries(codes: list[str]) -> list[str]:
    return sorted(codes, key=lambda code: (code != "global", country_label(code)))


def render_rows(records: list[dict], columns: list[str]) -> str:
    header = "| " + " | ".join(columns) + " |"
    rule = "| " + " | ".join("---" for _ in columns) + " |"
    lines = [header, rule]
    for rec in records:
        title = f"[{escape_cell(rec.get('title') or rec.get('id') or '')}]({rec.get('url')})"
        use_for = escape_cell(rec.get("use_for") or "—")
        checked = rec.get("last_checked") or "—"
        cells = {
            "Source": title,
            "Country": escape_cell(country_label(str(rec.get("country") or ""))),
            "Type": escape_cell(source_label(str(rec.get("source_type") or ""))),
            "What to open it for": use_for,
            "Checked": str(checked),
        }
        lines.append("| " + " | ".join(cells[col] for col in columns) + " |")
    return "\n".join(lines) + "\n"


def build_markdown(
    records: list[dict],
    vehicle_docs: dict[str, int],
    vehicle_yaml: dict[str, int],
    topics_in_schema: list[str],
) -> str:
    by_country: dict[str, list[dict]] = {}
    by_topic: dict[str, list[dict]] = {}
    by_audience: dict[str, list[dict]] = {}
    for rec in records:
        code = str(rec.get("country") or "unknown")
        by_country.setdefault(code, []).append(rec)
        for topic in rec.get("topics") or []:
            by_topic.setdefault(str(topic), []).append(rec)
        for audience in rec.get("audience") or []:
            if audience == "general":
                continue
            by_audience.setdefault(str(audience), []).append(rec)

    for rows in by_country.values():
        rows.sort(key=lambda rec: (source_label(str(rec.get("source_type") or "")), (rec.get("title") or "").lower()))
    for rows in list(by_topic.values()) + list(by_audience.values()):
        rows.sort(key=lambda rec: (country_label(str(rec.get("country") or "")), (rec.get("title") or "").lower()))

    topic_order = [topic for topic in TOPIC_LABELS if topic in by_topic]
    topic_order += sorted(set(by_topic) - set(topic_order))

    parts = [HEADER, heading("h2", "by-question", "By question"), "\n"]
    parts.append(
        "Pick the question, then open the official page. A record can appear\n"
        "under more than one question when its topics say so.\n\n"
    )
    parts.append("| Question | Records |\n| --- | ---: |\n")
    for topic in topic_order:
        label = TOPIC_LABELS.get(topic, topic)
        parts.append(f"| [{label}](#topic-{topic}) | {len(by_topic[topic])} |\n")
    parts.append("\n")

    question_columns = ["Source", "Country", "What to open it for", "Checked"]
    for topic in topic_order:
        label = TOPIC_LABELS.get(topic, topic)
        parts.append(heading("h3", f"topic-{topic}", label))
        parts.append("\n")
        reading = TOPIC_READING.get(topic)
        if reading:
            parts.append(f"Library guide: [{reading[0]}]({reading[1]}).\n\n")
        parts.append(render_rows(by_topic[topic], question_columns))
        parts.append("\n")

    parts.append(heading("h2", "by-country", "By country"))
    parts.append("\n")
    parts.append(
        "Open the country you live in, or the one you are teaching. "
        "Vehicle pages explain a *type* of savings or investment. "
        "The links below are the official publishers.\n\n"
    )
    parts.append("| Country | Records | Vehicle pages |\n| --- | ---: | --- |\n")
    for code in sort_countries(list(by_country)):
        label = country_label(code)
        pages = vehicle_docs.get(code)
        if pages:
            vehicle_cell = f"[{pages} pages](../vehicles/{code}/index.md)"
        elif code == "global":
            vehicle_cell = "Cross-country sources"
        else:
            vehicle_cell = "—"
        parts.append(f"| [{label}](#{code}) | {len(by_country[code])} | {vehicle_cell} |\n")
    parts.append("\n")

    country_columns = ["Source", "Type", "What to open it for", "Checked"]
    for code in sort_countries(list(by_country)):
        label = country_label(code)
        parts.append(heading("h3", code, f"{label} (`{code}`)"))
        parts.append("\n")
        if code in vehicle_docs:
            parts.append(f"Vehicle pages: [{label}](../vehicles/{code}/index.md).\n\n")
        elif code == "global":
            parts.append("These publishers are not a single country's regulator.\n\n")
        parts.append(render_rows(by_country[code], country_columns))
        parts.append("\n")

    focus = [aud for aud in AUDIENCE_LABELS if aud in by_audience]
    if focus:
        parts.append(heading("h2", "by-audience", "Tagged audiences"))
        parts.append("\n")
        parts.append(
            "Most official homepages are tagged `general`, because the page\n"
            "is public rather than written for one group. The lists below are\n"
            "the records a curator tagged for a specific audience. A tag is\n"
            "not a statement that the page is the best source for that person.\n\n"
        )
        audience_columns = ["Source", "Country", "What to open it for", "Checked"]
        for aud in focus:
            parts.append(heading("h3", f"audience-{aud}", AUDIENCE_LABELS[aud]))
            parts.append("\n")
            parts.append(render_rows(by_audience[aud], audience_columns))
            parts.append("\n")

    parts.append(heading("h2", "collection-gaps", "Collection gaps"))
    parts.append("\n")
    parts.append(
        "A zero means this library does not yet hold a checked link of that\n"
        "kind. It does not mean the country has no such institution.\n"
        "Machine-readable vehicle YAML is still a subset of the prose pages.\n"
        "See [How links are collected](collection.md) to add a record.\n\n"
    )
    role_headers = [SOURCE_LABELS[role] for role in ROLE_COLUMNS]
    parts.append(
        "| Country | "
        + " | ".join(role_headers)
        + " | Vehicle pages | Vehicle YAML |\n| --- | "
        + " | ".join("---:" for _ in ROLE_COLUMNS)
        + " | ---: | ---: |\n"
    )
    gap_codes = sort_countries(sorted(set(by_country) | set(vehicle_docs) | set(vehicle_yaml)))
    for code in gap_codes:
        if code == "global":
            continue
        counts = {role: 0 for role in ROLE_COLUMNS}
        for rec in by_country.get(code, []):
            role = rec.get("source_type")
            if role in counts:
                counts[str(role)] += 1
        role_cells = " | ".join(str(counts[role]) for role in ROLE_COLUMNS)
        parts.append(
            f"| {country_label(code)} | {role_cells} | "
            f"{vehicle_docs.get(code, 0)} | {vehicle_yaml.get(code, 0)} |\n"
        )
    parts.append("\n")

    missing_topics = [topic for topic in topics_in_schema if topic not in by_topic]
    thin_topics = [topic for topic in topics_in_schema if len(by_topic.get(topic, [])) in {1, 2}]
    if missing_topics or thin_topics:
        parts.append(heading("h3", "thin-topics", "Topics still thin"))
        parts.append("\n")
        if missing_topics:
            labels = ", ".join(TOPIC_LABELS.get(topic, topic) for topic in missing_topics)
            parts.append(
                f"No curated link is filed under: {labels}. "
                "Guides may still discuss the idea in prose.\n\n"
            )
        if thin_topics:
            bits = [
                f"{TOPIC_LABELS.get(topic, topic)} ({len(by_topic.get(topic, []))})"
                for topic in thin_topics
            ]
            parts.append("Topics with only one or two links: " + ", ".join(bits) + ".\n\n")

    yaml_countries = sorted(vehicle_yaml, key=country_label)
    prose_only = sorted(set(vehicle_docs) - set(vehicle_yaml), key=country_label)
    if prose_only:
        names = ", ".join(country_label(code) for code in prose_only)
        held = ", ".join(country_label(code) for code in yaml_countries) or "none"
        parts.append(
            f"Vehicle YAML records currently cover {held}.\n"
            f"Prose vehicle pages without a YAML record: {names}.\n"
        )

    parts.append(
        "\nSee also the [resource catalog](catalog.md) and "
        "[Contributing](../contributing.md).\n"
    )
    return "".join(parts)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit 1 if access.md would change (for CI).",
    )
    args = parser.parse_args()

    records: list[dict] = []
    for path in iter_resource_paths():
        data = load_record(path)
        if not data:
            print(f"ERROR: could not load {path}", file=sys.stderr)
            return 1
        records.append(data)
    records.sort(key=lambda rec: rec.get("id", ""))
    content = build_markdown(records, docs_coverage(), vehicle_yaml_counts(), schema_topics())

    if args.check:
        if not OUT.exists():
            print(f"ERROR: missing {OUT.relative_to(ROOT)} — run generate_access_index.py", file=sys.stderr)
            return 1
        if OUT.read_text(encoding="utf-8") != content:
            print("ERROR: access.md is out of date — run make catalog", file=sys.stderr)
            return 1
        print("OK: access.md is up to date.")
        return 0

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(content, encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)} ({len(records)} records).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
