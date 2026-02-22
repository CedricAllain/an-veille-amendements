from pathlib import Path

from an_veille.core.publications import filter_amendement_urls, parse_publication_csv


def test_parse_publication_csv_fixture():
    content = Path("tests/fixtures/publication_j_sample.csv").read_text(encoding="utf-8")
    entries = parse_publication_csv(content)
    assert len(entries) == 3
    assert entries[0].url_source.endswith("AMD001.json")


def test_filter_amendement_urls():
    content = Path("tests/fixtures/publication_j_sample.csv").read_text(encoding="utf-8")
    entries = parse_publication_csv(content)
    urls = filter_amendement_urls(entries)
    assert len(urls) == 3
