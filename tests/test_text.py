from an_veille.core.text import extract_snippet, normalize_text


def test_normalize_text():
    assert normalize_text("Cour des comptes à Paris !") == "cour des comptes a paris"


def test_extract_snippet():
    text = "un deux trois quatre cinq six sept huit neuf dix"
    snippet = extract_snippet(text, 8, 13, window_words=2)
    assert "un deux trois" in snippet
