# Contributing to FinancialLibrary

Thank you for helping improve open financial literacy materials.

## Ground rules

- **Educational only.** Do not add personalized advice (“you should buy X”),
  product sales, account-opening funnels, or KYC/data collection.
- **Cite sources.** New claims and resources need `source_type`,
  `use_for` (one sentence on what to open the page to read), and
  `last_checked` (ISO date `YYYY-MM-DD`). The filename must match `id`.
- **Prefer official sources.** Central banks, securities regulators, treasuries,
  ministries, government portals, NGOs, multilaterals, universities.
- **Licenses.** Code/scripts/schemas/workflows = MIT. Educational prose and
  curated metadata = CC BY 4.0. No DCO/CLA required.

## Good first contribution

Add a single curated resource YAML file (see
[`data/resources/_template.yaml`](data/resources/_template.yaml)). That is our
preferred good-first-issue shape.

## Pull request flow

1. Fork the repo and create a branch (`add-resource-<id>`, `fix-docs-…`).
2. Make a focused change (prefer small PRs).
3. Run locally:
   - `make validate` (if you touched `data/`)
   - `make catalog` (if you added or changed resource YAML; rewrites the catalog and Find a source)
   - `mkdocs build --strict` or `make build` (if you touched docs)
   - `make lint` and `make test` (if you touched Python)
4. Open a PR and complete the PR checklist template.
5. Maintainers use lazy consensus; breaking taxonomy changes need an issue +
   7-day notice (see [GOVERNANCE.md](GOVERNANCE.md)).

## Content rules (quick)

| Do | Don’t |
| --- | --- |
| Explain how a regulated vehicle *typically* works | Recommend a specific purchase |
| Use ISO 3166-1 alpha-2 country codes | Blend products across borders |
| Keep the educational disclaimer block | Remove or weaken disclaimers |
| Link official portals | Promote unregulated “guaranteed return” schemes |

## Code of conduct

Participation is governed by [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Questions

See [SUPPORT.md](SUPPORT.md). Do not use issues for personal financial advice.
