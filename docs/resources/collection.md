---
title: How links are collected
description: Intake rules for a curated official resource record
status: published
last_reviewed: "2026-12-07"
---

# How links are collected

!!! warning "Educational only"
    This page is for financial literacy. It is **not** personalized advice,
    an offer to sell, or a recommendation to buy, sell, or hold any product.
    Rules differ by country; verify with official sources in your jurisdiction.

A resource record is a checked pointer to someone else's official page.
It stores who published the page, which question it serves, and what a
reader opens it to learn. It does not store rates, coverage limits, or
a recommendation.

Readers meet these records on [Find a source](access.md) and in the
[resource catalog](catalog.md).

## What to record

Copy [`data/resources/_template.yaml`](https://github.com/ananddw24/safe_investment_researcher/blob/main/data/resources/_template.yaml).
The filename must be `<id>.yaml`.

| Field | What it must say |
| --- | --- |
| `id` | `{country}-{slug}`, lowercase. `global` records use the prefix `gl`. |
| `title` | The publisher's name. Spell out an acronym when the short form is opaque. |
| `url` | An `https://` page a reader should open. One URL per record. |
| `country` | ISO 3166-1 alpha-2, lowercase, or `global`. |
| `language` | A BCP 47 tag such as `en`. |
| `topics` | Only topics the page actually serves. Values come from the schema enum. |
| `audience` | `general`, unless the page is specifically for low-income households, women, gig workers, or rural readers. |
| `source_type` | The publisher's role, from the schema enum. |
| `use_for` | One sentence, 40–280 characters, saying what to open the page to read. |
| `last_checked` | The date you opened the page, `YYYY-MM-DD`. Bump it only after a new check. |
| `notes` | Optional caveat, such as "aggregator — confirm the primary notice". |

`use_for` is access guidance. It names the page and the kind of material
on it. It does not tell a person what to buy, and it does not quote a
rate, a limit, or a tax figure. Those belong on the official page, because
they change.

## What a record must not do

- Recommend a product, an amount, or an account.
- Quote a rate, a coverage limit, or a tax figure.
- Point at a blog, a comparison site, or an unregulated offer when an official publisher exists.
- Use a filename that differs from `id`.

## Checks

`make validate` runs the JSON Schema, checks that ids are unique, and runs
`scripts/check_collection.py`. The collection check rejects:

- a filename that does not match `id`
- an `id` prefix that does not match `country`
- a URL that is not `https://`, or a URL already used by another record
- a country code that is not lowercase ISO alpha-2, `global`, or `africa`
- a vehicle `docs_path` that is not a real page under `docs/`
- recommendation language in the title, `use_for`, or notes
  (`you should buy`, `you should invest`, `we recommend`, `guaranteed return`,
  `best product`, `open an account`)

A country with no central-bank link, or a topic with no records, is a
collection gap. It is listed on [Find a source](access.md#collection-gaps).
It does not fail the check. A zero is unfinished collection in this
library. It is not a claim that the country lacks the institution.

## After you add a record

```bash
make validate
make catalog
```

`make catalog` rewrites the [catalog](catalog.md) and
[Find a source](access.md). Commit both generated pages with the YAML.
