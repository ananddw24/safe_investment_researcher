"""Tests for the collection-contract checker."""

import subprocess
import sys

from conftest import ROOT, load_script

check = load_script("check_collection")

USE_FOR = "Open the example government page to read the publisher's own explanation of this topic."


def test_advice_hits_are_case_insensitive():
    assert check.advice_hits("We recommend this fund") == ["we recommend"]
    assert check.advice_hits("This is not tax advice.") == []


def test_clean_resource_has_no_errors(tmp_path):
    path = tmp_path / "us-example.yaml"
    record = {
        "id": "us-example",
        "title": "Example publisher",
        "use_for": USE_FOR,
        "url": "https://example.gov/resource",
        "country": "us",
    }
    assert check.resource_errors(path, record) == []


def test_filename_http_and_prefix_are_rejected(tmp_path):
    path = tmp_path / "wrong-name.yaml"
    record = {
        "id": "us-example",
        "title": "Example publisher",
        "use_for": USE_FOR,
        "url": "http://example.gov/resource",
        "country": "US",
    }
    errors = check.resource_errors(path, record)
    assert any("filename" in err for err in errors)
    assert any("https://" in err for err in errors)
    assert any("country" in err for err in errors)


def test_global_prefix_is_gl(tmp_path):
    path = tmp_path / "gl-example.yaml"
    record = {
        "id": "gl-example",
        "title": "Example multilateral",
        "use_for": USE_FOR,
        "url": "https://example.org/resource",
        "country": "global",
    }
    assert check.resource_errors(path, record) == []


def test_duplicate_urls_ignore_a_trailing_slash(tmp_path):
    first = tmp_path / "us-a.yaml"
    second = tmp_path / "us-b.yaml"
    errors = check.duplicate_url_errors(
        [
            (first, {"url": "https://example.gov/x/"}),
            (second, {"url": "https://example.gov/x"}),
        ]
    )
    assert len(errors) == 1
    assert "duplicate url" in errors[0]


def test_recommendation_language_is_rejected(tmp_path):
    path = tmp_path / "us-example.yaml"
    record = {
        "id": "us-example",
        "title": "Example publisher",
        "use_for": "You should buy the savings certificate described on this page today.",
        "url": "https://example.gov/resource",
        "country": "us",
    }
    errors = check.resource_errors(path, record)
    assert any("you should buy" in err for err in errors)


def test_missing_vehicle_page_is_rejected(tmp_path):
    path = tmp_path / "us-example.yaml"
    record = {
        "id": "us-example",
        "name": "Example deposit",
        "country": "us",
        "docs_path": "vehicles/us/does-not-exist.md",
        "suitability_notes": "A teaching note, not a recommendation.",
    }
    errors = check.vehicle_errors(path, record)
    assert any("docs_path" in err for err in errors)


def test_repo_collection_passes():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_collection.py")],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    assert result.returncode == 0, result.stdout + result.stderr
