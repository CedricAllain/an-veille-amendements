from an_veille.core.matching import match_watchlist
from an_veille.core.models import NiveauAlerte, RuleConfig, Watchlist


def test_matching_score_and_level():
    wl = Watchlist(
        id=1,
        name="Cour des comptes",
        active=True,
        rules=[
            RuleConfig(
                label="r1",
                termes_exact=["Cour des comptes"],
                expressions=[r"\\brue cambon\\b"],
                synonymes=["magistrats financiers"],
                niveau_base=NiveauAlerte.IMPORTANT,
                surclassement=[
                    {"patterns": ["Cour des comptes", "rue Cambon"], "fenetre_mots": 30, "niveau": "critique"}
                ],
            )
        ],
    )
    text = "La Cour des comptes consulte les magistrats financiers de la rue Cambon."
    matches = match_watchlist(wl, "AMD001", text, "resume")
    assert matches
    assert matches[0].score > 0
    assert matches[0].niveau in {NiveauAlerte.IMPORTANT, NiveauAlerte.CRITIQUE}
