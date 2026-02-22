from an_veille.core.summarize import ExtractiveSummarizer


def test_summarizer_uses_objet():
    s = ExtractiveSummarizer()
    summary = s.summarize("Texte fallback.", {"objet": "Objet prioritaire"})
    assert summary == "Objet prioritaire"
