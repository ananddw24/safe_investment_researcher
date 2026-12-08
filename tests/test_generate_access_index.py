"""Tests for the static find-a-source index."""

from conftest import load_script

access = load_script("generate_access_index")
catalog = load_script("generate_resources_catalog")

RECORD = {
    "id": "in-dfs",
    "title": "Department of Financial Services",
    "url": "https://financialservices.gov.in/",
    "country": "in",
    "source_type": "ministry",
    "topics": ["savings", "women"],
    "audience": ["general", "women"],
    "use_for": "Open the Department of Financial Services site for official scheme information.",
    "last_checked": "2026-10-17",
}


def test_labels_match_the_catalog():
    assert access.COUNTRY_LABELS == catalog.COUNTRY_LABELS
    assert access.SOURCE_LABELS == catalog.SOURCE_LABELS


def test_topic_labels_cover_the_schema():
    assert set(access.schema_topics()) == set(access.TOPIC_LABELS)


def test_build_markdown_groups_by_question_and_country():
    md = access.build_markdown([RECORD], {"in": 10}, {"in": 6}, ["savings", "women", "budgeting"])
    assert '<h2 id="by-question">By question</h2>' in md
    assert '<h3 id="topic-savings">Savings</h3>' in md
    assert '<h3 id="in">India (`in`)</h3>' in md
    assert "official scheme information" in md
    assert "[10 pages](../vehicles/in/index.md)" in md
    assert "Budgeting" in md
    assert "Woman-led household pathway" in md
    assert "Educational only" in md
    assert "generated" in md.lower()
